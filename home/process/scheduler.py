# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What the scheduler triggers deliver: the queued deliveries, one at a
time."""

import logging
from typing import Any

import home
from home import record as records
from home.process.changes import Changes
from home.process.deliveries import Deliveries, Origin
from home.process.recorder import Recorder
from home.process.steps import Steps
from home.process.state import StateReactions
from home.process.writers import Writers


class SchedulerTriggers(object):
    """
    The deliveries of the scheduler triggers: of APScheduler's jobs, and of
    the state reactions.

    A sprinkler forced on in the evening, and stopped a minute after:

    >>> import asyncio
    >>> from unittest import mock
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
    >>> class Kept:
    ...     records = []
    ...     async def write(self, record):
    ...         self.records.append(record)
    >>> kept = Kept()
    >>> scheduler_triggers = SchedulerTriggers(
    ...     deliveries, StateReactions(my_home, deliveries, Changes()), Recorder(kept),
    ...     mock.AsyncMock(), Writers(), Changes(), Steps(my_home))

    At 21:00 the cron delivers: the record says so, and the timer it arms
    is led to by that record:

    >>> (in_the_evening,) = my_home.find_scheduler_triggers("in the evening")
    >>> (performer,) = my_home.performers
    >>> asyncio.run(scheduler_triggers.deliver(
    ...     scheduler, performer, in_the_evening, in_the_evening.events,
    ...     Origin(in_the_evening, None)))
    >>> (record,) = kept.records
    >>> record.source
    Schedule(name='in the evening', type='cron', performer='sprinkler commands')
    >>> record.new_state, [armed.schedule for armed in record.armed]
    ('Forced On', ['stop after a minute'])
    >>> scheduler.get_jobs()[-1].func.args[0].caused_by == record.id
    True
    """

    def __init__(
        self,
        deliveries: Deliveries,
        reactions: StateReactions,
        recorder: Recorder,
        redis_gateway: Any,
        writers: Writers,
        changes: Changes,
        steps: Steps,
    ):
        """
        :param deliveries: the queued deliveries
        :param reactions: what a state change starts
        :param recorder: makes and keeps the records
        :param redis_gateway: saves and publishes the changed appliances
        :param writers: send the commands' messages
        :param changes: raised after each delivery: a job fired
        :param steps: what a delivery does to an appliance whose performers
            have roles
        """
        self._deliveries = deliveries
        self._reactions = reactions
        self._recorder = recorder
        self._redis_gateway = redis_gateway
        self._writers = writers
        self._changes = changes
        self._steps = steps
        self._logger = logging.getLogger(__name__)

    async def run(self, scheduler: Any) -> None:
        """
        Deliver the queued deliveries, one at a time, for ever: the single
        consumer of the queue, so timed events never race.

        :param scheduler: the APScheduler instance forked timers join
        """
        while True:
            performer, trigger, events, origin = await self._deliveries.next()
            await self.deliver(scheduler, performer, trigger, events, origin)

    async def deliver(
        self,
        scheduler: Any,
        performer: Any,
        trigger: Any,
        events: Any,
        origin: Origin,
    ) -> None:
        """
        Deliver the events of trigger to performer:

        * :py:class:`state.entering.disable_events.Trigger` →
          disable each event in the appliance state machine;
        * :py:class:`date.enable_events.Trigger` and
          :py:class:`state.entering.enable_events.Trigger` → re-enable each
          event;
        * any other trigger → notify the performer, record it, run the
          state reactions, save and publish the appliance, send the
          commands' messages.

        A disabled trigger, or one without events, delivers nothing: all
        the ``state.delay`` family (entering.delay, exiting.delay, …) has
        none, its forked timers deliver. Then the trigger is forked, so
        recurring triggers re-arm themselves; the forked timers are led to
        by the record of this delivery, or by what led to it.

        :param scheduler: the APScheduler instance forked timers join
        :param performer: the performer to notify
        :param trigger: the trigger that fired
        :param events: its events
        :param origin: where the delivery comes from

        An echo filter: forced on, the sprinkler ignores a forced off (the
        device's echo) until the timer listening again fires:

        >>> import asyncio
        >>> from unittest import mock
        >>> from pathlib import Path
        >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
        >>> from home.configuration import Configuration
        >>> from home.configuration.build import HomeWithoutSecrets
        >>> from home.configuration.resource import (
        ...     Appliance, Performer, Role, Schedule, Source, Tagged)
        >>> from home.redis.records import Nowhere
        >>> off = Tagged("home.appliance.sprinkler.event.forced.Event.Off", "")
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
        ...     "ignore the echo", "state.entering.disable_events", [], ["sprinkler commands"],
        ...     {"disable events": [off], "when appliance state became": "Forced On"},
        ...     Source("garden.yaml", 16)))
        >>> configuration.add(Schedule(
        ...     "listen again", "state.entering.delay.enable_events", [], ["sprinkler commands"],
        ...     {"enable events": [off], "when appliance state became": "Forced On",
        ...      "and timeout expires": 8},
        ...     Source("garden.yaml", 22)))
        >>> my_home = HomeWithoutSecrets(configuration, Path("."))
        >>> deliveries, scheduler = Deliveries(), AsyncIOScheduler()
        >>> my_home.schedule(scheduler, deliveries.schedule)
        >>> scheduler_triggers = SchedulerTriggers(
        ...     deliveries, StateReactions(my_home, deliveries, Changes()), Recorder(Nowhere()),
        ...     mock.AsyncMock(), Writers(), Changes(), Steps(my_home))
        >>> (in_the_evening,) = my_home.find_scheduler_triggers("in the evening")
        >>> (performer,) = my_home.performers
        >>> sprinkler = my_home.appliances.find("sprinkler")
        >>> forced = home.appliance.sprinkler.event.forced.Event
        >>> asyncio.run(scheduler_triggers.deliver(
        ...     scheduler, performer, in_the_evening, in_the_evening.events,
        ...     Origin(in_the_evening, None)))
        >>> sprinkler.state.VALUE, sprinkler.is_enabled(forced.Off)
        ('Forced On', False)
        >>> timer = scheduler.get_jobs()[-1]
        >>> asyncio.run(scheduler_triggers.deliver(
        ...     scheduler, performer, timer.trigger, timer.trigger.events,
        ...     timer.func.args[0]))
        >>> sprinkler.is_enabled(forced.Off)
        True

        A ``disable_events`` trigger delivered from the queue disables its
        events too:

        >>> (ignore,) = my_home.find_scheduler_triggers("ignore the echo")
        >>> asyncio.run(scheduler_triggers.deliver(
        ...     scheduler, performer, ignore, ignore.events, Origin(ignore, None)))
        >>> sprinkler.is_enabled(forced.Off)
        False
        """
        caused_by = origin.caused_by
        if trigger.is_enabled and events:
            try:
                caused_by = await self._apply(
                    scheduler, performer, trigger, events, origin
                )
            except Exception as e:
                self._logger.error(e)
        if trigger.is_enabled:
            try:
                self._reactions.fork(
                    scheduler,
                    trigger,
                    performer,
                    Origin(origin.schedule, caused_by),
                )
            except Exception as e:
                self._logger.error(e)
        self._changes.changed()

    async def _apply(
        self,
        scheduler: Any,
        performer: Any,
        trigger: Any,
        events: Any,
        origin: Origin,
    ) -> Any:
        """Apply the events; the id of the record made, or what led to the
        delivery when none is."""
        if isinstance(
            trigger,
            home.scheduler.trigger.state.entering.disable_events.Trigger,
        ):
            for event in events:
                performer.appliance.disable(event)
            self._logger.debug(
                "Performer {} disabled events {} by Trigger {}".format(
                    performer.name, events, trigger.name
                )
            )
            return origin.caused_by
        if isinstance(
            trigger,
            (
                home.scheduler.trigger.date.enable_events.Trigger,
                home.scheduler.trigger.state.entering.enable_events.Trigger,
            ),
        ):
            for event in events:
                performer.appliance.enable(event)
            self._logger.debug(
                "Performer {} enabled events {} by Trigger {}".format(
                    performer.name, events, trigger.name
                )
            )
            return origin.caused_by
        if self._steps.is_for(performer.appliance):
            return await self._apply_by_role(
                scheduler, performer, trigger, events, origin
            )
        msgs, old_state, new_state = performer.notify(events)
        self._logger.debug(
            "Performer {} notified by Scheduler Trigger {}".format(
                performer.name, trigger.name
            )
        )
        record = self._recorder.new(
            performer.appliance,
            records.Schedule(
                origin.schedule.name,
                records.schedule_type(origin.schedule),
                performer.name,
            ),
            events,
            old_state,
            new_state,
            origin.caused_by,
        )
        await self._reactions.react(
            scheduler, performer.appliance, old_state, new_state, record
        )
        record.commands.extend(str(msg) for msg in msgs)
        await self._recorder.keep(record)
        await self._redis_gateway.on_performer_updated_by_process(
            performer, old_state, new_state
        )
        if msgs:
            self._logger.info(
                "Performer {} called by Protocol Trigger {} will send {}".format(
                    performer.name, trigger.name, msgs
                )
            )
        await self._writers.send(msgs, performer)
        return record.id

    async def _apply_by_role(
        self,
        scheduler: Any,
        performer: Any,
        trigger: Any,
        events: Any,
        origin: Origin,
    ) -> Any:
        """
        Apply the events to an appliance whose performers have roles, one
        at a time: each change starts the state reactions, the action
        performer delivered to sends its commands, and the main performer
        sends the change. One record for the delivery; the id of the
        record, or what led to the delivery when there are no events.

        ``Wired(ROLES)``, in ``home.tests.test_process_by_role``, is a hall
        light whose main performer drives two relays, at 1/1/1 and 1/1/2; a wall
        switch, an input at 1/1/1, the first relay's address (on forces the light
        on, off forces it off); and a bell, an action whose button at 1/1/9
        changes nothing in the light, and which chimes at 9/9/9 whenever it runs.
        It runs them through the brain's schedules, bus messages and web UI, and
        ``wired.bus.sent`` keeps what each performer sends.

        >>> import asyncio
        >>> from home.tests.test_process_by_role import ROLES, Wired, cron
        >>> forced = home.appliance.light.event.forced.Event
        >>> wired = Wired(ROLES)
        >>> light, switch, bell = wired.hall.performers
        >>> record_id = asyncio.run(wired.deliver(light, cron("on", [forced.On])))
        >>> (wired.hall.light.state.VALUE, wired.bus.sent)
        ('Forced On', [('hall light', ['1/1/1 on', '1/1/2 on'])])

        The messages are sent after the whole delivery: the bell chimes
        for both events, and the main performer sends the one change:

        >>> wired.bus.sent.clear()
        >>> _ = asyncio.run(wired.deliver(bell, cron("twice", [forced.On, forced.Off])))
        >>> wired.bus.sent
        [('hall bell', ['9/9/9 chime']), ('hall bell', ['9/9/9 chime']), ('hall light', ['1/1/1 off', '1/1/2 off'])]

        Without events there is no record: the delivery returns what led
        to it:

        >>> print(asyncio.run(wired.deliver(light, cron("nothing", []))))
        None
        """
        steps = self._steps.of_events(performer, events)
        if not steps:
            return origin.caused_by
        appliance = performer.appliance
        old_state, new_state = steps[0].old_state, steps[-1].new_state
        record = self._recorder.new(
            appliance,
            records.Schedule(
                origin.schedule.name,
                records.schedule_type(origin.schedule),
                performer.name,
            ),
            events,
            old_state,
            new_state,
            origin.caused_by,
        )
        for step in steps:
            if step.changed:
                await self._reactions.react(
                    scheduler,
                    appliance,
                    step.old_state,
                    step.new_state,
                    record,
                )
            record.commands.extend(str(msg) for msg in step.msgs)
        await self._recorder.keep(record)
        await self._redis_gateway.on_appliance_updated_by_process(
            appliance, old_state, new_state
        )
        for step in steps:
            for sender, msgs in step.sent:
                if msgs:
                    self._logger.info(
                        "Performer {} called by Scheduler Trigger {} will"
                        " send {}".format(sender.name, trigger.name, msgs)
                    )
                    await self._writers.send(msgs, sender)
        return record.id
