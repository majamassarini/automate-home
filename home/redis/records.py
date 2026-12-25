# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The brain's records (:mod:`home.record`) in two Redis streams:

- ``records:deliveries``: every record;
- ``records:changes``: the records that are changes (a state that went to
  another VALUE, or a value of a single-state appliance).

Both keep only the last days (seven by default): each write trims the
entries older than that. A record's id is its entries' id, so a reader
finds a record by id, reads a time range, or follows the streams from
the last id it saw, and catches up on what it missed after an outage.

>>> import asyncio, time
>>> import home
>>> from home.redis.memory import Memory
>>> from home.record import Ids, Record, WebUI
>>> async def example():
...     records, ids, now = Records(Memory().client(), KEPT_FOR), Ids(), time.time()
...     change = Record(ids.next(now), now, "lamp", WebUI(), "Off", "Forced On",
...                     [], True, None, [], [], [])
...     await records.write(change)
...     delivery = Record(ids.next(now + 1), now + 1, "lamp", WebUI(),
...                       "Forced On", "Forced On", [], False, change.id, [], [], [])
...     await records.write(delivery)
...     deliveries = await records.between(DELIVERIES, now - 1, now + 2)
...     changes = await records.between(CHANGES, now - 1, now + 2)
...     print(len(deliveries), len(changes))
...     print((await records.find(delivery.id)).caused_by == change.id)
>>> asyncio.run(example())
2 1
True
"""

import json
import logging
import time
from typing import Any, List, Optional, Tuple

from home.record import Record

DELIVERIES = "records:deliveries"
CHANGES = "records:changes"
#: how long records are kept by default, in seconds
KEPT_FOR = 7 * 86400
#: the field holding a record in a stream entry
FIELD = "record"


def id_at(timestamp: float) -> str:
    """
    The smallest stream id at a time.

    >>> id_at(1700000000.5)
    '1700000000500-0'
    """
    return "{}-0".format(int(timestamp * 1000))


class Records(object):
    """The records' streams, through a Redis client (``redis.asyncio.Redis``
    with ``decode_responses=True``, or :class:`home.redis.memory.Client`),
    keeping them for kept_for seconds."""

    def __init__(self, client: Any, kept_for: float):
        self._client = client
        self._kept_for = kept_for
        self._logger = logging.getLogger(__name__)

    async def write(self, record: Record) -> None:
        """
        Add the record to its streams, trimming what is older than the
        days they keep. A failure is logged, never raised: keeping a
        record must not stop a delivery.

        >>> import asyncio, time
        >>> from home.redis.memory import Memory
        >>> from home.record import Record, WebUI
        >>> client = Memory().client()
        >>> records = Records(client, kept_for=60)
        >>> now = time.time()
        >>> def a_record(seconds_ago, changes):
        ...     when = now - seconds_ago
        ...     return Record(id_at(when), when, "lamp", WebUI(), "Off", "On",
        ...                   [], changes, None, [], [], [])
        >>> async def example():
        ...     await records.write(a_record(120, True))  # older than a minute
        ...     await records.write(a_record(1, True))
        ...     await records.write(a_record(0, False))
        ...     return [len(await client.xrange(s, "-", "+")) for s in (DELIVERIES, CHANGES)]
        >>> asyncio.run(example())
        [2, 1]
        """
        streams = [DELIVERIES] + ([CHANGES] if record.changes else [])
        data = json.dumps(record.to_dict())
        oldest = id_at(time.time() - self._kept_for)
        for stream in streams:
            try:
                await self._client.xadd(
                    stream,
                    {FIELD: data},
                    id=record.id,
                    minid=oldest,
                    approximate=True,
                )
            except Exception as error:
                self._logger.warning(
                    "record %s not kept in %s: %s", record.id, stream, error
                )

    async def between(
        self,
        stream: str,
        start: float,
        end: float,
    ) -> List[Record]:
        """
        The records of stream from start to end (POSIX timestamps), oldest
        first.

        >>> import asyncio, time
        >>> from home.redis.memory import Memory
        >>> from home.record import Record, WebUI
        >>> records, now = Records(Memory().client(), kept_for=KEPT_FOR), time.time()
        >>> async def example():
        ...     for seconds_ago in (30, 20, 10):
        ...         when = now - seconds_ago
        ...         await records.write(Record(id_at(when), when, "lamp", WebUI(),
        ...                                    "Off", "On", [], True, None, [], [], []))
        ...     found = await records.between(DELIVERIES, now - 25, now - 10)
        ...     return [round(now - r.time) for r in found]
        >>> asyncio.run(example())
        [20, 10]
        """
        # an id of milliseconds alone is their first entry as a start,
        # their last as an end
        entries = await self._client.xrange(
            stream, str(int(start * 1000)), str(int(end * 1000))
        )
        return self._records(entries)

    async def latest(self, stream: str, count: int) -> List[Record]:
        """
        The last count records of stream, newest first.

        >>> import asyncio, time
        >>> from home.redis.memory import Memory
        >>> from home.record import Ids, Record, WebUI
        >>> records, ids, now = Records(Memory().client(), KEPT_FOR), Ids(), time.time()
        >>> async def example():
        ...     for state in ("On", "Off", "Forced On"):
        ...         await records.write(Record(ids.next(now), now, "lamp", WebUI(),
        ...                                    "Off", state, [], True, None, [], [], []))
        ...     return [r.new_state for r in await records.latest(CHANGES, 2)]
        >>> asyncio.run(example())
        ['Forced On', 'Off']
        """
        return self._records(await self._client.xrevrange(stream, count=count))

    async def find(self, id: str) -> Optional[Record]:
        """
        The record with that id, if it's still kept.

        >>> import asyncio, time
        >>> from home.redis.memory import Memory
        >>> from home.record import Ids, Record, WebUI
        >>> records, ids, now = Records(Memory().client(), KEPT_FOR), Ids(), time.time()
        >>> change = Record(ids.next(now), now, "lamp", WebUI(), "Off", "On", [],
        ...                 True, None, [], [], [])
        >>> asyncio.run(records.write(change))
        >>> asyncio.run(records.find(change.id)) == change
        True
        >>> print(asyncio.run(records.find("1-0")))
        None
        """
        found = self._records(await self._client.xrange(DELIVERIES, id, id))
        return found[0] if found else None

    async def after(
        self, stream: str, last_id: str, block: int
    ) -> List[Record]:
        """
        The records of stream after last_id, oldest first, waiting up to
        block milliseconds for one when there is none. Following a stream
        from the last id seen resumes it after a reconnection.

        >>> import asyncio, time
        >>> from home.redis.memory import Memory
        >>> from home.record import Ids, Record, WebUI
        >>> memory, ids, now = Memory(), Ids(), time.time()
        >>> brain = Records(memory.client(), KEPT_FOR)
        >>> web_ui = Records(memory.client(), KEPT_FOR)
        >>> def a_change(state):
        ...     return Record(ids.next(now), now, "lamp", WebUI(), "Off", state,
        ...                   [], True, None, [], [], [])
        >>> async def example():
        ...     seen = a_change("On")
        ...     await brain.write(seen)
        ...     # the web UI was away for these two
        ...     await brain.write(a_change("Off"))
        ...     await brain.write(a_change("Forced On"))
        ...     missed = await web_ui.after(CHANGES, seen.id, block=10)
        ...     print([r.new_state for r in missed])
        ...     print(await web_ui.after(CHANGES, missed[-1].id, block=10))
        >>> asyncio.run(example())
        ['Off', 'Forced On']
        []
        """
        answer = await self._client.xread({stream: last_id}, block=block)
        entries: List[Tuple[str, Any]] = []
        for _, stream_entries in answer or []:
            entries.extend(stream_entries)
        return self._records(entries)

    def _records(self, entries: List[Tuple[str, Any]]) -> List[Record]:
        records = []
        for id, fields in entries:
            try:
                records.append(Record.from_dict(json.loads(fields[FIELD])))
            except Exception as error:
                self._logger.error("record %s can't be read: %s", id, error)
        return records


class Nowhere(object):
    """
    Nothing kept: a node without records.

    >>> import asyncio
    >>> from home.record import Record, WebUI
    >>> asyncio.run(Nowhere().write(Record("1-0", 0.0, "lamp", WebUI(), "Off",
    ...                                    "On", [], True, None, [], [], [])))
    """

    async def write(self, record: Record) -> None:
        pass
