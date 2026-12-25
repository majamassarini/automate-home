# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Reloading an appliance from redis (home.redis.gateway.client.appliance)
and receiving it from another node (home.Appliance.update).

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


def _over_redis(appliance):
    """The appliance as another node receives it from redis pubsub."""
    encoder = home.redis.gateway.serialization.Encoder
    decoder = home.redis.gateway.serialization.Decoder().run
    return json.loads(json.dumps(appliance, cls=encoder), object_hook=decoder)


class TestUpdateDisabledEvents(unittest.TestCase):
    """An update from another node (home.Appliance.update) keeps the
    values of the state it receives."""

    def test_an_ignored_echo_does_not_replace_the_received_value(self):
        received = _sleepy_forced_on_player("Sonos Cucina")
        received.disable(player_event.forced.Event.Off)
        local = home.appliance.sound.player.Appliance("Sonos Cucina", [])

        local.update(_over_redis(received))

        self.assertEqual(local.state.VALUE, "Sleepy Forced On")
        self.assertIn(player_event.forced.Event.On, local.events)
        self.assertFalse(local.is_enabled(player_event.forced.Event.Off))

    def test_a_reset_from_a_forced_state_is_received(self):
        local = _sleepy_forced_on_player("Sonos Cucina")

        local.update(
            _over_redis(
                home.appliance.sound.player.Appliance("Sonos Cucina", [])
            )
        )

        self.assertEqual(local.state.VALUE, "Off")

    def test_a_pinned_value_is_kept(self):
        sun = home.event.sun.phase.Event
        forced = home.appliance.sprinkler.event.forced.Event
        received = home.appliance.sprinkler.Appliance("s", [], [sun.Sunset])
        received.notify(forced.On)
        local = home.appliance.sprinkler.Appliance("s", [], [sun.Sunset])

        local.update(_over_redis(received))

        self.assertEqual(local.state.VALUE, "Forced On")
        self.assertIn(sun.Sunset, local.events)


if __name__ == "__main__":
    unittest.main()
