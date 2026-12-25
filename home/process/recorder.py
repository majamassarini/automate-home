# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The records of the deliveries (:mod:`home.record`): made with
increasing ids, and kept where the process keeps them."""

import logging
import time
from typing import Any, Iterable, Optional

from home import record as records


class Recorder(object):
    """
    Makes the records of the deliveries and keeps them: in
    :class:`home.redis.records.Records`, or nowhere
    (:class:`home.redis.records.Nowhere`). Keeping a record never stops a
    delivery: a failure is logged.

    >>> import asyncio
    >>> import home
    >>> from home.record import WebUI
    >>> class Kept:
    ...     async def write(self, record):
    ...         print("kept", record.old_state, "->", record.new_state)
    >>> recorder = Recorder(Kept())
    >>> lamp = home.appliance.light.Appliance("lamp", [])
    >>> forced = home.appliance.light.event.forced.Event
    >>> old_state, new_state = lamp.notify(forced.On)
    >>> change = recorder.new(lamp, WebUI(), [forced.On], old_state, new_state, None)
    >>> again = recorder.new(lamp, WebUI(), [forced.On], new_state, new_state, change.id)
    >>> change.changes, again.changes, again.caused_by == change.id
    (True, False, True)
    >>> asyncio.run(recorder.keep(change))
    kept Off -> Forced On

    Two records in the same millisecond get increasing ids:

    >>> [int(part) for part in again.id.split("-")] > [int(part) for part in change.id.split("-")]
    True

    Redis being away is logged:

    >>> class Away:
    ...     async def write(self, record):
    ...         raise ConnectionError("Redis is away")
    >>> asyncio.run(Recorder(Away()).keep(change))
    """

    def __init__(self, kept: Any):
        """
        :param kept: where the records go: anything that writes them
        """
        self._kept = kept
        self._ids = records.Ids()
        self._logger = logging.getLogger(__name__)

    def new(
        self,
        appliance: Any,
        source: records.Source,
        events: Iterable[Any],
        old_state: Any,
        new_state: Any,
        caused_by: Optional[str],
    ) -> records.Record:
        """A new record of events delivered to appliance, with the next
        id, made now."""
        now = time.time()
        return records.Record.of(
            self._ids.next(now),
            now,
            appliance,
            source,
            events,
            old_state,
            new_state,
            caused_by,
        )

    async def keep(self, record: records.Record) -> None:
        """Keep the record: a failure is logged, never raised."""
        try:
            await self._kept.write(record)
        except Exception as error:
            self._logger.warning("record %s not kept: %s", record.id, error)
