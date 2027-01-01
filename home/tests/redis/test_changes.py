# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The web UI asks the brain for changes on an appliance's changes
channel: the brain gets them, with its own copy of the appliance, in
the order they were asked (homino#91)."""

import asyncio
import copy
import unittest

import home
from home.redis.gateway import serialization
from home.redis.gateway.client import appliance, pubsub
from home.redis.gateway.client.appliance import DISABLE, ENABLE, NOTIFY
from home.redis.memory import Memory

forced = home.appliance.light.event.forced.Event


def a_node(memory, name, other, lamp):
    """The pubsub connection of a node, and the client of its lamp."""
    connection = pubsub.Connection(
        memory,
        serialization.Encoder,
        serialization.Decoder().run,
        name,
        [other],
    )
    return connection, appliance.Client(lamp, None, connection)


class TestChangesChannel(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        memory = Memory()
        self.brain_lamp = home.appliance.light.Appliance("lamp", [])
        self.ws_lamp = copy.deepcopy(self.brain_lamp)
        self.brain, self.brain_client = a_node(
            memory, "brain", "ws", self.brain_lamp
        )
        self.ws, self.ws_client = a_node(memory, "ws", "brain", self.ws_lamp)
        await self.brain.connect()
        await self.ws.connect()
        await self.brain_client.subscribe_changes()
        self.received = asyncio.Queue()

        async def on_changes(lamp, changes):
            await self.received.put((lamp, changes))

        self.tasks = [
            asyncio.create_task(self.brain.dispatch()),
            asyncio.create_task(self.brain_client.run_changes(on_changes)),
        ]

    async def asyncTearDown(self):
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        await self.brain.disconnect()
        await self.ws.disconnect()

    async def test_the_brain_gets_the_changes_in_order(self):
        await self.ws_client.send_changes(
            [[NOTIFY, forced.On], [DISABLE, forced.Off], [ENABLE, forced.Off]]
        )

        lamp, changes = await asyncio.wait_for(self.received.get(), 2)

        self.assertIs(self.brain_lamp, lamp)
        self.assertEqual(
            [
                ["notify", forced.On],
                ["disable", forced.Off],
                ["enable", forced.Off],
            ],
            changes,
        )


if __name__ == "__main__":
    unittest.main()
