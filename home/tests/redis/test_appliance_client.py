# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""Reloading an appliance from redis (home.redis.gateway.client.appliance).

An event can be disabled for two reasons: to pin its value (appliances.yaml
events_disabled) or to ignore it for a while (the echo of a command, e.g.
a sound player's stop right after it is played). A reload must keep the
appliance's state in both cases: on 6 Dec 2026 a player saved in Sleepy
Forced On while its forced Off was disabled was reloaded Off after a
restart, and the next wake-up restarted the radio at volume 1.
"""

import json
import unittest

import home
from home.redis.gateway.client.appliance import Client

player_event = home.appliance.sound.player.event


class _Storage:
    """Fake storage connection keeping one serialized appliance."""

    def __init__(self, appliance):
        self._encoder = home.redis.gateway.serialization.Encoder
        self._decoder = home.redis.gateway.serialization.Decoder().run
        self._saved = json.dumps(appliance, cls=self._encoder)

    async def get(self, key):
        return json.loads(self._saved, object_hook=self._decoder)


def _sleepy_forced_on_player(name):
    player = home.appliance.sound.player.Appliance(name, [])
    player.notify(player_event.forced.Event.On)
    return player


class TestReloadDisabledEvents(unittest.IsolatedAsyncioTestCase):
    async def _reload(self, saved, fresh):
        client = Client(fresh, _Storage(saved), None)
        return await client.update()

    async def test_an_ignored_echo_does_not_change_the_reloaded_state(self):
        saved = _sleepy_forced_on_player("Sonos Cucina")
        self.assertEqual(saved.state.VALUE, "Sleepy Forced On")
        # The echo filter ignores the player's stop for a few seconds.
        saved.disable(player_event.forced.Event.Off)

        reloaded = await self._reload(
            saved, home.appliance.sound.player.Appliance("Sonos Cucina", [])
        )

        self.assertEqual(reloaded.state.VALUE, "Sleepy Forced On")
        self.assertIn(player_event.forced.Event.On, reloaded.events)
        self.assertFalse(reloaded.is_enabled(player_event.forced.Event.Off))

    async def test_an_ignored_echo_does_not_switch_off_a_running_player(self):
        saved = _sleepy_forced_on_player("Sonos Cucina")
        saved.disable(player_event.forced.Event.Off)

        # After a restart the player has already reported it is playing.
        reloaded = await self._reload(
            saved, _sleepy_forced_on_player("Sonos Cucina")
        )

        self.assertEqual(reloaded.state.VALUE, "Sleepy Forced On")

    async def test_a_pinned_value_is_kept(self):
        saved = home.appliance.socket.presence.Appliance("smartgrid", [])
        saved.notify(home.event.presence.Event.On)
        saved.disable(home.event.presence.Event.On)

        reloaded = await self._reload(
            saved, home.appliance.socket.presence.Appliance("smartgrid", [])
        )

        self.assertIn(home.event.presence.Event.On, reloaded.events)
        self.assertFalse(reloaded.is_enabled(home.event.presence.Event.Off))


if __name__ == "__main__":
    unittest.main()
