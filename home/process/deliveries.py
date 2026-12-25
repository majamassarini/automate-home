# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The queue of the deliveries the scheduler triggers make: APScheduler's
jobs and the state reactions put them, :class:`~home.process.scheduler.SchedulerTriggers`
delivers them one at a time.
"""

import asyncio
import dataclasses
from typing import Any, Optional, Tuple


@dataclasses.dataclass(frozen=True)
class Origin:
    """
    Where a queued delivery comes from: the schedule as the configuration
    has it (not the timer forked from it), and the id of the record that
    led to it, None when it starts a chain (a cron, a button).

    >>> import home
    >>> watering = home.scheduler.trigger.cron.Trigger("watering time", [], hour=21)
    >>> Origin(watering, None).schedule.name
    'watering time'
    """

    schedule: Any
    caused_by: Optional[str]


class Deliveries(object):
    """
    The deliveries waiting, oldest first: each is a performer, the trigger
    that fired, its events, and its :class:`Origin`.

    >>> import asyncio
    >>> import home
    >>> deliveries = Deliveries()
    >>> watering = home.scheduler.trigger.cron.Trigger(
    ...     "watering time", [home.event.enable.Event.On], hour=21)
    >>> later = home.scheduler.trigger.state.entering.Trigger(
    ...     "when forced on", [home.event.enable.Event.Off], "Forced On")
    >>> async def example():
    ...     await deliveries.schedule("sprinkler commands", watering)
    ...     await deliveries.schedule_from(
    ...         Origin(later, "1798000000000-0"), "sprinkler commands", later)
    ...     for _ in range(2):
    ...         performer, trigger, events, origin = await deliveries.next()
    ...         print(trigger.name, events, origin.caused_by)
    >>> asyncio.run(example())
    watering time [<Event.On: 'On'>] None
    when forced on [<Event.Off: 'Off'>] 1798000000000-0
    """

    def __init__(self) -> None:
        self._queue: "asyncio.Queue[Tuple[Any, Any, Any, Origin]]" = (
            asyncio.Queue()
        )

    async def schedule(self, performer: Any, trigger: Any) -> None:
        """
        Queue a delivery of the trigger as the configuration has it, led
        to by no record: APScheduler calls it for the configuration's own
        jobs.

        :param performer: the performer to notify
        :param trigger: the trigger that fired
        """
        await self.schedule_from(Origin(trigger, None), performer, trigger)

    async def schedule_from(
        self, origin: Origin, performer: Any, trigger: Any
    ) -> None:
        """
        Queue a delivery coming from origin: a state trigger started by a
        change, or the timer forked from a delayed one (APScheduler calls it
        with origin bound).

        :param origin: where the delivery comes from
        :param performer: the performer to notify
        :param trigger: the trigger that fired
        """
        await self._queue.put((performer, trigger, trigger.events, origin))

    async def next(self) -> Tuple[Any, Any, Any, Origin]:
        """The oldest delivery waiting, waiting for one when none is."""
        return await self._queue.get()
