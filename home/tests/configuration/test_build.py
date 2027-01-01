# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import datetime
import unittest
from pathlib import Path

import home
from home import configuration
from home.builder.listener import resources as listener
from home.builder.my_home import FromBrain, Yaml
from home.configuration import Tagged
from home.configuration.build import BuildError, Home, Resolver
from home.configuration.published import Published
from home.tests.configuration.test_configuration import (
    ConfigurationDirectory,
)

MODULE = __name__
NOW = datetime.datetime(2026, 12, 24, 8, 0, tzinfo=datetime.timezone.utc)


class Command(home.protocol.Command):
    def __init__(self, addresses):
        self._label = "Command"
        self.addresses = addresses

    @classmethod
    def make_from_yaml(cls, addresses):
        return Command(addresses)

    def execute(self):
        """Not used: the tests send nothing."""

    def make_msgs_from(self, old_state, new_state):
        """Not used: the tests send nothing."""


class Trigger(home.protocol.Trigger):
    def __init__(self, addresses, events):
        self._label = "Trigger"
        self.addresses = addresses
        self._events = events

    @classmethod
    def make_from_yaml(cls, addresses, events):
        return Trigger(addresses, events)

    def is_triggered(self, another_description):
        """Not used: the tests receive nothing."""

    @property
    def events(self):
        return self._events


ON = "home.appliance.light.event.forced.Event.On"
OFF = "home.appliance.light.event.forced.Event.Off"

FILES = {
    "addresses.yaml": "test:\n  switch: 0x0E39\n",
    "secrets.yaml": "latitude: 46.2\n",
    "bagno.yaml": """\
        - kind: appliance
          name: luce bagno
          type: light
          collection: Lights
          events: [ !{on} ]
        - kind: group
          name: luci
        - kind: performer
          name: comando luce bagno
          for appliance: luce bagno
          in groups: [luci]
          triggers: []
          commands:
            - !{module}.Command
              addresses: [ !address test.switch ]
        - kind: performer
          name: pulsante bagno
          for appliance: luce bagno
          triggers:
            - !{module}.Trigger
              addresses: [ !address test.switch ]
              events: [ !{on} ]
          commands: []
        - kind: performer
          name: comando forno
          for appliance: presa forno
          triggers: []
          commands:
            - !{module}.Command
              addresses: [ !address test.switch ]
        - kind: schedule
          name: sera
          type: cron
          for groups: [luci]
          hour: 20
          notify events: [ !{off} ]
        - kind: schedule
          name: spegni dopo
          type: protocol.delay.own_events
          for performers: [comando luce bagno]
          when triggered performers: pulsante bagno
          and timeout expires: 60
          notify events: [ !{off} ]
        """.format(
        on=ON, off=OFF, module=MODULE
    ),
}


class Directory(unittest.TestCase):
    def directory(self, files):
        directory = ConfigurationDirectory(files)
        self.addCleanup(directory.cleanup)
        return directory.root

    def build(self, files):
        root = self.directory(files)
        return Home(configuration.load(root), root)

    def published(self, files):
        """The configuration of these files, as the brain publishes it,
        and the directory holding its secrets."""
        root = self.directory(files)
        record = Published.of(configuration.load(root), root, "brain", NOW)
        return Published.from_json(record.to_json()), root


class TestHome(Directory):
    def setUp(self):
        self.home = self.build(FILES)

    def performer(self, name):
        (performer,) = [p for p in self.home.performers if p.name == name]
        return performer

    def test_appliances_start_from_their_events(self):
        (appliance,) = self.home.appliances["Lights"]
        self.assertIsInstance(appliance, home.appliance.light.Appliance)
        self.assertEqual("luce bagno", appliance.name)
        self.assertEqual(
            home.appliance.light.Appliance(
                "luce bagno",
                [home.appliance.light.event.forced.Event.On],
            ).state,
            appliance.state,
        )

    def test_tagged_values_are_built(self):
        (command,) = self.performer("comando luce bagno").commands
        self.assertIsInstance(command, Command)
        self.assertEqual([0x0E39], command.addresses)
        (trigger,) = self.performer("pulsante bagno").triggers
        self.assertEqual(
            [home.appliance.light.event.forced.Event.On], trigger.events
        )

    def test_each_role_builds_its_performer_class(self):
        files = dict(FILES)
        files["bagno.yaml"] = (
            FILES["bagno.yaml"]
            .replace(
                "name: comando luce bagno\n",
                "name: comando luce bagno\n          role: main\n",
            )
            .replace(
                "name: pulsante bagno\n",
                "name: pulsante bagno\n          role: input\n",
            )
        )
        built = {p.name: type(p) for p in self.build(files).performers}
        self.assertIs(home.performer.Main, built["comando luce bagno"])
        self.assertIs(home.performer.Input, built["pulsante bagno"])
        self.assertIs(home.Performer, built["comando forno"])

    def test_a_performer_for_a_missing_appliance_does_nothing(self):
        performer = self.performer("comando forno")
        self.assertEqual("appliance", performer.appliance.name)
        self.assertIs(home.Event, performer.appliance.forced_enum)
        self.assertEqual([], performer.commands)

    def test_groups_hold_their_performers(self):
        self.assertEqual(
            ["comando luce bagno"],
            [p.name for p in self.home.group_of_performers["luci"]],
        )

    def test_schedules_build_their_triggers(self):
        self.assertEqual(
            ["sera", "spegni dopo"],
            sorted(t.name for t in self.home.scheduler_triggers),
        )
        self.assertEqual(
            [
                ("comando luce bagno", "sera"),
                ("comando luce bagno", "spegni dopo"),
            ],
            sorted(
                (performer.name, trigger.name)
                for performers, triggers in self.home.schedule_infos
                for performer in performers
                for trigger in triggers
            ),
        )

    def test_a_date_schedule(self):
        files = dict(FILES)
        files["natale.yaml"] = """
        kind: schedule
        name: natale
        type: date
        for groups: [luci]
        run_date: 2026-12-25 08:00:00
        notify events: [ !{on} ]
        """.format(on=ON)
        built = self.build(files)
        (trigger,) = built.find_scheduler_triggers("natale")
        self.assertEqual("natale", trigger.name)
        self.assertEqual(1, len(trigger.events))
        self.assertEqual(
            datetime.datetime(2026, 12, 25, 8, 0),
            trigger.run_date.replace(tzinfo=None),
        )

    def test_a_trigger_that_cant_be_built_is_left_out(self):
        files = dict(FILES)
        files["more.yaml"] = """\
            kind: schedule
            name: broken
            type: interval
            seconds: not a number
            notify events: []
            """
        with self.assertLogs("home.configuration.build", "ERROR") as logs:
            built = self.build(files)
        self.assertNotIn("broken", [t.name for t in built.scheduler_triggers])
        self.assertIn(
            "ERROR:home.configuration.build:more.yaml:1: unsupported type for"
            " timedelta seconds component: str; it does nothing",
            logs.output,
        )

    def test_problems_are_logged(self):
        files = dict(FILES)
        files["more.yaml"] = "{kind: group, name: luci}\n"
        with self.assertLogs("home.configuration.build", "ERROR") as logs:
            self.build(files)
        self.assertTrue(
            any("is already defined at" in line for line in logs.output),
            logs.output,
        )


class TestYaml(Directory):
    def test_it_builds_the_configuration_directory(self):
        built = Yaml(str(self.directory(FILES)))
        self.assertEqual(3, len(built.performers))
        self.assertEqual(2, len(built.scheduler_triggers))

    def test_the_configuration_it_is_built_from(self):
        built = Yaml(str(self.directory(FILES)))
        self.assertEqual(
            ["comando luce bagno", "pulsante bagno", "comando forno"],
            [p.name for p in built.configuration.performers],
        )

    def test_listeners_get_the_configuration_and_the_brain_objects(self):
        brain = FromBrain(*self.published(FILES))
        self.assertEqual(
            "luce bagno",
            brain.configuration.performer("comando luce bagno").for_appliance,
        )
        (performer,) = [
            p for p in brain.performers if p.name == "pulsante bagno"
        ]
        self.assertEqual(1, len(performer.triggers))
        self.assertEqual(
            ["spegni dopo"],
            [t.name for t in brain.find_scheduler_triggers("spegni dopo")],
        )

    def test_listeners_get_performers_without_commands(self):
        built = listener.FromBrain(*self.published(FILES))
        self.assertEqual(3, len(built.performers))
        for performer in built.performers:
            self.assertEqual([], performer.commands)
            self.assertEqual([], performer.triggers)
        self.assertEqual([], built.scheduler_triggers)


class TestBuildErrors(Directory):
    def error(self, old, new):
        files = dict(FILES)
        files["bagno.yaml"] = files["bagno.yaml"].replace(old, new, 1)
        with self.assertRaises(BuildError) as raised:
            self.build(files)
        return str(raised.exception)

    def test_an_unknown_appliance_type(self):
        self.assertEqual(
            "bagno.yaml:1: no appliance type 'lamp'",
            self.error("type: light", "type: lamp"),
        )

    def test_an_unknown_schedule_type(self):
        self.assertEqual(
            "bagno.yaml:31: no schedule type 'clock'",
            self.error("type: cron", "type: clock"),
        )

    def test_an_appliance_event_nothing_builds(self):
        self.assertEqual(
            "bagno.yaml:1: nothing builds !nothing.Event.On",
            self.error(
                "events: [ !{} ]".format(ON), "events: [ !nothing.Event.On ]"
            ),
        )

    def test_a_missing_secret_in_a_schedule(self):
        self.assertTrue(
            self.error("hour: 20", "hour: !secret wake_up").startswith(
                "bagno.yaml:31: !secret wake_up: no such key in "
            )
        )


class TestPerformersThatCantBeBuilt(Directory):
    def build_with(self, old, new):
        files = dict(FILES)
        files["bagno.yaml"] = files["bagno.yaml"].replace(old, new, 1)
        with self.assertLogs("home.configuration.build", "ERROR") as logs:
            built = self.build(files)
        (performer,) = [
            p for p in built.performers if p.name == "comando luce bagno"
        ]
        return performer, logs.output

    def test_a_missing_address(self):
        performer, logs = self.build_with("test.switch", "test.light")
        self.assertEqual("luce bagno", performer.appliance.name)
        self.assertEqual([], performer.commands)
        self.assertTrue(
            any(
                "bagno.yaml:8: !address test.light: no such key in " in line
                and line.endswith("; it does nothing")
                for line in logs
            ),
            logs,
        )

    def test_a_plugin_that_isnt_imported(self):
        performer, logs = self.build_with(
            MODULE + ".Command", "nothing.Command"
        )
        self.assertEqual([], performer.commands)
        self.assertIn(
            "ERROR:home.configuration.build:bagno.yaml:8: nothing builds"
            " !nothing.Command; it does nothing",
            logs,
        )

    def test_listeners_need_no_plugin(self):
        files = dict(FILES)
        files["bagno.yaml"] = files["bagno.yaml"].replace(
            MODULE + ".", "nothing."
        )
        built = listener.FromBrainWithoutSecrets(self.published(files)[0])
        self.assertEqual(
            ["comando forno", "comando luce bagno", "pulsante bagno"],
            sorted(p.name for p in built.performers),
        )


class TestResolver(Directory):
    def setUp(self):
        self.resolver = Resolver(Path(self.directory(FILES)))

    def test_values(self):
        self.assertEqual(
            {"latitude": 46.2, "addresses": [0x0E39]},
            self.resolver.resolve(
                {
                    "latitude": Tagged("secret", "latitude"),
                    "addresses": [Tagged("address", "test.switch")],
                }
            ),
        )

    def test_events_and_data(self):
        self.assertEqual(
            [
                home.event.presence.Event.On,
                home.appliance.event.Int(3),
            ],
            self.resolver.resolve(
                [
                    Tagged("home.event.presence.Event.On", ""),
                    Tagged("event.Int", {"value": 3}),
                ]
            ),
        )

    def test_a_sun_position(self):
        position = self.resolver.resolve(
            Tagged(
                "Position",
                {
                    "bottom_altitude": 10,
                    "upper_altitude": 90,
                    "min_azimuth": 10,
                    "max_azimuth": 160,
                },
            )
        )
        self.assertIsInstance(position, home.scheduler.trigger.sun.Position)
        self.assertEqual(160, position.max_azimuth)

    def test_a_tag_nothing_builds(self):
        with self.assertRaises(LookupError):
            self.resolver.resolve(Tagged("nothing", ""))
