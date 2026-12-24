# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
An in-memory Redis, for examples and tests: the few commands of
``redis.asyncio.Redis`` (``decode_responses=True``) that publishing and
following a configuration send, and that the brain's records
(:mod:`home.redis.records`) send to their streams. Every client of one :class:`Memory`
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
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple


class Memory(object):
    """The keys and channels the clients share."""

    def __init__(self) -> None:
        self.values: Dict[str, str] = {}
        self.channels: Dict[str, List["asyncio.Queue[Dict[str, Any]]"]] = {}
        self.streams: Dict[str, List[Tuple[str, Dict[str, str]]]] = {}
        self.added = asyncio.Event()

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

    async def xadd(
        self,
        name: str,
        fields: Dict[str, str],
        id: str,
        minid: str,
        approximate: bool,
    ) -> str:
        """Add an entry with an explicit id, greater than the last one,
        and remove the entries older than minid (exactly, even when
        approximate)."""
        entries = self._memory.streams.setdefault(name, [])
        if entries and _key(id) <= _key(entries[-1][0]):
            raise ValueError(
                "ERR The ID specified in XADD is equal or smaller"
            )
        entries.append((id, dict(fields)))
        entries[:] = [e for e in entries if _key(e[0]) >= _key(minid)]
        self._memory.added.set()
        self._memory.added = asyncio.Event()
        return id

    async def xrange(
        self,
        name: str,
        min: str = "-",
        max: str = "+",
        count: Optional[int] = None,
    ) -> List[Tuple[str, Dict[str, str]]]:
        low, high = _key(min, start=True), _key(max, start=False)
        found = [
            e
            for e in self._memory.streams.get(name, [])
            if low <= _key(e[0]) <= high
        ]
        return found[:count] if count else found

    async def xrevrange(
        self,
        name: str,
        max: str = "+",
        min: str = "-",
        count: Optional[int] = None,
    ) -> List[Tuple[str, Dict[str, str]]]:
        found = list(reversed(await self.xrange(name, min, max)))
        return found[:count] if count else found

    async def xread(
        self, streams: Dict[str, str], block: Optional[int] = None
    ) -> List[Tuple[str, List[Tuple[str, Dict[str, str]]]]]:
        """The entries after the given ids, waiting up to block
        milliseconds for one."""
        answer = self._after(streams)
        if not answer and block is not None:
            try:
                await asyncio.wait_for(self._memory.added.wait(), block / 1000)
            except asyncio.TimeoutError:
                return []
            answer = self._after(streams)
        return answer

    def _after(
        self, streams: Dict[str, str]
    ) -> List[Tuple[str, List[Tuple[str, Dict[str, str]]]]]:
        answer = []
        for name, last in streams.items():
            after = [
                e
                for e in self._memory.streams.get(name, [])
                if _key(e[0]) > _key(last)
            ]
            if after:
                answer.append((name, after))
        return answer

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


def _key(id: str, start: bool = True) -> Tuple[float, float]:
    """A stream id as a pair to compare: "-" and "+" are the extremes, and
    milliseconds alone their first sequence as a start, their last as an
    end."""
    if id == "-":
        return (float("-inf"), float("-inf"))
    if id == "+":
        return (float("inf"), float("inf"))
    milliseconds, _, sequence = id.partition("-")
    if not sequence:
        return (float(milliseconds), float("-inf") if start else float("inf"))
    return (float(milliseconds), float(sequence))
