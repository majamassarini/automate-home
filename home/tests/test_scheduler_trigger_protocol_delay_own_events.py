# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import unittest

import home


class ForceOnButton(home.protocol.Trigger):
    """A button whose protocol trigger carries ``forced.Event.On``."""

    def __init__(self):
        pass

    def is_triggered(self, another_description):
        return True

    @property
    def events(self):
        return [home.appliance.sound.player.event.forced.Event.On]

    def make(self):
        pass

    @classmethod
    def make_from(cls, msg):
        pass


class TestDelayedOffAfterForceOnButton(unittest.TestCase):
    """
    A button forces a sound player On; one hour later a delay trigger
    started by the same button sends ``forced.Event.Off``.
    """

    def setUp(self):
        self.player = home.appliance.sound.player.Appliance("a player", [])
        self.performer = home.Performer("player commands", self.player, [], [])
        self.performer.notify(
            [home.appliance.sound.player.event.forced.Event.On]
        )
        self.assertEqual(self.player.state.compute(), "Sleepy Forced On")

    def _fire(self, trigger):
        [(_, timer)] = trigger.fork(self.performer)
        self.performer.notify(timer.events)

    def test_own_events_trigger_switches_the_player_off(self):
        trigger = home.scheduler.trigger.protocol.delay.own_events.Trigger(
            "turn off after 1 hour",
            [home.appliance.sound.player.event.forced.Event.Off],
            ForceOnButton(),
            3600,
        )
        self._fire(trigger)
        self.assertEqual(self.player.state.compute(), "Off")

    def test_own_events_volume_reset_does_not_switch_the_player_on(self):
        self._fire(
            home.scheduler.trigger.protocol.delay.own_events.Trigger(
                "turn off after 1 hour",
                [home.appliance.sound.player.event.forced.Event.Off],
                ForceOnButton(),
                3600,
            )
        )
        self._fire(
            home.scheduler.trigger.protocol.delay.own_events.Trigger(
                "reset volume after fade out",
                [home.appliance.sound.player.event.volume_scale.Event(100)],
                ForceOnButton(),
                3600,
            )
        )
        self.assertEqual(self.player.state.compute(), "Off")

    def test_replaying_trigger_leaves_the_player_on(self):
        """The bug the own_events trigger avoids: ``[Off, On]``."""
        trigger = home.scheduler.trigger.protocol.delay.Trigger(
            "turn off after 1 hour",
            [home.appliance.sound.player.event.forced.Event.Off],
            ForceOnButton(),
            3600,
        )
        self._fire(trigger)
        self.assertEqual(self.player.state.compute(), "Sleepy Forced On")


if __name__ == "__main__":
    unittest.main()
