# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import unittest

from home.configuration import Configuration
from home.configuration.resource import (
    Appliance,
    Group,
    Performer,
    Role,
    Schedule,
    Source,
    Tagged,
)
from home.configuration.wiring import Around, Sending

FORCED = "home.appliance.sound.player.event.forced.Event."
VOLUME = "sound.player.event.volume.Event"


def example() -> Configuration:
    """A sound player and a light in a bathroom, with real event tags."""
    configuration = Configuration({})
    for resource in (
        Appliance(
            "Sonos Bagno",
            "sound.player",
            "Sound Players",
            [],
            [],
            Source("appliances.yaml", 1),
        ),
        Appliance(
            "luce bagno",
            "light.presence",
            "Lights",
            [],
            [],
            Source("appliances.yaml", 5),
        ),
        Group(
            "sound players commands for wakeup bath",
            None,
            Source("sonos/bagno.yaml", 1),
        ),
        Performer(
            "sonos commands bath",
            "Sonos Bagno",
            ["sound players commands for wakeup bath"],
            [],
            [Tagged("soco_plugin.command.Play", {"addresses": ["bagno"]})],
            Source("sonos/bagno.yaml", 4),
            Role.MAIN,
        ),
        Performer(
            "sonos triggers bath",
            "Sonos Bagno",
            [],
            [
                Tagged(
                    "knx_plugin.trigger.dpt_switch.On",
                    {
                        "addresses": [Tagged("address", "knx.sonos_bagno")],
                        "events": [Tagged(FORCED + "On", "")],
                    },
                )
            ],
            [],
            Source("sonos/bagno.yaml", 11),
            Role.INPUT,
        ),
        Performer(
            "luce bagno commands",
            "luce bagno",
            [],
            [],
            [Tagged("knx_plugin.command.dpt_switch.Switch", {})],
            Source("luci/bagno.yaml", 1),
            Role.MAIN,
        ),
        Schedule(
            "wake up",
            "cron",
            ["sound players commands for wakeup bath"],
            [],
            {
                "hour": 7,
                "notify events": [
                    Tagged("home.event.sleepiness.Event.Awake", "")
                ],
            },
            Source("sonos/wakeup.yaml", 1),
        ),
        Schedule(
            "turn sonos off after 1 hours",
            "protocol.delay.own_events",
            [],
            ["sonos commands bath"],
            {
                "when triggered performers": "sonos triggers bath",
                "timeout seconds": 3600,
                "notify events": [Tagged(FORCED + "Off", "")],
            },
            Source("sonos/wakeup.yaml", 8),
        ),
        Schedule(
            "evening volume",
            "cron",
            [],
            ["sonos commands bath"],
            {
                "hour": 20,
                "notify events": [Tagged(VOLUME, {"value": 15}), 30],
            },
            Source("sonos/wakeup.yaml", 16),
        ),
        Schedule(
            "lights on by mistake",
            "cron",
            ["sound players commands for wakeup bath"],
            [],
            {
                "notify events": [
                    Tagged("home.appliance.light.event.forced.Event.On", "")
                ],
            },
            Source("sonos/wakeup.yaml", 22),
        ),
        Schedule(
            "light off",
            "cron",
            [],
            ["luce bagno commands"],
            {
                "notify events": [
                    Tagged("home.appliance.light.event.forced.Event.Off", "")
                ],
            },
            Source("luci/bagno.yaml", 8),
        ),
        Schedule(
            "scene",
            "protocol.timer",
            [],
            ["luce bagno commands"],
            {
                "when triggered performers": "sonos triggers bath",
                "wait for seconds": 3,
                "notify more events": [
                    Tagged("home.appliance.light.event.forced.Event.On", "")
                ],
                "and notify new events": [Tagged(FORCED + "Not", "")],
                "to performers": "sonos commands bath",
            },
            Source("scenes.yaml", 1),
        ),
    ):
        configuration.add(resource)
    configuration.check()
    return configuration


EXAMPLE = example()


class TestAround(unittest.TestCase):
    def test_the_resources_around_an_appliance(self):
        around = Around.of(EXAMPLE, "Sonos Bagno")
        self.assertEqual(
            [
                "Sonos Bagno",
                "sonos commands bath",
                "sonos triggers bath",
                "sound players commands for wakeup bath",
                "wake up",
                "turn sonos off after 1 hours",
                "evening volume",
                "lights on by mistake",
                "scene",
            ],
            [resource.name for resource in around.resources()],
        )

    def test_a_schedule_it_starts_without_sending_to_it(self):
        around = Around.of(EXAMPLE, "Sonos Bagno")
        self.assertEqual(
            ["turn sonos off after 1 hours", "scene"],
            [schedule.name for schedule in around.started],
        )
        self.assertNotIn("scene", [s.name for s in around.schedules])

    def test_an_appliance_that_does_not_exist(self):
        with self.assertRaises(KeyError):
            Around.of(EXAMPLE, "nobody")

    def test_what_is_sent_to_it(self):
        sendings = Around.of(EXAMPLE, "Sonos Bagno").sendings()
        self.assertEqual(
            [
                ("sonos triggers bath", "events", [FORCED + "On"]),
                (
                    "wake up",
                    "notify events",
                    ["home.event.sleepiness.Event.Awake"],
                ),
                (
                    "turn sonos off after 1 hours",
                    "notify events",
                    [FORCED + "Off"],
                ),
                ("evening volume", "notify events", [VOLUME]),
                (
                    "lights on by mistake",
                    "notify events",
                    ["home.appliance.light.event.forced.Event.On"],
                ),
                ("scene", "and notify new events", [FORCED + "Not"]),
            ],
            [(s.by.name, s.field, s.names()) for s in sendings],
        )

    def test_a_timer_sends_its_new_events_only_to_its_to_performers(self):
        sendings = Around.of(EXAMPLE, "luce bagno").sendings()
        self.assertEqual(
            [("light off", "notify events"), ("scene", "notify more events")],
            [(s.by.name, s.field) for s in sendings],
        )

    def test_through_a_group_or_directly(self):
        sendings = Around.of(EXAMPLE, "Sonos Bagno").sendings()
        self.assertEqual(
            [
                "knx_plugin.trigger.dpt_switch.On",
                "sound players commands for wakeup bath",
                "sonos commands bath",
                "sonos commands bath",
                "sound players commands for wakeup bath",
                "sonos commands bath",
            ],
            [s.through for s in sendings],
        )

    def test_the_sender_in_words(self):
        sendings = Around.of(EXAMPLE, "Sonos Bagno").sendings()
        self.assertEqual(
            "schedule 'scene' (protocol.timer, through 'sonos commands bath',"
            " and notify new events)",
            sendings[-1].sender(),
        )
        self.assertIsInstance(sendings[0], Sending)
