# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Follow the configuration the brain publishes in Redis
(:mod:`home.redis.configuration`): each new revision, once.

The channel is subscribed before the record is read, so a revision the
brain publishes meanwhile isn't missed. A listener started before the
brain waits for it. When Redis goes away, the follower connects again,
and reads the record anew: it may have missed a revision meanwhile.
"""

import asyncio
import logging
from typing import Any, AsyncIterator, Callable, Optional

import redis.asyncio as aioredis

from home.configuration.published import Published, key

#: seconds between two attempts to reach Redis
RETRY_SECONDS = 5.0


class Brain(object):
    """
    The configuration a node publishes, revision after revision.

    A listener following the brain, on an in-memory Redis
    (:mod:`home.redis.memory`): it waits until the brain publishes, gets
    each revision once, and the next one when it comes.

    >>> import datetime
    >>> from pathlib import Path
    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import Group, Source
    >>> from home.redis.configuration import publish
    >>> from home.redis.memory import Memory
    >>> def configuration(*groups):
    ...     configuration = Configuration(addresses={})
    ...     for group in groups:
    ...         configuration.add(Group(group, None, Source("gruppi.yaml", 1)))
    ...     return Published.of(
    ...         configuration, Path("/srv/my-home"), "brain",
    ...         datetime.datetime(2026, 12, 24, 8, tzinfo=datetime.timezone.utc))
    >>> async def example():
    ...     memory = Memory()
    ...     revisions = Brain(memory.client, "brain").revisions()
    ...     waiting = asyncio.create_task(revisions.__anext__())
    ...     await asyncio.sleep(0.01)
    ...     print("the brain hasn't published yet:", not waiting.done())
    ...     first, second = configuration("luci"), configuration("luci", "tende")
    ...     await publish(memory.client(), first)
    ...     print("first:", (await waiting).revision == first.revision)
    ...     await publish(memory.client(), first)  # restarted, same files
    ...     await publish(memory.client(), second)
    ...     print("then:", (await revisions.__anext__()).revision == second.revision)
    ...     await revisions.aclose()
    >>> asyncio.run(example())
    the brain hasn't published yet: True
    first: True
    then: True
    """

    def __init__(
        self,
        connect: Callable[[], Any],
        node: str,
        retry_seconds: float = RETRY_SECONDS,
    ):
        """
        :param connect: makes a Redis client (``redis.asyncio.Redis``,
            with ``decode_responses=True``)
        :param node: the node to follow, the brain (``config:<node>``)
        :param retry_seconds: how long to wait before reaching Redis again
        """
        self._connect = connect
        self._node = node
        self._retry_seconds = retry_seconds
        self._revision: Optional[str] = None
        self._logger = logging.getLogger(__name__)

    @property
    def key(self) -> str:
        return key(self._node)

    async def revisions(self) -> AsyncIterator[Published]:
        """Each configuration the node publishes, starting from the one it
        published last; a revision it publishes again isn't repeated."""
        while True:
            client = self._connect()
            try:
                async for published in self._follow(client):
                    yield published
            except (aioredis.RedisError, OSError) as error:
                self._logger.error(
                    "lost Redis following {}: {}; again in {} s".format(
                        self.key, error, self._retry_seconds
                    )
                )
            finally:
                await client.aclose()
            await asyncio.sleep(self._retry_seconds)

    async def _follow(self, client: Any) -> AsyncIterator[Published]:
        pubsub = client.pubsub()
        try:
            await pubsub.subscribe(self.key)
            published = await self._read(client)
            if published is None and self._revision is None:
                self._logger.info(
                    "waiting for {} to publish its configuration under"
                    " {}".format(self._node, self.key)
                )
            if published is not None:
                yield published
            async for message in pubsub.listen():
                if message.get("type") != "message":
                    continue
                if message.get("data") == self._revision:
                    continue
                published = await self._read(client)
                if published is not None:
                    yield published
        finally:
            await pubsub.aclose()

    async def _read(self, client: Any) -> Optional[Published]:
        """The record, when it is there, readable and new."""
        text = await client.get(self.key)
        if text is None:
            return None
        try:
            published = Published.from_json(text)
        except (ValueError, TypeError, KeyError) as error:
            self._logger.error("can't read {}: {}".format(self.key, error))
            return None
        if published.revision == self._revision:
            return None
        self._revision = published.revision
        return published
