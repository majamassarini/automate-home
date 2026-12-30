# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What the brain has pending, read from its APScheduler jobs: the timers
the delayed triggers armed, and the next runs of the time schedules
(cron, sun, interval, circadian rhythm, date), each with what it will
deliver. :mod:`home.redis.pending` publishes it for the web UI.

The jobs of the state and protocol triggers aren't runs: those triggers
deliver when an appliance changes or a message arrives, and only tell
APScheduler a time a year away, so that it keeps them.
"""

import copy
import dataclasses
import datetime
import functools
from typing import Any, Dict, Iterable, List, Optional

import home
from home import record as records
from home.scheduler.delivery import Delivery as Planned
from home.scheduler.delivery import When


@dataclasses.dataclass(frozen=True)
class Event:
    """
    An event that will be delivered: its name and value as the records
    write them (:func:`home.record.named`).

    >>> import home
    >>> Event.of(home.appliance.sprinkler.event.forced.Event.Not)
    Event(name='home.appliance.sprinkler.event.forced.Event.Not', value=None)
    """

    name: str
    value: Optional[str]

    @classmethod
    def of(cls, event: Any) -> "Event":
        """The event, named."""
        name, value = records.named(event)
        return cls(name, value)


@dataclasses.dataclass(frozen=True)
class Delivery:
    """
    What a timer or a run will deliver: its events, in the order they are
    notified, what the performer does with them ("notify", "disable",
    "enable") and when ("fires", or "in_turn" for one of them each time).

    >>> import home
    >>> forced = home.appliance.sprinkler.event.forced.Event
    >>> Delivery.of(Planned((forced.Not,)))
    Delivery(events=[Event(name='home.appliance.sprinkler.event.forced.Event.Not', value=None)], action='notify', when='fires')
    """

    events: List[Event]
    action: str
    when: str

    @classmethod
    def of(cls, planned: Planned) -> "Delivery":
        """A trigger's delivery (:mod:`home.scheduler.delivery`)."""
        return cls(
            [Event.of(event) for event in planned.events],
            planned.action.name.lower(),
            planned.when.name.lower(),
        )

    @classmethod
    def each(cls, trigger: Any) -> List["Delivery"]:
        """What trigger delivers."""
        return [cls.of(planned) for planned in trigger.deliveries()]

    @classmethod
    def at_a_run(cls, trigger: Any, asked: Any) -> List["Delivery"]:
        """
        What a time schedule delivers at a run. A schedule delivering in
        turn (a circadian rhythm) delivers the one of its deliveries the
        events of asked have: APScheduler asks a trigger for its next run
        before it delivers.

        :param trigger: the time schedule
        :param asked: a copy of it, asked already for the run after this
            one (a copy of an APScheduler cron or interval trigger keeps
            only what times its runs)
        """
        planned = trigger.deliveries()
        if not planned or any(p.when is not When.IN_TURN for p in planned):
            return cls.each(trigger)
        return [
            cls(
                [Event.of(event) for event in asked.events],
                planned[0].action.name.lower(),
                When.IN_TURN.name.lower(),
            )
        ]


@dataclasses.dataclass(frozen=True)
class Timer:
    """A timer armed by a delayed trigger, due to deliver."""

    #: the schedule as the configuration has it, and its type
    schedule: str
    type: str
    performer: str
    appliance: str
    #: when it's due, as a POSIX timestamp
    due: float
    deliveries: List[Delivery]
    #: when it's cancelled before it's due (:func:`home.record.cancelled_when`)
    cancelled_when: Optional[str]
    #: the record of the delivery that armed it
    caused_by: Optional[str]


@dataclasses.dataclass(frozen=True)
class Run:
    """A next run of a time schedule."""

    schedule: str
    type: str
    performer: str
    appliance: str
    #: when it runs, as a POSIX timestamp
    at: float
    deliveries: List[Delivery]


@dataclasses.dataclass(frozen=True)
class Pending:
    """
    What a brain node has pending, at a time: the timers by when they're
    due, the runs by when they run.

    A sprinkler forced on every evening and stopped a minute after:

    >>> import asyncio
    >>> from pathlib import Path
    >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
    >>> from home.configuration import Configuration
    >>> from home.configuration.build import HomeWithoutSecrets
    >>> from home.configuration.resource import (
    ...     Appliance, Performer, Role, Schedule, Source, Tagged)
    >>> from home.process.changes import Changes
    >>> from home.process.deliveries import Deliveries, Origin
    >>> from home.process.state import StateReactions
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(Appliance(
    ...     "sprinkler", "sprinkler", "Garden", [], [], Source("garden.yaml", 1)))
    >>> configuration.add(Performer(
    ...     "sprinkler commands", "sprinkler", [], [], [], Source("garden.yaml", 5), Role.MAIN))
    >>> configuration.add(Schedule(
    ...     "in the evening", "cron", [], ["sprinkler commands"],
    ...     {"notify events": [Tagged("home.appliance.sprinkler.event.forced.Event.On", "")],
    ...      "hour": 21, "minute": 0},
    ...     Source("garden.yaml", 9)))
    >>> configuration.add(Schedule(
    ...     "stop after a minute", "state.entering.delay", [], ["sprinkler commands"],
    ...     {"notify events": [Tagged("home.appliance.sprinkler.event.forced.Event.Not", "")],
    ...      "when appliance state became": "Forced On", "and timeout expires": 60},
    ...     Source("garden.yaml", 16)))
    >>> my_home = HomeWithoutSecrets(configuration, Path("."))
    >>> deliveries, scheduler = Deliveries(), AsyncIOScheduler()
    >>> my_home.schedule(scheduler, deliveries.schedule)

    The cron runs at 21:00 each day, in its time zone; the state trigger
    has no runs:

    >>> (in_the_evening,) = my_home.find_scheduler_triggers("in the evening")
    >>> noon = datetime.datetime(2026, 12, 24, 12, 0, tzinfo=datetime.timezone.utc)
    >>> runs = Pending.runs_of(scheduler.get_jobs(), deliveries, noon,
    ...                        noon + datetime.timedelta(days=2), 10)
    >>> [(run.schedule, datetime.datetime.fromtimestamp(run.at, in_the_evening.timezone)
    ...   .strftime("%d %H:%M")) for run in runs]
    [('in the evening', '24 21:00'), ('in the evening', '25 21:00')]
    >>> [event.name for event in runs[0].deliveries[0].events]
    ['home.appliance.sprinkler.event.forced.Event.On']

    Forced on, the sprinkler arms the timer stopping it: it's pending,
    with the record that armed it, until it's cancelled:

    >>> (stop,) = my_home.find_scheduler_triggers("stop after a minute")
    >>> (performer,) = my_home.performers
    >>> _ = my_home.appliances.find("sprinkler").notify(
    ...     home.appliance.sprinkler.event.forced.Event.On)
    >>> _ = StateReactions(my_home, deliveries, Changes()).fork(
    ...     scheduler, stop, performer, Origin(stop, "1798000000000-0"))
    >>> (timer,) = Pending.timers_of(scheduler.get_jobs(), deliveries)
    >>> timer.schedule, timer.type, timer.appliance, timer.cancelled_when, timer.caused_by
    ('stop after a minute', 'state.entering.delay', 'sprinkler', 'exiting', '1798000000000-0')
    >>> stop.cancel(performer)
    True
    >>> Pending.timers_of(scheduler.get_jobs(), deliveries)
    []
    """

    node: str
    #: when it was read, as a POSIX timestamp
    at: float
    timers: List[Timer]
    runs: List[Run]

    @staticmethod
    def timers_of(jobs: Iterable[Any], deliveries: Any) -> List[Timer]:
        """
        The timers still pending among the jobs, by when they're due: the
        jobs queueing their delivery with an origin bound
        (:py:meth:`home.process.deliveries.Deliveries.schedule_from`), whose
        trigger isn't disabled (cancelled, or superseded by a newer timer).

        :param jobs: APScheduler's jobs
        :param deliveries: the queue the jobs deliver to
        """
        timers = []
        for job in jobs:
            if not (
                isinstance(job.func, functools.partial)
                and job.func.func == deliveries.schedule_from
            ):
                continue
            (origin,) = job.func.args
            performer, trigger = job.args
            if not trigger.is_enabled:
                continue
            timers.append(
                Timer(
                    origin.schedule.name,
                    records.schedule_type(origin.schedule),
                    performer.name,
                    performer.appliance.name,
                    trigger.run_date.timestamp(),
                    Delivery.each(trigger),
                    records.cancelled_when(origin.schedule),
                    origin.caused_by,
                )
            )
        return sorted(timers, key=lambda timer: timer.due)

    @staticmethod
    def runs_of(
        jobs: Iterable[Any],
        deliveries: Any,
        now: datetime.datetime,
        until: datetime.datetime,
        most: int,
    ) -> List[Run]:
        """
        The runs of the time schedules among the jobs from now to until,
        at most most for each, by when they run. They are asked to a copy
        of each trigger: a circadian rhythm picks the event of its next
        run when asked for it.

        :param jobs: APScheduler's jobs
        :param deliveries: the queue the jobs deliver to
        :param now: the time, with its time zone
        :param until: the last time to list a run at
        :param most: the most runs of one schedule listed
        """
        runs = []
        for job in jobs:
            if job.func != deliveries.schedule:
                continue
            performer, trigger = job.args
            if isinstance(
                trigger,
                (
                    home.scheduler.trigger.state.Trigger,
                    home.scheduler.trigger.protocol.Trigger,
                ),
            ):
                continue
            asked = copy.copy(trigger)
            at = asked.get_next_fire_time(None, now)
            listed = 0
            while at is not None and at <= until and listed < most:
                following = asked.get_next_fire_time(
                    at, at + datetime.timedelta(microseconds=1)
                )
                runs.append(
                    Run(
                        trigger.name,
                        records.schedule_type(trigger),
                        performer.name,
                        performer.appliance.name,
                        at.timestamp(),
                        Delivery.at_a_run(trigger, asked),
                    )
                )
                listed += 1
                at = following
        return sorted(runs, key=lambda run: run.at)

    def to_dict(self) -> Dict[str, Any]:
        """
        It as plain data, for JSON.

        >>> Pending("brain", 1.0, [], [Run("in the evening", "cron", "sprinkler commands",
        ...         "sprinkler", 2.0, [])]).to_dict()["runs"]
        [{'schedule': 'in the evening', 'type': 'cron', 'performer': 'sprinkler commands', 'appliance': 'sprinkler', 'at': 2.0, 'deliveries': []}]
        """
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Pending":
        """
        It from what :meth:`to_dict` gave.

        >>> timer = Timer("stop after a minute", "state.entering.delay", "sprinkler commands",
        ...               "sprinkler", 60.0, [Delivery([Event("forced.Event.Not", None)],
        ...               "notify", "fires")], "exiting", "1-0")
        >>> pending = Pending("brain", 1.0, [timer], [])
        >>> Pending.from_dict(pending.to_dict()) == pending
        True
        """

        def delivery(data: Dict[str, Any]) -> Delivery:
            return Delivery(
                [Event(**event) for event in data["events"]],
                data["action"],
                data["when"],
            )

        return cls(
            data["node"],
            data["at"],
            [
                Timer(
                    **dict(
                        timer,
                        deliveries=[delivery(d) for d in timer["deliveries"]],
                    )
                )
                for timer in data["timers"]
            ],
            [
                Run(
                    **dict(
                        run,
                        deliveries=[delivery(d) for d in run["deliveries"]],
                    )
                )
                for run in data["runs"]
            ],
        )
