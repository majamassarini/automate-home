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
    """
    A client of a :class:`Memory`: what one client writes, another reads.

    >>> import asyncio
    >>> memory = Memory()
    >>> one, another = memory.client(), memory.client()
    >>> asyncio.run(one.set("config:brain", "{}"))
    >>> asyncio.run(another.get("config:brain"))
    '{}'
    """

    def __init__(self, memory: Memory):
        self._memory = memory

    async def get(self, key: str) -> Optional[str]:
        """
        The value of key, None when there is none.

        >>> import asyncio
        >>> print(asyncio.run(Memory().client().get("nothing")))
        None
        """
        return self._memory.values.get(key)

    async def set(self, key: str, value: str) -> None:
        """
        Set the value of key, replacing the one it had.

        >>> import asyncio
        >>> client = Memory().client()
        >>> asyncio.run(client.set("key", "one"))
        >>> asyncio.run(client.set("key", "two"))
        >>> asyncio.run(client.get("key"))
        'two'
        """
        self._memory.values[key] = value

    async def publish(self, channel: str, data: str) -> int:
        """
        Send data to the subscribers of channel; how many they are.

        >>> import asyncio
        >>> asyncio.run(Memory().client().publish("nobody listens", "hello"))
        0
        """
        subscribers = self._memory.channels.get(channel, [])
        for queue in subscribers:
            queue.put_nowait(
                {"type": "message", "channel": channel, "data": data}
            )
        return len(subscribers)

    def pubsub(self) -> "PubSub":
        """A :class:`PubSub` to subscribe to channels with."""
        return PubSub(self._memory)

    async def xadd(
        self,
        name: str,
        fields: Dict[str, str],
        id: str,
        minid: str,
        approximate: bool,
    ) -> str:
        """
        Add an entry to the stream name with an explicit id, greater than
        its last one, and remove the entries older than minid (exactly,
        even when approximate). The entry's id.

        >>> import asyncio
        >>> client = Memory().client()
        >>> async def example():
        ...     await client.xadd("s", {"n": "1"}, id="1000-0", minid="0-0", approximate=True)
        ...     await client.xadd("s", {"n": "2"}, id="2000-0", minid="1500-0", approximate=True)
        ...     return await client.xrange("s", "-", "+")
        >>> asyncio.run(example())
        [('2000-0', {'n': '2'})]
        >>> asyncio.run(client.xadd("s", {"n": "3"}, id="2000-0", minid="0-0", approximate=True))
        Traceback (most recent call last):
        ...
        ValueError: ERR The ID specified in XADD is equal or smaller
        """
        entries = self._memory.streams.setdefault(name, [])
        if entries and _key(id, True) <= _key(entries[-1][0], True):
            raise ValueError(
                "ERR The ID specified in XADD is equal or smaller"
            )
        entries.append((id, dict(fields)))
        entries[:] = [
            e for e in entries if _key(e[0], True) >= _key(minid, True)
        ]
        self._memory.added.set()
        self._memory.added = asyncio.Event()
        return id

    async def xrange(
        self, name: str, min: str, max: str
    ) -> List[Tuple[str, Dict[str, str]]]:
        """
        The entries of the stream name from min to max, oldest first. "-"
        and "+" are its first and last entries; milliseconds alone their
        first entry as min, their last as max.

        >>> import asyncio
        >>> client = Memory().client()
        >>> async def example():
        ...     for id in ("1000-0", "1000-1", "2000-0"):
        ...         await client.xadd("s", {}, id=id, minid="0-0", approximate=True)
        ...     every = await client.xrange("s", "-", "+")
        ...     in_a_millisecond = await client.xrange("s", "1000", "1000")
        ...     one = await client.xrange("s", "1000-1", "1000-1")
        ...     return [[id for id, _ in found] for found in (every, in_a_millisecond, one)]
        >>> asyncio.run(example())
        [['1000-0', '1000-1', '2000-0'], ['1000-0', '1000-1'], ['1000-1']]
        """
        low, high = _key(min, True), _key(max, False)
        return [
            e
            for e in self._memory.streams.get(name, [])
            if low <= _key(e[0], True) <= high
        ]

    async def xrevrange(
        self, name: str, count: int
    ) -> List[Tuple[str, Dict[str, str]]]:
        """
        The last count entries of the stream name, newest first.

        >>> import asyncio
        >>> client = Memory().client()
        >>> async def example():
        ...     for id in ("1000-0", "2000-0", "3000-0"):
        ...         await client.xadd("s", {}, id=id, minid="0-0", approximate=True)
        ...     return [id for id, _ in await client.xrevrange("s", count=2)]
        >>> asyncio.run(example())
        ['3000-0', '2000-0']
        """
        return list(reversed(await self.xrange(name, "-", "+")))[:count]

    async def xread(
        self, streams: Dict[str, str], block: int
    ) -> List[Tuple[str, List[Tuple[str, Dict[str, str]]]]]:
        """
        The entries of each stream after its given id, waiting up to block
        milliseconds for one when there is none; [] when none came.

        >>> import asyncio
        >>> memory = Memory()
        >>> writer, reader = memory.client(), memory.client()
        >>> async def example():
        ...     waiting = asyncio.create_task(reader.xread({"s": "0-0"}, block=1000))
        ...     await asyncio.sleep(0)
        ...     await writer.xadd("s", {"n": "1"}, id="1000-0", minid="0-0", approximate=True)
        ...     print(await waiting)
        ...     print(await reader.xread({"s": "1000-0"}, block=10))
        >>> asyncio.run(example())
        [('s', [('1000-0', {'n': '1'})])]
        []
        """
        answer = self._after(streams)
        if not answer:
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
                if _key(e[0], True) > _key(last, True)
            ]
            if after:
                answer.append((name, after))
        return answer

    async def aclose(self) -> None:
        pass


class PubSub(object):
    """
    Subscriptions to channels: what is published on them, in order.

    >>> import asyncio
    >>> memory = Memory()
    >>> async def example():
    ...     pubsub = memory.client().pubsub()
    ...     await pubsub.subscribe("news")
    ...     await memory.client().publish("news", "it rains")
    ...     messages = pubsub.listen()
    ...     print((await messages.__anext__())["type"])
    ...     print((await messages.__anext__())["data"])
    ...     await pubsub.aclose()
    ...     print(await memory.client().publish("news", "it stopped"))
    >>> asyncio.run(example())
    subscribe
    it rains
    0
    """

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


def _key(id: str, start: bool) -> Tuple[float, float]:
    """
    A stream id as a pair to compare: "-" and "+" are the extremes, and
    milliseconds alone their first sequence as a start, their last as an
    end.

    >>> _key("1000-2", True)
    (1000.0, 2.0)
    >>> _key("1000", True) < _key("1000-0", True) <= _key("1000-9", True) < _key("1000", False)
    True
    >>> _key("-", True) < _key("0-0", True) < _key("+", False)
    True
    """
    if id == "-":
        return (float("-inf"), float("-inf"))
    if id == "+":
        return (float("inf"), float("inf"))
    milliseconds, _, sequence = id.partition("-")
    if not sequence:
        return (float(milliseconds), float("-inf") if start else float("inf"))
    return (float(milliseconds), float(sequence))
