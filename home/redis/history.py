# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The appliances' history in Redis: a sorted set per appliance
(:func:`home.redis.gateway.client.appliance.key_of`), each entry
``"<timestamp>:<json>"`` scored by its timestamp, so a time range is read
by score. The brain keeps it for as long as the records
(:mod:`home.redis.records`): older entries are removed, except the
latest, which the appliance's state is restored from.

Histories saved before the entries were scored have every score 0:
they are rescored from the entries' timestamps once, when the brain
starts.
"""

import asyncio
import logging
import time
from typing import Any, List


class History(object):
    """
    The histories of some appliances, kept for kept_for seconds.

    >>> import asyncio
    >>> from home.redis.memory import Memory
    >>> client = Memory().client()
    >>> history = History(client, ["Appliance lamp"], 600.0, 3600.0)

    A history saved before the entries were scored is rescored:

    >>> asyncio.run(client.zadd("Appliance lamp", {
    ...     '1000.0:{"on": false}': 0, '1500.0:{"on": true}': 0}))
    2
    >>> asyncio.run(history.rescore())
    2
    >>> asyncio.run(client.zrangebyscore("Appliance lamp", 1200, "+inf"))
    ['1500.0:{"on": true}']

    The entries older than kept_for go, but the latest stays even when it
    is older:

    >>> asyncio.run(history.trim(1700.0))
    1
    >>> asyncio.run(history.trim(9999.0))
    0
    >>> asyncio.run(client.zrange("Appliance lamp", 0, -1))
    ['1500.0:{"on": true}']
    """

    def __init__(
        self, client: Any, keys: List[str], kept_for: float, every: float
    ):
        """
        :param client: a ``redis.asyncio.Redis`` with
            ``decode_responses=True``
        :param keys: the keys of the histories
        :param kept_for: seconds an entry is kept
        :param every: seconds between two trims
        """
        self._client = client
        self._keys = list(keys)
        self._kept_for = kept_for
        self._every = every
        self._logger = logging.getLogger(__name__)

    async def rescore(self) -> int:
        """
        Score each entry with score 0 by its timestamp; how many. An
        entry without a timestamp is logged and left as it is.
        """
        rescored = 0
        for key in self._keys:
            scores = {}
            for entry in await self._client.zrangebyscore(key, 0, 0):
                try:
                    scores[entry] = float(entry[: entry.find(":")])
                except ValueError:
                    self._logger.warning(
                        "{}: an entry without a timestamp: {}".format(
                            key, entry[:80]
                        )
                    )
            if scores:
                await self._client.zadd(key, scores)
                rescored += len(scores)
        return rescored

    async def trim(self, now: float) -> int:
        """
        Remove the entries saved more than kept_for seconds before now,
        but the latest of each history; how many.

        :param now: the time, as ``time.time()`` gives it
        """
        since = now - self._kept_for
        removed = 0
        for key in self._keys:
            if await self._client.zcount(key, since, "+inf"):
                removed += await self._client.zremrangebyscore(
                    key, "-inf", "({}".format(since)
                )
            else:
                removed += await self._client.zremrangebyrank(key, 0, -2)
        return removed

    async def run(self) -> None:
        """
        Rescore the histories, then trim them every ``every`` seconds,
        for ever. A failure is logged, and tried again the next time.

        >>> import asyncio
        >>> from home.redis.memory import Memory
        >>> client = Memory().client()
        >>> asyncio.run(client.zadd("Appliance lamp", {
        ...     '1000.0:{"on": false}': 0, '{}:{{"on": true}}'.format(time.time()): 0}))
        2
        >>> async def once():
        ...     running = asyncio.create_task(
        ...         History(client, ["Appliance lamp"], 600.0, 3600.0).run())
        ...     await asyncio.sleep(0.01)
        ...     running.cancel()
        >>> asyncio.run(once())
        >>> len(asyncio.run(client.zrange("Appliance lamp", 0, -1)))
        1
        """
        try:
            rescored = await self.rescore()
            if rescored:
                self._logger.info(
                    "rescored {} entries of the history".format(rescored)
                )
        except Exception as error:
            self._logger.error("history not rescored: {}".format(error))
        while True:
            try:
                await self.trim(time.time())
            except Exception as error:
                self._logger.error("history not trimmed: {}".format(error))
            await asyncio.sleep(self._every)
