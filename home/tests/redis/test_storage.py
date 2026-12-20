# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Unit tests for home.redis.gateway.client.storage.Connection.

An entry that the decoder cannot handle (e.g. a null where an int is
expected) is logged and skipped, instead of failing the whole read.
"""

import json
import unittest

from home.redis.gateway.client.storage import Connection


class _FakeRedis:
    """Fake aioredis client holding one sorted set as an ordered list."""

    def __init__(self, entries):
        self._entries = list(entries)

    async def zrange(self, key, start, end):
        stop = None if end == -1 else end + 1
        return self._entries[start:stop]


def _decoder(obj):
    if "value" in obj:
        return int(obj["value"])  # TypeError on None
    return obj


def _entry(ts, payload):
    return "{}:{}".format(ts, json.dumps(payload))


GOOD_OLD = _entry(1.0, {"value": 1})
BAD = _entry(2.0, {"value": None})
GOOD_NEW = _entry(3.0, {"value": 3})


def _make_conn(entries):
    conn = Connection(
        host="localhost", port=6379, encoder=None, decoder=_decoder
    )
    conn._connection = _FakeRedis(entries)
    return conn


class TestGetHistory(unittest.IsolatedAsyncioTestCase):
    async def test_undecodable_entry_is_logged_and_skipped(self):
        conn = _make_conn([GOOD_OLD, BAD, GOOD_NEW])

        with self.assertLogs(
            "home.redis.gateway.client.storage", level="ERROR"
        ) as logs:
            history = await conn.get_history("key", 3)

        self.assertEqual(history, [("3.0", 3), ("1.0", 1)])
        self.assertIn('{"value": null}', logs.output[0])
        self.assertIn("TypeError", logs.output[0])


class TestGetHistoryRange(unittest.IsolatedAsyncioTestCase):
    async def test_undecodable_entry_is_logged_and_skipped(self):
        conn = _make_conn([GOOD_OLD, BAD, GOOD_NEW])

        with self.assertLogs(
            "home.redis.gateway.client.storage", level="ERROR"
        ):
            history = await conn.get_history_range("key", 0.0, 10.0)

        self.assertEqual(history, [("3.0", 3), ("1.0", 1)])


class TestGet(unittest.IsolatedAsyncioTestCase):
    async def test_returns_latest_entry(self):
        conn = _make_conn([GOOD_OLD, GOOD_NEW])

        self.assertEqual(await conn.get("key"), 3)

    async def test_undecodable_latest_entry_returns_none(self):
        conn = _make_conn([GOOD_OLD, BAD])

        with self.assertLogs(
            "home.redis.gateway.client.storage", level="ERROR"
        ):
            self.assertIsNone(await conn.get("key"))
