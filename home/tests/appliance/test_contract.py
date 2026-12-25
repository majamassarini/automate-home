# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import enum
import json
import unittest

import home
from home.appliance import contract
from home.configuration.build import _attribute

SOUND = "home.appliance.sound.player.event."
LIGHT = "home.appliance.light.event."
HUE = "home.appliance.light.indoor.dimmerable.event."


def every_type():
    for tag in sorted(set(home.appliance.registry)):
        if not tag.startswith("home."):
            yield tag, _attribute(home.appliance, tag)


class TestSoundPlayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = contract.of(home.appliance.sound.player.Appliance)

    def test_states(self):
        self.assertEqual(self.contract.initial, "Off")
        self.assertTrue(self.contract.complete)
        self.assertEqual(
            sorted(self.contract.states),
            [
                "Fade In",
                "Fade Out",
                "Forced Circadian Rhythm",
                "Forced Off",
                "Forced On",
                "Greeting",
                "Off",
                "Sleepy Forced On",
            ],
        )

    def test_the_volume_of_each_state(self):
        volume = {
            name: state.attributes["volume"]
            for name, state in self.contract.states.items()
        }
        self.assertEqual(
            volume["Sleepy Forced On"],
            "sound.player.event.sleepy_volume.Event",
        )
        self.assertEqual(
            volume["Fade In"], "sound.player.event.fade_in.volume.Event"
        )
        self.assertEqual(
            volume["Forced On"], "sound.player.event.volume.Event"
        )

    def test_a_state_without_a_playlist(self):
        state = self.contract.states["Forced Circadian Rhythm"]
        self.assertIsNone(state.attributes["playlist"])
        self.assertTrue(state.attributes["is_circadian_rhythm"])

    def test_sleepy_volume_is_stored_in_every_state(self):
        for state in self.contract.states.values():
            self.assertIn(
                "sound.player.event.sleepy_volume.Event", state.stores
            )

    def test_forcing_on_depends_on_sleepiness(self):
        self.assertEqual(
            {
                t.target
                for t in self.contract.transitions_from("Off")
                if t.event == SOUND + "forced.Event.On"
            },
            {"Forced On", "Sleepy Forced On"},
        )
        self.assertIn(
            contract.Transition(
                "Sleepy Forced On",
                "home.event.sleepiness.Event.Awake",
                "Forced On",
            ),
            self.contract.transitions,
        )

    def test_how_greeting_is_entered(self):
        self.assertEqual(
            {t.source for t in self.contract.transitions_to("Greeting")},
            {"Off", "Forced Off"},
        )

    def test_forced(self):
        self.assertEqual(
            self.contract.states["Greeting"].forced, SOUND + "forced.Event"
        )


class TestHueLight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = contract.of(home.appliance.light.indoor.hue.Appliance)

    def test_states(self):
        self.assertEqual(
            sorted(self.contract.states),
            [
                "Forced Circadian Rhythm",
                "Forced Lux Balancing",
                "Forced On",
                "Forced Show",
                "Off",
            ],
        )

    def test_brightness_and_temperature_of_each_state(self):
        rhythm = self.contract.states["Forced Circadian Rhythm"].attributes
        self.assertEqual(
            rhythm["brightness"],
            "light.event.circadian_rhythm.brightness.Event",
        )
        self.assertEqual(
            rhythm["temperature"],
            "light.event.circadian_rhythm.temperature.Event",
        )
        balancing = self.contract.states["Forced Lux Balancing"].attributes
        self.assertEqual(
            balancing["brightness"],
            "light.event.lux_balancing.brightness.Event",
        )
        self.assertTrue(balancing["is_lux_balancing"])

    def test_every_forced_state_goes_back_off(self):
        for name in self.contract.states:
            if name == "Off":
                continue
            self.assertEqual(
                {
                    t.event
                    for t in self.contract.transitions_from(name)
                    if t.target == "Off"
                },
                {
                    HUE + "forced.Event.Not",
                    HUE + "forced.Event.Off",
                    "home.event.presence.Event.Off",
                },
                name,
            )


class TestEveryType(unittest.TestCase):
    def test_no_state_reacts_to_a_valued_event(self):
        """The exploration notifies enum members only: a callable for a
        valued event would need sample values to be explored."""
        for tag, klass in every_type():
            state = klass("x")._state
            for key in state._callables:
                with self.subTest(tag=tag, key=key):
                    self.assertFalse(
                        isinstance(key, type)
                        and not isinstance(key, enum.EnumMeta)
                        and issubclass(key, home.appliance.event.Int)
                    )

    def test_the_exploration_is_complete(self):
        for tag, klass in every_type():
            with self.subTest(tag=tag):
                result = contract.of(klass)
                self.assertTrue(result.complete)
                self.assertIn(result.initial, result.states)
                for transition in result.transitions:
                    self.assertIn(transition.source, result.states)
                    self.assertIn(transition.target, result.states)

    def test_the_contract_is_plain_data(self):
        result = contract.of(home.appliance.light.Appliance)
        data = result.to_dict()
        self.assertEqual(json.loads(json.dumps(data)), data)
        self.assertEqual(data["initial"], "Off")
        self.assertIn(
            ["Off", LIGHT + "forced.Event.On", "Forced On"],
            data["transitions"],
        )


class TestFingerprint(unittest.TestCase):
    def test_it_is_stable(self):
        first = contract.of(home.appliance.sound.player.Appliance)
        second = contract.of(home.appliance.sound.player.Appliance)
        self.assertEqual(first.fingerprint, second.fingerprint)

    def test_it_changes_with_the_type(self):
        self.assertNotEqual(
            contract.of(home.appliance.light.Appliance).fingerprint,
            contract.of(home.appliance.light.presence.Appliance).fingerprint,
        )

    def test_it_changes_with_a_transition(self):
        result = contract.of(home.appliance.light.Appliance)
        before = result.fingerprint
        result.transitions.pop()
        self.assertNotEqual(result.fingerprint, before)


class TestLimit(unittest.TestCase):
    def test_an_exploration_cut_short_is_not_complete(self):
        limit = contract.LIMIT
        contract.LIMIT = 3
        try:
            result = contract.of(home.appliance.sound.player.Appliance)
        finally:
            contract.LIMIT = limit
        self.assertFalse(result.complete)


class TestNames(unittest.TestCase):
    def test_a_type_that_is_not_an_event(self):
        self.assertEqual(contract.name_of(float), "builtins.float")

    def test_an_appliance_type(self):
        self.assertEqual(
            contract.of(home.appliance.light.Appliance).type,
            "home.appliance.light.Appliance",
        )

    def test_a_sensor_has_no_forced_event(self):
        result = contract.of(home.appliance.sensor.luxmeter.Appliance)
        self.assertEqual(result.transitions, [])
        self.assertIsNone(result.states[result.initial].forced)
