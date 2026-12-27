# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Every value event of every appliance type is saved to Redis and read back:
the encoder and the decoder list them one by one, and a missing one makes
the brain fail to save the appliance (the effects' names of
socket.presence.christmas.effect did).
"""

import json
import unittest

import home
from home.appliance.event import Float, Int, Str
from home.redis.gateway.serialization import Decoder, Encoder


def _subclasses(klass):
    for subclass in klass.__subclasses__():
        yield subclass
        yield from _subclasses(subclass)


VALUE_EVENTS = sorted(
    {
        klass
        for klass in _subclasses(Int)
        if klass not in (Float, Str)
        and klass.__module__.startswith("home.appliance.")
    },
    key=lambda klass: klass.__module__,
)


def _sample(klass):
    if issubclass(klass, Str):
        return klass("a name")
    if issubclass(klass, Float):
        return klass(1.5)
    return klass(1)


class TestEveryValueEvent(unittest.TestCase):
    def test_there_are_value_events(self):
        self.assertGreater(len(VALUE_EVENTS), 40)

    def test_each_is_read_back_as_it_was_saved(self):
        for klass in VALUE_EVENTS:
            event = _sample(klass)
            with self.subTest(klass.__module__):
                saved = json.dumps(event, cls=Encoder)
                self.assertEqual(
                    json.loads(saved, object_hook=Decoder().run), event
                )

    def test_a_christmas_socket_with_effects_is_saved_and_read_back(self):
        effect = home.appliance.socket.presence.christmas.effect
        appliance = effect.Appliance(
            "lights",
            [
                effect.event.effect.christmas.Event("Stars"),
                home.event.holiday.season.Event.Christmas,
                home.event.fog.Event.On,
            ],
        )
        saved = json.dumps(appliance, cls=Encoder)
        read = json.loads(saved, object_hook=Decoder().run)
        self.assertEqual(read.state.VALUE, "On")
        self.assertEqual(read.state.effect, "Stars")
