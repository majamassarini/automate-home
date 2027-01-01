# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl add|remove trigger|command and homectl explain, with the
protocol messages of the build tests as a plugin's."""

import home
from home import configuration
import home.cli.explain
from home.configuration import Tagged
from home.tests.cli.test_get import Command
from home.tests.configuration.test_build import FILES as BUILT
from home.tests.configuration.test_build import MODULE, OFF, ON

#: the build tests' files, without the performer of an appliance that
#: doesn't exist: the configuration has no error
FORNO = """\
        - kind: performer
          name: comando forno
          for appliance: presa forno
          triggers: []
          commands:
            - !{}.Command
              addresses: [ !address test.switch ]
""".format(MODULE)
assert FORNO in BUILT["bagno.yaml"]
FILES = dict(BUILT, **{"bagno.yaml": BUILT["bagno.yaml"].replace(FORNO, "")})

TRIGGER = MODULE + ".Trigger"
COMMAND = MODULE + ".Command"


class Volume(home.protocol.Command):
    """
    Sets the volume.

    Example::

        >>> Volume.make_from_yaml(["x"], 3)
    """

    @classmethod
    def make_from_yaml(cls, addresses, volume=10):
        """Not used: the tests build nothing."""

    def execute(self):
        """Not used: the tests send nothing."""

    def make_msgs_from(self, old_state, new_state):
        """Not used: the tests send nothing."""


class Entity(home.protocol.Command):
    """A command identified by its entity, with no addresses, as Home
    Assistant's are."""

    def __init__(self, entity_id):
        self._label = "Entity"
        self.entity_id = entity_id

    @classmethod
    def make_from_yaml(cls, entity_id):
        """
        >>> Entity.make_from_yaml("light.tree").entity_id
        'light.tree'
        """
        return Entity(entity_id)

    def execute(self):
        """Not used: the tests send nothing."""

    def make_msgs_from(self, old_state, new_state):
        """Not used: the tests send nothing."""


class Anything(home.protocol.Command):
    @classmethod
    def make_from_yaml(cls, **fields):
        """Not used: the tests build nothing."""

    def execute(self):
        """Not used: the tests send nothing."""

    def make_msgs_from(self, old_state, new_state):
        """Not used: the tests send nothing."""


class Status(home.protocol.Description):
    """What a device says it is."""

    @classmethod
    def make_from_yaml(cls):
        """Not used: the tests build nothing."""


VOLUME = __name__ + ".Volume"
ENTITY = __name__ + ".Entity"
ANYTHING = __name__ + ".Anything"
STATUS = __name__ + ".Status"


class Messages(Command):
    FILES = FILES

    def read(self):
        return (self.directory.root / "bagno.yaml").read_text(encoding="utf-8")

    def performer(self, name):
        return configuration.load(self.directory.root).performer(name)


class TestAddTrigger(Messages):
    def test_an_empty_list_becomes_a_block_list(self):
        status, out, err = self.homectl(
            "add",
            "trigger",
            "comando luce bagno",
            "--message",
            TRIGGER,
            "--address",
            "test.switch",
            "--event",
            "forced.Event.Off",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertIn("source: wrote bagno.yaml (1 changed)\n", out)
        self.assertIn(
            "  triggers:\n"
            "    - !{}\n"
            "      addresses:\n"
            "        - !address test.switch\n"
            "      events:\n"
            "        - !{}\n"
            "  commands:\n".format(TRIGGER, OFF),
            self.read(),
        )
        self.assertEqual(
            [
                Tagged(
                    TRIGGER,
                    {
                        "addresses": [Tagged("address", "test.switch")],
                        "events": [Tagged(OFF, "")],
                    },
                )
            ],
            self.performer("comando luce bagno").triggers,
        )

    def test_a_block_list_gets_an_entry_like_its_last(self):
        status, _, err = self.homectl(
            "add",
            "trigger",
            "pulsante bagno",
            "--message",
            TRIGGER,
            "--address",
            "test.switch",
            "--event",
            OFF,
        )
        self.assertEqual((0, ""), (status, err))
        self.assertIn(
            "      events: [ !{} ]\n"
            "    - !{}\n"
            "      addresses:\n".format(ON, TRIGGER),
            self.read(),
        )
        self.assertEqual(2, len(self.performer("pulsante bagno").triggers))

    def test_a_command_isnt_a_trigger(self):
        status, _, err = self.homectl(
            "add",
            "trigger",
            "pulsante bagno",
            "--message",
            COMMAND,
            "--address",
            "test.switch",
        )
        self.assertEqual(
            (1, "error: {} isn't a protocol trigger\n".format(COMMAND)),
            (status, err),
        )

    def test_a_message_no_plugin_has(self):
        status, _, err = self.homectl(
            "add",
            "trigger",
            "pulsante bagno",
            "--message",
            MODULE + ".Nothing",
        )
        self.assertEqual(
            (1, "error: no plugin has a message {}.Nothing\n".format(MODULE)),
            (status, err),
        )

    def test_a_field_it_needs(self):
        status, _, err = self.homectl(
            "add",
            "trigger",
            "pulsante bagno",
            "--message",
            TRIGGER,
            "--address",
            "test.switch",
        )
        self.assertEqual(1, status)
        self.assertEqual(
            "error: --event is needed: give it, or run homectl on a terminal"
            " to be asked for it\n",
            err,
        )

    def test_a_field_it_doesnt_take(self):
        status, _, err = self.homectl(
            "add",
            "command",
            "comando luce bagno",
            "--message",
            COMMAND,
            "--address",
            "test.switch",
            "--set",
            "volume=3",
        )
        self.assertEqual(1, status)
        self.assertEqual(
            "error: {0} takes no volume: it takes addresses"
            " (homectl explain {0})\n".format(COMMAND),
            err,
        )

    def test_an_event_the_appliance_ignores_is_refused(self):
        # pulsante bagno starts a schedule: its events are passed on, so
        # its own appliance needn't take them
        before = self.read()
        status, _, err = self.homectl(
            "add",
            "trigger",
            "comando luce bagno",
            "--message",
            TRIGGER,
            "--address",
            "test.switch",
            "--event",
            "home.appliance.curtain.event.forced.Event.Opened",
        )
        self.assertEqual(1, status)
        self.assertIn(
            "error: the change adds 1 error, nothing was written", err
        )
        self.assertIn("[dead-delivery]", err)
        self.assertEqual(before, self.read())

    def test_an_address_that_isnt_in_addresses_yaml_is_refused(self):
        status, _, err = self.homectl(
            "add",
            "command",
            "comando luce bagno",
            "--message",
            COMMAND,
            "--address",
            "test.nothing",
        )
        self.assertEqual(1, status)
        self.assertIn("!address test.nothing: no such key in", err)
        self.assertIn(str(self.directory.root), err)

    def test_a_performer_that_doesnt_exist(self):
        status, _, err = self.homectl(
            "add", "command", "x", "--message", COMMAND, "--address", "a"
        )
        self.assertEqual(
            (1, "error: performer 'x' not found\n"), (status, err)
        )


class TestAddCommand(Messages):
    def test_a_second_command(self):
        status, _, err = self.homectl(
            "add",
            "command",
            "comando luce bagno",
            "--message",
            COMMAND,
            "--address",
            "test.switch",
            "--dry-run",
        )
        self.assertEqual((0, ""), (status, err))
        status, _, err = self.homectl(
            "add",
            "command",
            "comando luce bagno",
            "--message",
            COMMAND,
            "--address",
            "test.switch",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(2, len(self.performer("comando luce bagno").commands))


class TestRemove(Messages):
    def add_second_trigger(self):
        self.homectl(
            "add",
            "trigger",
            "pulsante bagno",
            "--message",
            TRIGGER,
            "--address",
            "test.switch",
            "--event",
            OFF,
        )

    def test_the_one_with_the_event_given(self):
        self.add_second_trigger()
        status, _, err = self.homectl(
            "remove", "trigger", "pulsante bagno", "--event", "forced.Event.On"
        )
        self.assertEqual((0, ""), (status, err))
        (left,) = self.performer("pulsante bagno").triggers
        self.assertEqual([Tagged(OFF, "")], left.value["events"])

    def test_more_than_one_match(self):
        self.add_second_trigger()
        status, _, err = self.homectl(
            "remove", "trigger", "pulsante bagno", "--address", "test.switch"
        )
        self.assertEqual(1, status)
        self.assertTrue(
            err.startswith(
                "error: 2 of the triggers of performer 'pulsante bagno' match\n"
            )
        )
        self.assertIn(
            "  {} addresses: test.switch events: {}\n".format(TRIGGER, ON), err
        )

    def test_none_matches(self):
        status, _, err = self.homectl(
            "remove", "command", "comando luce bagno", "--message", TRIGGER
        )
        self.assertEqual(1, status)
        self.assertTrue(
            err.startswith(
                "error: none of the commands of performer 'comando luce bagno'"
                " matches\n"
            )
        )

    def test_the_one_with_the_field_given(self):
        for entity in ("light.tree", "light.curtain"):
            status, _, err = self.homectl(
                "add",
                "command",
                "comando luce bagno",
                "--message",
                ENTITY,
                "--set",
                "entity_id=" + entity,
            )
            self.assertEqual((0, ""), (status, err))
        status, _, err = self.homectl(
            "remove",
            "command",
            "comando luce bagno",
            "--message",
            ENTITY,
            "--where",
            "entity_id=light.tree",
        )
        self.assertEqual((0, ""), (status, err))
        left = self.performer("comando luce bagno").commands
        self.assertEqual(
            [None, "light.curtain"], [c.value.get("entity_id") for c in left]
        )

    def test_a_where_that_isnt_field_value(self):
        status, _, err = self.homectl(
            "remove", "command", "comando luce bagno", "--where", "entity_id"
        )
        self.assertEqual(
            (1, "error: 'entity_id' isn't FIELD=VALUE\n"), (status, err)
        )

    def test_a_field_no_message_has(self):
        status, _, err = self.homectl(
            "remove",
            "command",
            "comando luce bagno",
            "--where",
            "entity_id=light.tree",
        )
        self.assertEqual(1, status)
        self.assertIn("none of the commands", err)

    def test_the_last_one_leaves_an_empty_list(self):
        status, _, err = self.homectl(
            "remove", "command", "comando luce bagno", "--message", COMMAND
        )
        self.assertEqual((0, ""), (status, err))
        self.assertIn(
            "  triggers: []\n  commands: []\n- kind: performer\n"
            "  name: pulsante bagno\n",
            self.read(),
        )
        self.assertEqual([], self.performer("comando luce bagno").commands)


class TestExplain(Messages):
    def test_a_trigger(self):
        status, out, err = self.homectl("explain", TRIGGER)
        self.assertEqual((0, ""), (status, err))
        self.assertTrue(out.startswith(TRIGGER + ": a protocol trigger\n"))
        self.assertIn(
            "fields:\n  addresses  required\n  events     required\n", out
        )
        self.assertIn(
            "add it with:\n  homectl add trigger PERFORMER --message {}"
            " --address ADDRESS --event EVENT\n".format(TRIGGER),
            out,
        )

    def test_a_command(self):
        status, out, _ = self.homectl("explain", COMMAND)
        self.assertEqual(0, status)
        self.assertIn(
            "  homectl add command PERFORMER --message {} --address ADDRESS\n".format(
                COMMAND
            ),
            out,
        )

    def test_a_module_lists_its_messages(self):
        status, out, _ = self.homectl("explain", MODULE)
        self.assertEqual(0, status)
        names = [line.split()[0] for line in out.splitlines()]
        self.assertEqual([COMMAND, TRIGGER], names)
        self.assertEqual(
            ["command", "trigger"],
            [line.split()[1] for line in out.splitlines()],
        )

    def test_nothing_to_explain(self):
        status, _, err = self.homectl("explain", MODULE + ".Nothing")
        self.assertEqual(1, status)
        self.assertTrue(err.startswith("error: no plugin has a message "))

    def test_a_plugin_that_cant_be_imported(self):
        status, _, err = self.homectl("explain", "no_such_plugin.trigger.On")
        self.assertEqual(1, status)
        self.assertIn("error: can't import no_such_plugin.trigger.On", err)


class TestOtherMessages(Messages):
    def test_an_optional_field(self):
        status, out, _ = self.homectl("explain", VOLUME)
        self.assertEqual(0, status)
        self.assertEqual(
            VOLUME + ": a protocol command\n"
            "\n"
            "  Sets the volume.\n"
            "\n"
            "fields:\n"
            "  addresses  required\n"
            "  volume     default 10\n"
            "\n"
            "add it with:\n"
            "  homectl add command PERFORMER --message {} --address ADDRESS"
            " [--set 'volume=VALUE']\n".format(VOLUME),
            out,
        )

    def test_a_message_taking_any_field(self):
        status, out, _ = self.homectl("explain", ANYTHING)
        self.assertEqual(0, status)
        self.assertIn("fields:\n  **fields: any other field\n", out)
        self.assertIn("--message {}\n".format(ANYTHING), out)
        self.assertIn(
            "  " + home.cli.explain.summary(home.protocol.Command), out
        )

    def test_a_description_isnt_added(self):
        status, out, _ = self.homectl("explain", STATUS)
        self.assertEqual(0, status)
        self.assertEqual(
            STATUS + ": a protocol description\n\n"
            "  What a device says it is.\n\nfields:\n  none\n",
            out,
        )
        status, _, err = self.homectl(
            "add", "command", "comando luce bagno", "--message", STATUS
        )
        self.assertEqual(
            (1, "error: {} isn't a protocol command\n".format(STATUS)),
            (status, err),
        )

    def test_a_plugin_that_cant_be_imported(self):
        status, _, err = self.homectl(
            "add",
            "command",
            "comando luce bagno",
            "--message",
            "no_such_plugin.command.On",
        )
        self.assertEqual(1, status)
        self.assertIn("error: can't import no_such_plugin", err)

    def test_filters_that_match_nothing(self):
        for argv in (
            ("trigger", "pulsante bagno", "--message", COMMAND),
            ("trigger", "pulsante bagno", "--address", "test.other"),
            ("trigger", "pulsante bagno", "--event", "forced.Event.Off"),
        ):
            status, _, err = self.homectl("remove", *argv)
            self.assertEqual(1, status, argv)
            self.assertIn("none of the triggers", err)

    def test_a_configuration_that_doesnt_exist(self):
        status, _, err = self.homectl(
            "--config",
            str(self.directory.root / "missing"),
            "remove",
            "command",
            "comando luce bagno",
            "--message",
            COMMAND,
            config=False,
        )
        self.assertEqual(1, status)
        self.assertTrue(err.startswith("error: "))
