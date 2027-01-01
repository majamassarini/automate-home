# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl validate: one configuration per check, each adding one mistake
to the example of :mod:`home.tests.cli.test_flow`."""

import json

import yaml

import home
from home.tests.cli import test_flow
from home.tests.cli.test_get import Command

MODULE = test_flow.MODULE
FORCED = test_flow.FORCED
PLAYER = test_flow.PLAYER


class AlwaysSending(home.protocol.Command):
    """A command sending whatever the states: a Sonos group join."""

    def __init__(self, addresses):
        self._label = "AlwaysSending"
        self.addresses = addresses

    @classmethod
    def make_from_yaml(cls, addresses):
        return AlwaysSending(addresses)

    def execute(self):
        """Not used: the tests send nothing."""

    def make_msgs_from(self, old_state, new_state):
        return ["join"]


class Relay(home.protocol.Command):
    """A command for a device: two are the same when their addresses
    are, as a plugin compares them."""

    def __init__(self, addresses):
        self._label = "Relay"
        self.addresses = addresses

    def __eq__(self, other):
        return self.addresses == getattr(other, "addresses", None)

    def __hash__(self):
        return hash(tuple(self.addresses))

    @classmethod
    def make_from_yaml(cls, addresses):
        return Relay(addresses)

    def execute(self):
        """Not used: the tests send nothing."""

    def make_msgs_from(self, old_state, new_state):
        return ["on"] if new_state.is_on != old_state.is_on else []


def adding(name, text):
    files = dict(test_flow.FILES)
    files[name] = text
    return files


class Validate(Command):
    FILES = test_flow.FILES

    def findings(self, *argv):
        status, out, err = self.homectl("validate", *argv)
        lines = out.splitlines()
        return status, lines[1:-1], lines[-1], err


class TestTheExample(Validate):
    def test_it_has_three_warnings_and_passes(self):
        status, found, summary, err = self.findings()
        self.assertEqual((0, ""), (status, err))
        self.assertEqual("no errors, 3 warnings", summary)
        self.assertEqual(
            [
                "bagno.yaml:32: warning: schedule 'spegni dopo' is started by"
                " a button of 'pulsante bagno', which takes 'luce bagno' into"
                " 'Forced On': 'Forced On' reached from the web UI won't start"
                " it (a state.entering.delay schedule would)"
                " [ui-misses-button-timers]",
                "bagno.yaml:39: warning: schedule 'svegli' (cron, through"
                " 'luci') sends sleepiness.Awake to 'luce bagno' (light),"
                " whose type ignores all of it [ignored-event]",
                "sonos.yaml:14: warning: schedule 'volume assonnato'"
                " (state.entering, through 'comando sonos', on entering"
                " 'Sleepy Forced On') sends volume = 8 to 'Sonos Bagno': in"
                " 'Sleepy Forced On' the volume comes from sleepy_volume, not"
                " volume [another-states-property]",
            ],
            found,
        )

    def test_strict_fails_on_warnings(self):
        self.assertEqual(1, self.findings("--strict")[0])

    def test_yaml_and_json(self):
        status, out, _ = self.homectl("validate", "-o", "yaml")
        data = yaml.safe_load(out)
        self.assertEqual(0, status)
        self.assertEqual(
            {
                "ui-misses-button-timers": 1,
                "ignored-event": 1,
                "another-states-property": 1,
            },
            data["counts"],
        )
        self.assertEqual(
            {"path": "bagno.yaml", "line": 32, "level": "warning"},
            {k: data["findings"][0][k] for k in ("path", "line", "level")},
        )
        _, out, err = self.homectl("validate", "-o", "json")
        self.assertEqual([data], json.loads(out))
        self.assertRegex(err, r"^source: ")


class TestConfiguration(Validate):
    FILES = dict(
        adding("doppio.yaml", "- kind: group\n  name: luci\n"),
        **{"rotto.yaml": "- kind: group\n  name: [unclosed\n"},
    )

    def test_a_duplicate_and_a_file_that_isnt_yaml_are_errors(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        errors = [f for f in found if "[configuration]" in f]
        self.assertEqual(2, len(errors), found)
        self.assertTrue(any("'luci' is already defined" in f for f in errors))


class TestApplianceType(Validate):
    FILES = adding(
        "lampada.yaml",
        """\
        - kind: appliance
          name: lampada
          type: lamp
          collection: Lights
          events: []
        """,
    )

    def test_a_type_that_doesnt_exist_is_an_error(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        self.assertEqual(
            [
                "lampada.yaml:1: error: appliance 'lampada' is of type 'lamp',"
                " which doesn't exist [appliance-type]"
            ],
            found,
        )


class TestPlugin(Validate):
    FILES = adding(
        "lontano.yaml",
        """\
        - kind: performer
          name: sensore lontano
          for appliance: luce bagno
          triggers:
            - !nosuch_plugin.trigger.On
              addresses: []
              events: []
          commands: []
        """,
    )

    def test_a_plugin_that_cant_be_imported_is_an_error(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        self.assertEqual(
            ["lontano.yaml:1: error: can't import nosuch_plugin"],
            [f.split(" (")[0] for f in found if "[plugin]" in f],
        )
        self.assertEqual([], [f for f in found if "[build]" in f])


class TestBuild(Validate):
    FILES = adding(
        "sbagliato.yaml",
        """\
        - kind: performer
          name: comando sbagliato
          for appliance: luce bagno
          triggers: []
          commands:
            - !{module}.Command
              address: [ !address test.switch ]
        """.format(module=MODULE),
    )

    def test_a_command_its_plugin_cant_make_is_an_error(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        [error] = [f for f in found if "[build]" in f]
        self.assertTrue(error.startswith("sbagliato.yaml:1: error: "), error)
        self.assertIn("it does nothing", error)


class TestDeadDelivery(Validate):
    FILES = adding(
        "sbagliato.yaml",
        """\
        - kind: schedule
          name: musica
          type: cron
          for groups: [luci]
          hour: 21
          notify events: [ !{player}On ]
        """.format(player=PLAYER),
    )

    def test_another_types_event_is_an_error(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        self.assertIn(
            "sbagliato.yaml:1: error: schedule 'musica' (cron, through"
            " 'luci') sends sound.player.forced.On to"
            " 'luce bagno' (light), whose type ignores all of it"
            " [dead-delivery]",
            found,
        )


class TestUnknownState(Validate):
    FILES = adding(
        "stato.yaml",
        """\
        - kind: schedule
          name: dopo la sfumatura
          type: state.entering
          for performers: [comando luce bagno]
          when appliance state became: Fade In
          notify events: [ !{forced}Off ]
        """.format(forced=FORCED),
    )

    def test_a_state_the_type_doesnt_have_is_an_error(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        self.assertIn(
            "stato.yaml:1: error: schedule 'dopo la sfumatura' waits for state"
            " 'Fade In', which type light doesn't have [unknown-state]",
            found,
        )


DELAYS = """\
- kind: schedule
  name: ripete
  type: protocol.delay
  for performers: [comando luce bagno]
  when triggered performers: pulsante bagno
  and timeout expires: 60
  notify more events: []
- kind: schedule
  name: ripete apposta
  type: protocol.delay
  # Kept as protocol.delay: the replay is wanted.
  for performers: [comando luce bagno]
  when triggered performers: pulsante bagno
  and timeout expires: 60
  notify more events: []
- kind: schedule
  name: solo i suoi
  type: protocol.delay.own_events
  for performers: [comando luce bagno]
  when triggered performers: pulsante bagno
  and timeout expires: 60
  notify more events: [ !{forced}Off ]
- kind: schedule
  name: annullabile
  type: protocol.delay.cancellable
  for performers: [comando luce bagno]
  when triggered performers: pulsante bagno
  and timeout expires: 60
  notify events: [ !{forced}Off ]
""".format(forced=FORCED)


class TestDelayTriggers(Validate):
    FILES = adding("ritardi.yaml", DELAYS)

    def test_how_a_delay_must_be_written(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        self.assertEqual(
            [
                "ritardi.yaml:1: error: schedule 'ripete' replays its protocol"
                " trigger's events after the timeout: use"
                " protocol.delay.own_events, or add a comment saying why the"
                " replay is wanted [delay-trigger]",
                "ritardi.yaml:16: error: schedule 'solo i suoi'"
                " (protocol.delay.own_events) sends its 'notify events' only"
                " [delay-trigger]",
                "ritardi.yaml:23: error: schedule 'annullabile' says nothing"
                " cancels it: add 'unless before triggered performers'"
                " [delay-trigger]",
            ],
            [f for f in found if "[delay-trigger]" in f],
        )


class TestGroupsAndSchedules(Validate):
    FILES = adding(
        "gruppi.yaml",
        """\
        - kind: group
          name: vuoto
        - kind: group
          name: dimenticato
        - kind: performer
          name: comando dimenticato
          for appliance: luce bagno
          in groups: [dimenticato]
          triggers: []
          commands: []
        - kind: schedule
          name: per nessuno
          type: cron
          hour: 6
          notify events: [ !{forced}Off ]
        - kind: schedule
          name: due volte
          type: cron
          for groups: [luci]
          for performers: [comando luce bagno]
          hour: 22
          notify events: [ !{forced}Off ]
        """.format(forced=FORCED),
    )

    def test_wiring_that_does_nothing_is_a_warning(self):
        status, found, _, _ = self.findings()
        self.assertEqual(0, status)
        for expected in (
            "gruppi.yaml:1: warning: group 'vuoto' has no performers"
            " [empty-group]",
            "gruppi.yaml:3: warning: no schedule sends to group 'dimenticato'"
            " or names it [unused-group]",
            "gruppi.yaml:11: warning: schedule 'per nessuno' sends to no group"
            " and no performer [empty-schedule]",
            "gruppi.yaml:16: warning: schedule 'due volte' reaches performer"
            " 'comando luce bagno' 2 times, through 'luci', 'comando luce"
            " bagno' [reached-twice]",
        ):
            self.assertIn(expected, found)


class TestAlwaysSending(Validate):
    FILES = adding(
        "unisci.yaml",
        """\
        - kind: performer
          name: unisci gruppo
          for appliance: Sonos Bagno
          triggers: []
          commands:
            - !{module}.AlwaysSending
              addresses: [ !address test.switch ]
        """.format(module=__name__),
    )

    def test_a_command_sending_on_every_web_ui_change_is_a_warning(self):
        status, found, _, _ = self.findings()
        self.assertEqual(0, status)
        self.assertIn(
            "unisci.yaml:1: warning: performer 'unisci gruppo' has no"
            " triggers, and its command {}.AlwaysSending sends even when the"
            " state doesn't change: it is sent on every web UI change of"
            " 'Sonos Bagno' [always-send]".format(__name__),
            found,
        )


class TestRoles(Validate):
    FILES = adding(
        "ruoli.yaml",
        """\
        - kind: performer
          name: senza ruolo
          for appliance: luce bagno
          triggers: []
          commands: []
        - kind: performer
          name: pulsante che comanda
          role: input
          for appliance: luce bagno
          triggers: []
          commands:
            - !{module}.Command
              addresses: [ !address test.switch ]
        - kind: performer
          name: comando con pulsante
          role: main
          for appliance: Sonos Bagno
          triggers:
            - !{module}.Trigger
              addresses: [ !address test.sensor ]
              events: []
          commands: []
        """.format(module=MODULE),
    )

    def test_a_performer_without_a_role_is_a_warning(self):
        status, found, _, _ = self.findings()
        self.assertIn(
            "ruoli.yaml:1: warning: performer 'senza ruolo' has no role:"
            " input, main or action [no-role]",
            found,
        )

    def test_commands_in_an_input_performer_are_an_error(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        self.assertIn(
            "ruoli.yaml:6: error: performer 'pulsante che comanda': an input"
            " performer has no commands [role]",
            found,
        )

    def test_triggers_in_a_main_performer_are_an_error(self):
        status, found, _, _ = self.findings()
        self.assertIn(
            "ruoli.yaml:14: error: performer 'comando con pulsante': a main"
            " performer has no triggers: it runs on every change of its"
            " appliance [role]",
            found,
        )

    def test_a_second_main_performer_of_an_appliance_is_an_error(self):
        status, found, _, _ = self.findings()
        self.assertIn(
            "sonos.yaml:6: error: performer 'comando sonos' is a second main"
            " performer of 'Sonos Bagno', after 'comando con pulsante'"
            " (ruoli.yaml:14): put its commands in one [second-main]",
            found,
        )


class TestUnknownRole(Validate):
    FILES = adding(
        "ruoli.yaml",
        """\
        - kind: performer
          name: x
          role: state
          for appliance: luce bagno
          triggers: []
          commands: []
        """,
    )

    def test_an_unknown_role_is_an_error(self):
        status, found, _, _ = self.findings()
        self.assertEqual(1, status)
        self.assertIn(
            "ruoli.yaml:1: error: 'x' has an unknown role 'state': input,"
            " main or action [configuration]",
            found,
        )


class TestNoConfiguration(Validate):
    def test_no_configuration_is_an_error(self):
        status, out, err = self.homectl(
            "validate", "--config", "/nonexistent", config=False
        )
        self.assertEqual((1, ""), (status, out))
        self.assertRegex(err, "^error: ")


class TestWhereTheWebUIWontBehaveLikeAButton(Validate):
    FILES = dict(
        adding(
            "speciale.yaml",
            """\
            - kind: performer
              name: pulsante speciale
              role: action
              for appliance: luce bagno
              triggers:
                - !{module}.Trigger
                  addresses: [ !address test.sensor ]
                  events: [ !{forced}On ]
              commands:
                - !{here}.Relay
                  addresses: [ !address test.switch ]
                - !{here}.Relay
                  addresses: [ !address test.sensor ]
            - kind: schedule
              name: accesa
              type: state.entering
              for performers: [pulsante speciale]
              when appliance state became: Forced On
              notify events: [ !{forced}On ]
            """.format(module=MODULE, here=__name__, forced=FORCED),
        ),
        **{
            "bagno.yaml": test_flow.FILES["bagno.yaml"].replace(
                "- !{}.Command\n".format(MODULE),
                "- !{}.Relay\n".format(__name__),
            )
        },
    )

    def test_commands_only_the_button_sends_are_a_warning(self):
        status, found, _, _ = self.findings()
        self.assertEqual(0, status)
        self.assertIn(
            "speciale.yaml:1: warning: a button of action 'pulsante"
            " speciale' takes 'luce bagno' into 'Forced On' and sends"
            " {}.Relay, which its main performer doesn't: 'Forced On'"
            " reached from the web UI won't send it"
            " [ui-misses-button-commands]".format(__name__),
            found,
        )

    def test_a_command_the_button_and_main_both_send_is_a_warning(self):
        status, found, _, _ = self.findings()
        self.assertIn(
            "speciale.yaml:1: warning: action 'pulsante speciale' and main"
            " performer 'comando luce bagno' both send {}.Relay: when a"
            " button of the action changes 'luce bagno', it is sent twice"
            " [sent-twice]".format(__name__),
            found,
        )

    def test_a_state_schedule_reaching_only_actions_is_a_warning(self):
        status, found, _, _ = self.findings()
        self.assertIn(
            "speciale.yaml:14: warning: schedule 'accesa' fires on a state"
            " change and reaches only action performers ('pulsante"
            " speciale'): its events only carry their commands; make them"
            " commands of the main performer, following the change"
            " [carrier-event]",
            found,
        )


class TestAlwaysSendingInAnInputOrAction(Validate):
    FILES = adding(
        "unisci.yaml",
        """\
        - kind: performer
          name: unisci gruppo
          role: action
          for appliance: Sonos Bagno
          triggers: []
          commands:
            - !{module}.AlwaysSending
              addresses: [ !address test.switch ]
        """.format(module=__name__),
    )

    def test_is_no_warning_they_dont_run_on_every_change(self):
        _, found, _, _ = self.findings()
        self.assertEqual([], [f for f in found if "always-send" in f])
