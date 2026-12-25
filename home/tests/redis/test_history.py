# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The appliances' history kept by the brain: what it does with entries it
can't rescore, and when Redis fails."""

import asyncio
import unittest
from unittest import mock

from home.redis.history import History
from home.redis.memory import Memory


class TestHistory(unittest.IsolatedAsyncioTestCase):
    async def test_an_entry_without_a_timestamp_is_logged_and_left(self):
        client = Memory().client()
        await client.zadd("Appliance lamp", {'{"on": true}': 0})
        history = History(client, ["Appliance lamp"], 600.0, 3600.0)

        with self.assertLogs("home.redis.history", "WARNING"):
            self.assertEqual(0, await history.rescore())

        self.assertEqual(
            ['{"on": true}'],
            await client.zrangebyscore("Appliance lamp", 0, 0),
        )

    async def test_a_history_nobody_saved_is_left_alone(self):
        history = History(Memory().client(), ["Appliance lamp"], 600.0, 3600.0)

        self.assertEqual(0, await history.rescore())
        self.assertEqual(0, await history.trim(10000.0))

    async def test_redis_failing_is_logged_and_tried_again(self):
        client = mock.AsyncMock()
        client.zrangebyscore.side_effect = ConnectionError("Redis is away")
        client.zcount.side_effect = ConnectionError("Redis is away")
        history = History(client, ["Appliance lamp"], 600.0, 0.01)

        with self.assertLogs("home.redis.history", "ERROR") as logs:
            running = asyncio.create_task(history.run())
            await asyncio.sleep(0.05)
            running.cancel()

        self.assertIn("not rescored", logs.output[0])
        self.assertGreater(
            len([line for line in logs.output if "not trimmed" in line]), 1
        )
