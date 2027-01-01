# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What the state scheduler triggers do when an appliance changes state,
whatever changed it: a protocol trigger, a scheduler trigger, or another
node.
"""

import functools
import logging
from typing import Any, List

from apscheduler.triggers.date import DateTrigger

import home
from home import record as records
from home.process.changes import Changes
from home.process.deliveries import Deliveries, Origin


class StateReactions(object):
    """
    The state scheduler triggers of the performers of a changed appliance.

    A sprinkler whose schedules stop it a minute after it's forced on, and
    close its watering window as soon as it's forced on:

    >>> import asyncio
    >>> from pathlib import Path
    >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
    >>> from home.configuration import Configuration
    >>> from home.configuration.build import HomeWithoutSecrets
    >>> from home.configuration.resource import (
    ...     Appliance, Performer, Role, Schedule, Source, Tagged)
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(Appliance(
    ...     "sprinkler", "sprinkler", "Garden", [], [], Source("garden.yaml", 1)))
    >>> configuration.add(Performer(
    ...     "sprinkler commands", "sprinkler", [], [], [], Source("garden.yaml", 5), Role.MAIN))
    >>> configuration.add(Schedule(
    ...     "stop after a minute", "state.entering.delay", [], ["sprinkler commands"],
    ...     {"notify events": [Tagged("home.appliance.sprinkler.event.forced.Event.Not", "")],
    ...      "when appliance state became": "Forced On", "and timeout expires": 60},
    ...     Source("garden.yaml", 9)))
    >>> configuration.add(Schedule(
    ...     "close the window", "state.entering", [], ["sprinkler commands"],
    ...     {"notify events": [Tagged("home.event.enable.Event.Off", "")],
    ...      "when appliance state became": "Forced On"},
    ...     Source("garden.yaml", 16)))
    >>> my_home = HomeWithoutSecrets(configuration, Path("."))
    >>> deliveries, scheduler = Deliveries(), AsyncIOScheduler()
    >>> my_home.schedule(scheduler, deliveries.schedule)
    >>> reactions = StateReactions(my_home, deliveries, Changes())

    Forced on, the sprinkler arms the timer stopping it, and queues the
    delivery closing the window, both led to by the record of the change:

    >>> from home.record import WebUI
    >>> sprinkler = my_home.appliances.find("sprinkler")
    >>> forced = home.appliance.sprinkler.event.forced.Event
    >>> def change(event):
    ...     old_state, new_state = sprinkler.notify(event)
    ...     record = records.Record.of("1798000000000-0", 0.0, sprinkler, WebUI(),
    ...                                [event], old_state, new_state, None)
    ...     asyncio.run(reactions.react(scheduler, sprinkler, old_state, new_state, record))
    ...     return record
    >>> forced_on = change(forced.On)
    >>> [(armed.schedule, armed.cancelled_when) for armed in forced_on.armed]
    [('stop after a minute', 'exiting')]
    >>> async def queued():
    ...     return [await deliveries.next() for _ in range(2)]
    >>> [(t.name, origin.caused_by) for _, t, _, origin in asyncio.run(queued())]
    [('stop after a minute', '1798000000000-0'), ('close the window', '1798000000000-0')]

    The timer is an APScheduler job queueing its delivery with that origin
    when it fires:

    >>> timer = scheduler.get_jobs()[-1]
    >>> timer.func.args[0] == Origin(my_home.find_scheduler_triggers("stop after a minute")[0],
    ...                              "1798000000000-0")
    True

    Forced off before the minute, the sprinkler cancels the timer:

    >>> change(forced.Off).cancelled
    [Cancelled(schedule='stop after a minute', performer='sprinkler commands')]
    """

    def __init__(self, my_home: Any, deliveries: Deliveries, changes: Changes):
        """
        :param my_home: the home: its performers and their scheduler
            triggers
        :param deliveries: where the deliveries of the state triggers go
        :param changes: raised when a timer is armed or cancelled
        """
        self._my_home = my_home
        self._deliveries = deliveries
        self._changes = changes
        self._logger = logging.getLogger(__name__)

    async def react(
        self,
        scheduler: Any,
        appliance: Any,
        old_state: Any,
        new_state: Any,
        record: records.Record,
    ) -> None:
        """
        Examine every state scheduler trigger of the performers of
        appliance and, for each one that matches the state change, apply
        or queue its events and fork any delayed trigger. The events go to
        the trigger's recipients: the performer, or the ``to performers``
        of a ``state.entering.to``.

        ``disable_events`` and ``enable_events`` triggers are applied
        **synchronously**, to the appliance itself (without
        going through the queue) so they take effect before the first
        ``await`` yields control to the event loop. This prevents protocol
        echoes (e.g. a Sonos stop-echo arriving 55 ms after a play command)
        from sneaking past the disable during the writer timeout window.

        A delayed state trigger whose timer is pending for a performer of
        appliance has that timer cancelled when the change ends the visit
        of its state (the appliance left the state an entering delay was
        started for, or entered again the one an exiting delay was started
        for): its events are never delivered.

        :param scheduler: the APScheduler instance forked timers join
        :param appliance: the appliance whose state just changed
        :param old_state: the appliance state before the change
        :param new_state: the appliance state after the change
        :param record: the record of the change: it gets the timers armed
            and cancelled, and what it starts is led to by it
        """
        for performer in self._my_home.find_performers_by_appliance(appliance):
            for trigger in self._my_home.find_scheduler_trigger_by_performer(
                performer
            ):
                if trigger.type != home.scheduler.trigger.state.Trigger.type:
                    continue
                if self._cancel_if_its_state_ended(
                    trigger, performer, old_state, new_state
                ):
                    record.cancelled.append(
                        records.Cancelled(trigger.name, performer.name)
                    )
                    self._changes.changed()
                if not trigger.is_triggered(old_state, new_state):
                    continue
                if isinstance(
                    trigger,
                    home.scheduler.trigger.state.entering.disable_events.Trigger,
                ):
                    for event in trigger.events:
                        performer.appliance.disable(event)
                    self._logger.debug(
                        "Performer {} disabled events {} by Trigger {}".format(
                            performer.name, trigger.events, trigger.name
                        )
                    )
                elif isinstance(
                    trigger,
                    home.scheduler.trigger.state.entering.enable_events.Trigger,
                ):
                    for event in trigger.events:
                        performer.appliance.enable(event)
                    self._logger.debug(
                        "Performer {} enabled events {} by Trigger {}".format(
                            performer.name, trigger.events, trigger.name
                        )
                    )
                else:
                    origin = Origin(trigger, record.id)
                    for recipient in trigger.recipients(performer):
                        await self._deliveries.schedule_from(
                            origin, recipient, trigger
                        )
                    record.armed.extend(
                        self.fork(scheduler, trigger, performer, origin)
                    )

    def _cancel_if_its_state_ended(
        self, trigger: Any, performer: Any, old_state: Any, new_state: Any
    ) -> bool:
        """
        Cancel the timer trigger has pending for performer when the state
        change ends the visit of its state; whether one was.

        :param trigger: a state scheduler trigger of performer
        :param performer: the performer the timer would deliver to
        :param old_state: the appliance state before the change
        :param new_state: the appliance state after the change
        """
        if not isinstance(trigger, home.scheduler.trigger.state.delay.Trigger):
            return False
        if trigger.ends(old_state, new_state) and trigger.cancel(performer):
            self._logger.info(
                'cancelled "{}" for {}: {} went from {} to {}'.format(
                    trigger.name,
                    performer.name,
                    performer.appliance.name,
                    old_state.VALUE,
                    new_state.VALUE,
                )
            )
            return True
        return False

    def fork(
        self, scheduler: Any, trigger: Any, performer: Any, origin: Origin
    ) -> List[records.Armed]:
        """
        Ask trigger for its forked date triggers for performer, and add each
        to APScheduler as a job queueing its delivery with origin; the
        timers armed.

        :param scheduler: the APScheduler instance
        :param trigger: the trigger whose :py:meth:`fork` method is called
        :param performer: the performer the forked triggers deliver to
        :param origin: where their deliveries come from
        """
        armed: List[records.Armed] = []
        cancelled_when = records.cancelled_when(trigger)
        for another_performer, another_trigger in trigger.fork(performer):
            self._my_home.schedule_performer(
                scheduler,
                functools.partial(self._deliveries.schedule_from, origin),
                another_performer,
                another_trigger,
            )
            if isinstance(another_trigger, DateTrigger):
                armed.append(
                    records.Armed(
                        origin.schedule.name,
                        another_performer.name,
                        another_trigger.run_date.timestamp(),
                        cancelled_when,
                    )
                )
        if armed:
            self._changes.changed()
        return armed
