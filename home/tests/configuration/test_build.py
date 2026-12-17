# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

import unittest
from pathlib import Path

import home
from home import configuration
from home.builder.listener.resources import MyHome as ListenerHome
from home.builder.my_home import Yaml
from home.configuration import Tagged
from home.configuration.build import BuildError, Home, Resolver
from home.tests.configuration.test_configuration import (
    ConfigurationDirectory,
)

MODULE = __name__


class Command(home.protocol.Command):
    def __init__(self, addresses):
        self._label = "Command"
        self.addresses = addresses

    @classmethod
    def make_from_yaml(cls, addresses):
        return Command(addresses)

    def execute(self):
        pass

    def make_msgs_from(self, old_state, new_state):
        return []


class Trigger(home.protocol.Trigger):
    def __init__(self, addresses, events):
        self._label = "Trigger"
        self.addresses = addresses
        self._events = events

    @classmethod
    def make_from_yaml(cls, addresses, events):
        return Trigger(addresses, events)

    @classmethod
    def make_from(cls, msg):
        pass

    def make_new_state_from(self, another_description, old_state):
        pass

    def is_triggered(self, another_description):
        pass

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

    def test_a_performer_for_a_missing_appliance_does_nothing(self):
        performer = self.performer("comando forno")
        self.assertEqual("appliance", performer.appliance.name)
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

    def test_a_trigger_that_cant_be_built_is_left_out(self):
        files = dict(FILES)
        files[
            "more.yaml"
        ] = """\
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
            " timedelta seconds component: str",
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

    def test_listeners_get_performers_without_commands(self):
        built = ListenerHome(str(self.directory(FILES)))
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

    def test_a_missing_address(self):
        self.assertTrue(
            self.error("test.switch", "test.light").startswith(
                "bagno.yaml:8: !address test.light: no such key in "
            )
        )

    def test_a_tag_nothing_builds(self):
        self.assertEqual(
            "bagno.yaml:8: nothing builds !nothing.Command",
            self.error(MODULE + ".Command", "nothing.Command"),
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
