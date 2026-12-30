# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import unittest

from home import configuration
from home.cli.flow import finding_text, sender_text
from home.explain import flow
from home.configuration.build import HomeWithoutSecrets
from home.tests.configuration import test_build
from home.tests.configuration.test_configuration import ConfigurationDirectory

MODULE = test_build.MODULE
FORCED = "home.appliance.light.event.forced.Event."
PLAYER = "home.appliance.sound.player.event.forced.Event."
VOLUME = "sound.player.event.volume.Event"

FILES = {
    "addresses.yaml": "test:\n  switch: 0x0E39\n  sensor: 0x0E40\n",
    "bagno.yaml": """\
        - kind: appliance
          name: luce bagno
          type: light
          collection: Lights
          events: []
        - kind: group
          name: luci
        - kind: performer
          name: comando luce bagno
          role: main
          for appliance: luce bagno
          in groups: [luci]
          triggers: []
          commands:
            - !{module}.Command
              addresses: [ !address test.switch ]
        - kind: performer
          name: pulsante bagno
          role: input
          for appliance: luce bagno
          triggers:
            - !{module}.Trigger
              addresses: [ !address test.switch ]
              events: [ !{forced}On ]
          commands: []
        - kind: schedule
          name: sera
          type: cron
          for groups: [luci]
          hour: 20
          notify events: [ !{forced}Off ]
        - kind: schedule
          name: spegni dopo
          type: protocol.delay.own_events
          for performers: [comando luce bagno]
          when triggered performers: pulsante bagno
          and timeout expires: 60
          notify events: [ !{forced}Off ]
        - kind: schedule
          name: svegli
          type: cron
          for groups: [luci]
          hour: 7
          notify events: [ !home.event.sleepiness.Event.Awake ]
        """.format(
        forced=FORCED, module=MODULE
    ),
    "sensore.yaml": """\
        - kind: appliance
          name: sensore bagno
          type: sensor.motion
          collection: Sensors
          events: []
        - kind: performer
          name: sensore
          role: input
          for appliance: sensore bagno
          triggers:
            - !{module}.Trigger
              addresses: [ !address test.sensor ]
              events: [ !home.event.courtesy.Event.On ]
          commands: []
        - kind: schedule
          name: cortesia
          type: protocol
          for groups: [luci]
          when triggered performers: sensore
          notify more events: []
        """.format(
        module=MODULE
    ),
    "sonos.yaml": """\
        - kind: appliance
          name: Sonos Bagno
          type: sound.player
          collection: Sound Players
          events: []
        - kind: performer
          name: comando sonos
          role: main
          for appliance: Sonos Bagno
          triggers: []
          commands:
            - !{module}.Command
              addresses: [ !address test.switch ]
        - kind: schedule
          name: volume assonnato
          type: state.entering
          for performers: [comando sonos]
          when appliance state became: Sleepy Forced On
          notify events: [ !{volume} {{value: 8}} ]
        """.format(
        module=MODULE, volume=VOLUME
    ),
}


def built_example():
    """The example home, built: a light with a button, a schedule at 20
    and a delay its button starts, a motion sensor whose courtesy event a
    protocol schedule passes on to the light, and a sound player."""
    directory = ConfigurationDirectory(FILES)
    try:
        return HomeWithoutSecrets(
            configuration.load(directory.root), directory.root
        )
    finally:
        directory.cleanup()


class TestGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = flow.Graph(built_example())

    def flows(self, appliance):
        return {
            sender_text(flow_.sender): flow_.names(flow_.appliance.type)
            for flow_ in self.graph.to(appliance)
        }

    def test_a_protocol_schedule_adds_its_protocol_trigger_events(self):
        self.assertEqual(
            ["courtesy.On"],
            self.flows("luce bagno")[
                "schedule 'cortesia' (protocol, through 'luci', when 'sensore' fires)"
            ],
        )

    def test_a_sensor_sends_its_own_events_to_its_appliance(self):
        self.assertEqual(
            {
                "performer 'sensore' (home.tests.configuration.test_build"
                ".Trigger test.sensor)": ["courtesy.On"]
            },
            self.flows("sensore bagno"),
        )

    def test_a_state_trigger_sends_on_entering_a_state(self):
        self.assertEqual(
            {
                "schedule 'volume assonnato' (state.entering, through"
                " 'comando sonos', on entering 'Sleepy Forced On')": [
                    "volume = 8"
                ]
            },
            self.flows("Sonos Bagno"),
        )

    def test_the_events_of_an_event(self):
        found = self.graph.of("forced.Off")
        self.assertEqual(
            [("sera", "luce bagno"), ("spegni dopo", "luce bagno")],
            [(f.sender.schedule.name, f.appliance.name) for f, _ in found],
        )

    def test_what_an_appliance_starts(self):
        self.assertEqual(
            ["cortesia"],
            [
                f.sender.schedule.name
                for f in self.graph.started_by("sensore bagno")
            ],
        )

    def test_an_ignored_event_is_a_finding(self):
        [(sent, event)] = self.graph.of("sleepiness.Awake")
        [finding] = self.graph.findings(sent, event)
        self.assertIsInstance(finding, flow.Ignored)
        self.assertEqual(
            "light ignores sleepiness.Awake: no state reacts to it or keeps it",
            finding_text(finding),
        )

    def test_a_passed_on_sensor_event_isnt_a_finding(self):
        [sent] = self.graph.to("sensore bagno")
        self.assertEqual([], self.graph.findings(sent, sent.events[0]))

    def test_a_volume_sent_in_sleepy_forced_on_is_a_finding(self):
        [sent] = self.graph.to("Sonos Bagno")
        [finding] = self.graph.findings(sent, sent.events[0])
        self.assertIsInstance(finding, flow.AnotherStatesProperty)
        self.assertEqual(
            "in 'Sleepy Forced On' the volume comes from sleepy_volume, not volume",
            finding_text(finding),
        )

    def test_the_reaction_comes_from_the_contract(self):
        [(sent, event)] = [
            (f, e)
            for f, e in self.graph.of("forced.Off")
            if f.sender.schedule.name == "sera"
        ][:1]
        self.assertIn(
            ("Forced On", "Off"),
            [
                (t.source, t.target)
                for t in self.graph.reaction(sent.appliance, event)
            ],
        )

    def test_commands(self):
        [(performer, commands)] = self.graph.commands("luce bagno")
        self.assertEqual("comando luce bagno", performer.name)
        self.assertEqual([MODULE + ".Command"], commands)

    def test_secrets_are_placeholders(self):
        self.assertNotIn("secrets.yaml", FILES)


if __name__ == "__main__":
    unittest.main()


# A button whose timer forces the light on, then unforces it 3 s later
# through its own command performer; a switch's trigger without events;
# and a schedule entering Sleepy Forced On that sends forced.Off before
# the volume, so the volume doesn't arrive in Sleepy Forced On.
MORE = {
    "timer.yaml": """\
        - kind: performer
          name: pulsante scena
          role: input
          for appliance: luce bagno
          triggers:
            - !{module}.Trigger
              addresses: [ !address test.sensor ]
              events: [ !{forced}On ]
            - !{module}.Trigger
              addresses: [ !address test.switch ]
              events: []
          commands: []
        - kind: schedule
          name: scena
          type: protocol.timer
          for groups: [luci]
          when triggered performers: pulsante scena
          wait for seconds: 3
          notify more events: []
          and notify new events: [ !{forced}Not ]
          to performers: comando luce bagno
        - kind: schedule
          name: spegni e regola
          type: state.entering
          for performers: [comando sonos]
          when appliance state became: Sleepy Forced On
          notify events:
            - !{player}Off
            - !{volume} {{value: 8}}
        """.format(
        forced=FORCED, module=MODULE, player=PLAYER, volume=VOLUME
    ),
}


def built_more():
    directory = ConfigurationDirectory(dict(FILES, **MORE))
    try:
        return HomeWithoutSecrets(
            configuration.load(directory.root), directory.root
        )
    finally:
        directory.cleanup()


class TestMoreGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = flow.Graph(built_more())

    def test_a_timer_sends_its_new_events_to_its_performers(self):
        later = [
            f
            for f in self.graph.to("luce bagno")
            if isinstance(f.sender, flow.ScheduleSending)
            and f.sender.schedule.name == "scena"
            and f.sender.delivery.to is not None
        ]
        # one timer for each of the button's protocol triggers
        self.assertEqual(
            ["comando luce bagno"] * 2, [f.performer.name for f in later]
        )
        self.assertEqual(
            [["forced.Not"]] * 2, [f.names("light") for f in later]
        )

    def test_a_protocol_trigger_without_events_sends_nothing(self):
        self.assertEqual(
            ["knx"],
            [
                "knx"
                for f in self.graph.to("luce bagno")
                if isinstance(f.sender, flow.ProtocolSending)
                and f.performer.name == "pulsante scena"
            ],
        )

    def test_a_volume_after_a_change_of_state_isnt_a_finding(self):
        [sent] = [
            f
            for f in self.graph.to("Sonos Bagno")
            if f.sender.schedule.name == "spegni e regola"
        ]
        self.assertEqual([], self.graph.findings(sent, sent.events[1]))
