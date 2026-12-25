# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl lint --duplication: one configuration per detector, each adding
one repetition to the example of :mod:`home.tests.cli.test_flow`."""

import json

import yaml

from home.tests.cli import test_flow
from home.tests.cli.test_get import Command

MODULE = test_flow.MODULE
FORCED = test_flow.FORCED
VOLUME = test_flow.VOLUME


def adding(name, text):
    files = dict(test_flow.FILES)
    files[name] = text
    return files


class Lint(Command):
    FILES = test_flow.FILES

    def findings(self, *argv):
        status, out, err = self.homectl("lint", "--duplication", *argv)
        self.assertEqual((0, ""), (status, err))
        blocks = out.rstrip("\n").split("\n\n")
        return blocks[1:-1], blocks[-1]


class TestTheExample(Lint):
    def test_it_repeats_nothing(self):
        self.assertEqual(([], "no repetition"), self.findings())

    def test_lint_needs_a_report(self):
        status, out, err = self.homectl("lint")
        self.assertEqual((1, ""), (status, out))
        self.assertEqual(
            "error: give --duplication, the only report so far\n", err
        )

    def test_an_appliance_that_doesnt_exist(self):
        status, _, err = self.homectl(
            "lint", "--duplication", "--appliance", "nobody"
        )
        self.assertEqual(1, status)
        self.assertEqual("error: appliance 'nobody' not found\n", err)


RAMP = """\
- kind: schedule
  name: sfuma {step}
  type: state.entering.delay
  for performers: [comando sonos]
  when appliance state became: Fade In
  and timeout expires: {after}
  notify events: [ !{volume} {{value: {value}}} ]
"""


class TestScheduleFamily(Lint):
    FILES = adding(
        "sfuma.yaml",
        "".join(
            RAMP.format(step=n, after=n * 60, value=n * 10, volume=VOLUME)
            for n in (1, 2, 10)
        ),
    )

    def test_names_differing_by_a_number_are_a_family(self):
        [found], summary = self.findings()
        self.assertEqual("1 schedule-family", summary)
        self.assertEqual(
            "sfuma.yaml:1: 3 state.entering.delay schedules 'sfuma #' differ"
            " only in and timeout expires, notify events [schedule-family]\n"
            "    NAME      AND TIMEOUT EXPIRES  NOTIFY EVENTS            SOURCE\n"
            "    sfuma 1   60                   sound.player.volume 10   "
            "sfuma.yaml:1\n"
            "    sfuma 2   120                  sound.player.volume 20   "
            "sfuma.yaml:8\n"
            "    sfuma 10  600                  sound.player.volume 100  "
            "sfuma.yaml:15\n"
            "    automate-home: the event values change step by step, like a"
            " ramp; a state or an attribute (start, end, duration) of the"
            " appliance would replace these schedules"
            ' (/appliance-state-machine, "A new state instead of more'
            ' wiring")',
            found,
        )

    def test_appliance_filter(self):
        self.assertEqual(
            1, len(self.findings("--appliance", "Sonos Bagno")[0])
        )
        self.assertEqual([], self.findings("--appliance", "luce bagno")[0])

    def test_yaml_and_json(self):
        _, out, _ = self.homectl("lint", "--duplication", "-o", "yaml")
        data = yaml.safe_load(out)
        self.assertEqual({"schedule-family": 1}, data["counts"])
        [found] = data["findings"]
        self.assertEqual(["Sonos Bagno"], found["appliances"])
        self.assertEqual(
            {
                "NAME": "sfuma 1",
                "AND TIMEOUT EXPIRES": "60",
                "NOTIFY EVENTS": "sound.player.volume 10",
                "SOURCE": "sfuma.yaml:1",
            },
            found["items"][0],
        )
        self.assertTrue(found["hint"].startswith("automate-home: "))
        _, out, _ = self.homectl("lint", "--duplication", "-o", "json")
        self.assertEqual([data], json.loads(out))


class TestUnnamedScheduleFamily(Lint):
    FILES = adding(
        "orari.yaml",
        "".join(
            """\
- kind: schedule
  name: {name}
  type: cron
  for groups: [luci]
  hour: {hour}
  notify events: [ !{forced}On ]
""".format(
                name=name, hour=hour, forced=FORCED
            )
            for name, hour in (("alba", 6), ("mezzogiorno", 12), ("cena", 19))
        ),
    )

    def test_three_schedules_differing_only_in_values(self):
        [found], _ = self.findings()
        self.assertEqual(
            "orari.yaml:1: 3 cron schedules to the same targets differ only in"
            " hour [schedule-family]",
            found.splitlines()[0],
        )
        self.assertNotIn("automate-home", found)


class TestRepeatedAddress(Lint):
    FILES = adding(
        "pulsante.yaml",
        """\
        - kind: performer
          name: pulsante bagno spegne
          for appliance: luce bagno
          triggers:
            - !{module}.Trigger
              addresses: [ !address test.switch ]
              events: [ !{forced}Off ]
          commands: []
        """.format(
            module=MODULE, forced=FORCED
        ),
    )

    def test_one_button_in_two_performers(self):
        [found], _ = self.findings()
        lines = found.splitlines()
        self.assertEqual(
            "bagno.yaml:16: test.switch is a protocol trigger of 2 performers"
            " [repeated-address]",
            lines[0],
        )
        self.assertEqual(
            ["pulsante bagno", "pulsante bagno spegne"],
            [line.strip().split("  ")[0] for line in lines[2:]],
        )
        self.assertIn("light.forced.Off", lines[3])


class TestIdenticalCommands(Lint):
    FILES = adding(
        "copia.yaml",
        """\
        - kind: performer
          name: comando luce bagno bis
          for appliance: luce bagno
          triggers: []
          commands:
            - !{module}.Command
              addresses: [ !address test.switch ]
        """.format(
            module=MODULE
        ),
    )

    def test_two_performers_with_the_same_commands(self):
        [found], _ = self.findings()
        self.assertEqual(
            "bagno.yaml:8: 2 performers of 'luce bagno' send the same"
            " commands: {}.Command [identical-commands]".format(MODULE),
            found.splitlines()[0],
        )


class TestSingleLinkGroup(Lint):
    FILES = adding(
        "solo.yaml",
        """\
        - kind: group
          name: solo
        - kind: performer
          name: comando solo
          for appliance: luce bagno
          in groups: [solo]
          triggers: []
          commands: []
        - kind: schedule
          name: notte
          type: cron
          for groups: [solo]
          hour: 23
          notify events: [ !{forced}Off ]
        """.format(
            forced=FORCED
        ),
    )

    def test_a_group_linking_one_schedule_to_one_performer(self):
        self.assertEqual(
            (
                [
                    "solo.yaml:1: group 'solo' links one schedule, 'notte', to"
                    " one performer, 'comando solo' [single-link-group]"
                ],
                "1 single-link-group",
            ),
            self.findings(),
        )


LIGHT = """\
- kind: appliance
  name: {name}
  type: light
  collection: Lights
  events: []
- kind: performer
  name: pulsante {name}
  for appliance: {name}
  triggers:
    - !{module}.Trigger
      addresses: [ {address} ]
      events: [ !{forced}On ]
  commands: []
"""


class TestRepeatedWiring(Lint):
    FILES = adding(
        "cucina.yaml",
        "".join(
            LIGHT.format(
                name=name, address=address, module=MODULE, forced=FORCED
            )
            for name, address in (("luce cucina", 1), ("luce sala", 2))
        ),
    )

    def test_two_appliances_wired_the_same(self):
        [found], _ = self.findings()
        self.assertEqual(
            "cucina.yaml:1: 2 light appliances are wired the same way,"
            " differing only by names and addresses [repeated-wiring]\n"
            "    APPLIANCE    PERFORMERS  SCHEDULES  SOURCE\n"
            "    luce cucina  1           0          cucina.yaml:1\n"
            "    luce sala    1           0          cucina.yaml:14",
            found,
        )
