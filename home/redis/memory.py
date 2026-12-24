# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
An in-memory Redis, for examples and tests: the few commands of
``redis.asyncio.Redis`` (``decode_responses=True``) that publishing and
following a configuration send. Every client of one :class:`Memory`
shares its keys and channels.

>>> import asyncio
>>> async def example():
...     memory = Memory()
...     listener, brain = memory.client(), memory.client()
...     pubsub = listener.pubsub()
...     await pubsub.subscribe("config:brain")
...     await brain.set("config:brain", '{"format": 2}')
...     await brain.publish("config:brain", "252b0dd20037")
...     messages = pubsub.listen()
...     print(await messages.__anext__())
...     print(await messages.__anext__())
...     print(await listener.get("config:brain"))
...     await pubsub.aclose()
>>> asyncio.run(example())
{'type': 'subscribe', 'channel': 'config:brain', 'data': 1}
{'type': 'message', 'channel': 'config:brain', 'data': '252b0dd20037'}
{"format": 2}
"""

import asyncio
from typing import Any, AsyncIterator, Dict, List, Optional


class Memory(object):
    """The keys and channels the clients share."""

    def __init__(self) -> None:
        self.values: Dict[str, str] = {}
        self.channels: Dict[str, List["asyncio.Queue[Dict[str, Any]]"]] = {}

    def client(self) -> "Client":
        """A client: give the method where a Redis client is made."""
        return Client(self)


class Client(object):
    def __init__(self, memory: Memory):
        self._memory = memory

    async def get(self, key: str) -> Optional[str]:
        return self._memory.values.get(key)

    async def set(self, key: str, value: str) -> None:
        self._memory.values[key] = value

    async def publish(self, channel: str, data: str) -> int:
        """Send data to the subscribers of channel; how many they are."""
        subscribers = self._memory.channels.get(channel, [])
        for queue in subscribers:
            queue.put_nowait(
                {"type": "message", "channel": channel, "data": data}
            )
        return len(subscribers)

    def pubsub(self) -> "PubSub":
        return PubSub(self._memory)

    async def aclose(self) -> None:
        pass


class PubSub(object):
    def __init__(self, memory: Memory):
        self._memory = memory
        self._queue: "asyncio.Queue[Dict[str, Any]]" = asyncio.Queue()
        self._channels: List[str] = []

    async def subscribe(self, channel: str) -> None:
        self._memory.channels.setdefault(channel, []).append(self._queue)
        self._channels.append(channel)
        self._queue.put_nowait(
            {"type": "subscribe", "channel": channel, "data": 1}
        )

    async def listen(self) -> AsyncIterator[Dict[str, Any]]:
        while True:
            yield await self._queue.get()

    async def aclose(self) -> None:
        for channel in self._channels:
            self._memory.channels[channel].remove(self._queue)
        self._channels = []
