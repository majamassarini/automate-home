# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Unit tests for home.redis.gateway.client.storage.Connection.

An entry that the decoder cannot handle (e.g. a null where an int is
expected) is logged and skipped, instead of failing the whole read. A
range read only reads the entries in the range.
"""

import json
import unittest

from home.redis.server import Server
from home.redis.gateway.client.storage import Connection
from home.redis.memory import Memory

decoded = []


def _decoder(obj):
    decoded.append(obj)
    if "value" in obj:
        return int(obj["value"])  # TypeError on None
    return obj


def _entry(ts, payload):
    return "{}:{}".format(ts, json.dumps(payload))


GOOD_OLD = _entry(1.0, {"value": 1})
BAD = _entry(2.0, {"value": None})
GOOD_NEW = _entry(3.0, {"value": 3})


async def _make_conn(entries):
    """A connection to a Redis holding the entries in the history "key",
    each scored by its timestamp."""
    conn = Connection(
        server=Server("localhost", 6379, ""), encoder=None, decoder=_decoder
    )
    conn._connection = Memory().client()
    await conn._connection.zadd(
        "key", {entry: float(entry.split(":")[0]) for entry in entries}
    )
    decoded.clear()
    return conn


class TestGetHistory(unittest.IsolatedAsyncioTestCase):
    async def test_undecodable_entry_is_logged_and_skipped(self):
        conn = await _make_conn([GOOD_OLD, BAD, GOOD_NEW])

        with self.assertLogs(
            "home.redis.gateway.client.storage", level="ERROR"
        ) as logs:
            history = await conn.get_history("key", 3)

        self.assertEqual(history, [("3.0", 3), ("1.0", 1)])
        self.assertIn('{"value": null}', logs.output[0])
        self.assertIn("TypeError", logs.output[0])


class TestGetHistoryRange(unittest.IsolatedAsyncioTestCase):
    async def test_undecodable_entry_is_logged_and_skipped(self):
        conn = await _make_conn([GOOD_OLD, BAD, GOOD_NEW])

        with self.assertLogs(
            "home.redis.gateway.client.storage", level="ERROR"
        ):
            history = await conn.get_history_range("key", 0.0, 10.0)

        self.assertEqual(history, [("3.0", 3), ("1.0", 1)])

    async def test_only_the_entries_in_the_range_are_read(self):
        conn = await _make_conn([GOOD_OLD, BAD, GOOD_NEW])

        history = await conn.get_history_range("key", 2.5, 10.0)

        self.assertEqual(history, [("3.0", 3)])
        self.assertEqual([{"value": 3}], decoded)


class TestGet(unittest.IsolatedAsyncioTestCase):
    async def test_returns_latest_entry(self):
        conn = await _make_conn([GOOD_OLD, GOOD_NEW])

        self.assertEqual(await conn.get("key"), 3)

    async def test_undecodable_latest_entry_returns_none(self):
        conn = await _make_conn([GOOD_OLD, BAD])

        with self.assertLogs(
            "home.redis.gateway.client.storage", level="ERROR"
        ):
            self.assertIsNone(await conn.get("key"))
