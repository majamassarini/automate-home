# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Publishing what a brain node has pending (:class:`home.pending.Pending`)
in Redis: the JSON under ``pending:<node>``, replaced as a whole each
time it changes, and its time on the channel of the same name, as
:mod:`home.redis.configuration` publishes the configuration.
"""

import asyncio
import dataclasses
import datetime
import json
import logging
from typing import Any, List, Optional

from home.pending import Pending, Run
from home.process.changes import Changes


def key_of(node: str) -> str:
    """
    The key, and channel, of what node has pending.

    >>> key_of("brain")
    'pending:brain'
    """
    return "pending:{}".format(node)


@dataclasses.dataclass(frozen=True)
class Horizon:
    """
    How far the runs of the time schedules are listed: the next hours,
    at most most runs of one schedule, read again every refresh seconds.
    """

    hours: float
    most: int
    refresh: float


class Publisher(object):
    """
    Publishes what the brain has pending each time it changes: the timers
    then, the runs every :attr:`Horizon.refresh` seconds (asking a sun
    trigger for its runs logs them), dropping those gone.

    >>> import asyncio
    >>> import home
    >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
    >>> from home.process.deliveries import Deliveries
    >>> from home.redis.memory import Memory
    >>> client = Memory().client()
    >>> deliveries, scheduler, changes = Deliveries(), AsyncIOScheduler(), Changes()
    >>> watering = home.scheduler.trigger.cron.Trigger("watering time", [], hour=21)
    >>> performer = home.Performer(
    ...     "sprinkler commands", home.appliance.sprinkler.Appliance("sprinkler", []), [], [])
    >>> _ = scheduler.add_job(deliveries.schedule, watering, args=(performer, watering))
    >>> publisher = Publisher(client, "brain", scheduler, deliveries, changes,
    ...                       Horizon(24, 10, 600))
    >>> asyncio.run(publisher.publish())
    >>> published = Pending.from_dict(json.loads(asyncio.run(client.get("pending:brain"))))
    >>> [(run.schedule, run.appliance) for run in published.runs]
    [('watering time', 'sprinkler')]
    """

    def __init__(
        self,
        client: Any,
        node: str,
        scheduler: Any,
        deliveries: Any,
        changes: Changes,
        horizon: Horizon,
    ):
        """
        :param client: a ``redis.asyncio.Redis`` with
            ``decode_responses=True``
        :param node: the brain node's name
        :param scheduler: the brain's APScheduler
        :param deliveries: the queue its jobs deliver to
            (:class:`home.process.deliveries.Deliveries`)
        :param changes: raised by the process when what is pending changes
        :param horizon: how far the runs are listed
        """
        self._client = client
        self._node = node
        self._scheduler = scheduler
        self._deliveries = deliveries
        self._changes = changes
        self._horizon = horizon
        self._runs: List[Run] = []
        self._runs_read: Optional[datetime.datetime] = None
        self._logger = logging.getLogger(__name__)

    async def publish(self) -> None:
        """Read what is pending now, and replace what was published."""
        now = datetime.datetime.now(datetime.timezone.utc)
        jobs = self._scheduler.get_jobs()
        if self._runs_read is None or (
            (now - self._runs_read).total_seconds() >= self._horizon.refresh
        ):
            self._runs = await self._runs_of(jobs, now)
            self._runs_read = now
        pending = Pending(
            self._node,
            now.timestamp(),
            Pending.timers_of(jobs, self._deliveries),
            [run for run in self._runs if run.at >= now.timestamp()],
        )
        key = key_of(self._node)
        await self._client.set(key, json.dumps(pending.to_dict()))
        await self._client.publish(key, str(pending.at))

    async def _runs_of(
        self, jobs: List[Any], now: datetime.datetime
    ) -> List[Run]:
        """The runs of the jobs, by when they run, read one job at a time:
        a sun position trigger takes tens of milliseconds to find its
        next runs, and the bus messages don't wait for them all."""
        runs: List[Run] = []
        for job in jobs:
            runs.extend(
                Pending.runs_of(
                    [job],
                    self._deliveries,
                    now,
                    now + datetime.timedelta(hours=self._horizon.hours),
                    self._horizon.most,
                )
            )
            await asyncio.sleep(0)
        return sorted(runs, key=lambda run: run.at)

    async def run(self) -> None:
        """
        Publish now, then at each change, and at least every
        :attr:`Horizon.refresh` seconds, for ever. A failure is logged,
        and tried again the next time.

        >>> import asyncio
        >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
        >>> from home.process.deliveries import Deliveries
        >>> from home.redis.memory import Memory
        >>> client, changes = Memory().client(), Changes()
        >>> publisher = Publisher(client, "brain", AsyncIOScheduler(), Deliveries(),
        ...                       changes, Horizon(24, 10, 600))
        >>> async def example():
        ...     running = asyncio.create_task(publisher.run())
        ...     await asyncio.sleep(0.01)
        ...     first = await client.get("pending:brain")
        ...     changes.changed()
        ...     await asyncio.sleep(0.01)
        ...     running.cancel()
        ...     return first != await client.get("pending:brain")
        >>> asyncio.run(example())
        True
        """
        while True:
            try:
                await self.publish()
            except Exception as error:
                self._logger.error("pending not published: {}".format(error))
            await self._changes.next(self._horizon.refresh)
