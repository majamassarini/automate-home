# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import asyncio
import logging
import json
import time

# Returned by Connection._loads() when an entry cannot be decoded.
UNDECODABLE = object()


class Connection(object):
    def __init__(self, server, encoder, decoder):
        """
        :param server: the Redis server (:class:`home.redis.server.Server`)
        """
        self._server = server
        self._encoder = encoder
        self._decoder = decoder
        self._connection = None

        self._logger = logging.getLogger(__name__)

    async def connect(self):
        self._connection = self._server.client_of_many(200)

    async def disconnect(self):
        if self._connection:
            await self._connection.aclose()

    def _loads(self, key, serialization):
        """Decode one stored entry; log and return UNDECODABLE on failure.

        A single malformed entry (e.g. a null where an int is expected)
        must not make the whole read fail.
        """
        try:
            return json.loads(serialization, object_hook=self._decoder)
        except Exception:
            self._logger.exception(
                "could not decode {} from key {}, entry skipped".format(
                    serialization, key
                )
            )
            return UNDECODABLE

    async def get(self, key):
        if self._connection:
            serializations = await self._connection.zrange(key, -1, -1)
            for entry in serializations:
                serialization = entry[entry.find(":") + 1 :]
                obj = self._loads(key, serialization)
                if obj is UNDECODABLE:
                    return None
                self._logger.debug("get key {} -> {}".format(key, obj))
                return obj
        else:
            self._logger.warning("Redis connection not ready yet")

    async def get_history(self, key, num_of_events):
        if self._connection:
            serializations = await self._connection.zrange(
                key, -num_of_events, -1
            )
            history = list()
            for entry in serializations:
                colon = entry.find(":")
                t = entry[0:colon]
                serialization = entry[colon + 1 :]
                deserialization = self._loads(key, serialization)
                if deserialization is UNDECODABLE:
                    continue
                history.append((t, deserialization))
            history.reverse()
            self._logger.debug(
                "get_history for key {} -> {}".format(key, history)
            )
            return history
        else:
            self._logger.warning("Redis connection not ready yet")

    async def get_history_range(self, key, start_ts: float, end_ts: float):
        """
        The entries of key saved from start_ts to end_ts, newest first:
        only those are read, each entry is scored by the time it was
        saved.

        >>> import asyncio, json
        >>> from home.redis.memory import Memory
        >>> from home.redis.server import Server
        >>> connection = Connection(Server("redis", 6379, ""), None, None)
        >>> connection._connection = Memory().client()
        >>> asyncio.run(connection._connection.zadd("Appliance lamp", {
        ...     '10.0:{"on": false}': 10.0, '20.0:{"on": true}': 20.0,
        ...     '30.0:{"on": false}': 30.0}))
        3
        >>> asyncio.run(connection.get_history_range("Appliance lamp", 15.0, 30.0))
        [('30.0', {'on': False}), ('20.0', {'on': True})]
        """
        if self._connection:
            serializations = await self._connection.zrangebyscore(
                key, start_ts, end_ts
            )
            history = []
            for entry in serializations:
                colon = entry.find(":")
                deserialization = self._loads(key, entry[colon + 1 :])
                if deserialization is UNDECODABLE:
                    continue
                history.append((entry[0:colon], deserialization))
            history.reverse()
            return history
        else:
            self._logger.warning("Redis connection not ready yet")
            return []

    async def set(self, key, obj):
        """
        Save obj in the history of key, scored by the time it is saved.

        >>> import asyncio, json
        >>> from home.redis.memory import Memory
        >>> from home.redis.server import Server
        >>> connection = Connection(
        ...     Server("redis", 6379, ""), json.JSONEncoder, None)
        >>> connection._connection = Memory().client()
        >>> asyncio.run(connection.set("Appliance lamp", {"on": True}))
        >>> (entry,) = asyncio.run(connection._connection.zrange("Appliance lamp", 0, -1))
        >>> score = connection._connection._memory.sorted_sets["Appliance lamp"][entry]
        >>> entry == '{}:{{"on": true}}'.format(score)
        True
        """
        if self._connection:
            if obj:
                s = json.dumps(obj, cls=self._encoder)
                now = time.time()
                entry = "{}:{}".format(now, s)
                await self._connection.zadd(key, {entry: now})
                self._logger.debug("set key {} -> {}".format(key, entry))
        else:
            self._logger.warning("Redis connection not ready yet")


class Stub(Connection):
    async def get(self, key):
        self._logger.debug("read nothing on redis stub")
        await asyncio.sleep(86400)  # one day
        return json.loads("", object_hook=self._decoder)

    async def set(self, key, obj):
        s = json.dumps(obj, cls=self._encoder)
        entry = "{}:{}".format(time.time(), s)
        self._logger.debug("set key {} -> {}".format(key, entry))
