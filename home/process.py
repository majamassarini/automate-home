# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import asyncio
import dataclasses
import functools
import logging
import sys
import time
from typing import Any, List, Optional

from apscheduler.triggers.date import DateTrigger

import home
from home import record as records

sys.path.append("..")


@dataclasses.dataclass(frozen=True)
class Origin:
    """Where a queued delivery comes from: the schedule as the
    configuration has it (not the timer forked from it), and the id of the
    record that led to it, if any."""

    schedule: Any
    caused_by: Optional[str]


class Process(object):
    """
    Central orchestrator that routes events between protocol gateways,
    the Redis pub/sub layer, and the home appliance state machines.

    At runtime a single async queue (``_queue``) decouples event producers
    from consumers.  Protocol gateways push incoming bus messages via
    callbacks; APScheduler jobs push timed events via :py:meth:`schedule`.
    The :py:meth:`_run` coroutine drains the queue and dispatches each
    item to the appropriate handler.

    Typical lifecycle::

        process = Process(my_home, redis_gateway)
        process.add(knx_gateway)
        process.run(scheduler)           # blocks until KeyboardInterrupt
    """

    def __init__(self, my_home, redis_gateway, records_kept):
        """
        :param my_home: the :py:class:`MyHome` instance holding all
            appliances, performers, and scheduler triggers
        :param redis_gateway: the Redis gateway used for inter-node
            state synchronisation
        :param records_kept: where the records of the deliveries go:
            :py:class:`home.redis.records.Records`, or
            :py:class:`home.redis.records.Nowhere` to keep none
        """
        self._my_home = my_home
        self._appliances = {
            appliance.name: appliance
            for collection in my_home.appliances.values()
            for appliance in collection
        }
        self._performers = my_home.performers
        self._redis_gateway = redis_gateway
        self._records = records_kept
        self._ids = records.Ids()

        self._protocols = []
        self._protocols_writers = []

        self._queue = None

        self._logger = logging.getLogger(__name__)

    async def disconnect(self):
        """Disconnect the Redis gateway and all registered protocol gateways."""
        await self._redis_gateway.disconnect()
        for gateway in self._protocols:
            await gateway.disconnect()

    def add(self, protocol):
        """
        Register a protocol gateway.

        :param protocol: a protocol gateway with a ``writer`` coroutine
            that sends messages onto the bus, and a ``WRITER_TIMEOUT`` in
            seconds after which a ``writer`` call is cancelled
        """
        self._protocols.append(protocol)
        self._protocols_writers = [
            (protocol.writer, protocol.WRITER_TIMEOUT)
            for protocol in self._protocols
        ]

    async def schedule(self, performer, trigger):
        """
        Enqueue a ``(performer, trigger, events, origin)`` tuple for
        processing by the :py:meth:`_run` loop: a delivery of the trigger
        as the configuration has it, led to by no record.

        Called by APScheduler when a scheduled job fires.

        :param performer: the performer to notify
        :param trigger: the trigger that fired (used for the
            ``is_enabled`` check and event dispatch type)
        """
        await self.schedule_from(Origin(trigger, None), performer, trigger)

    async def schedule_from(self, origin, performer, trigger):
        """
        Enqueue a ``(performer, trigger, events, origin)`` tuple for
        processing by the :py:meth:`_run` loop: a delivery coming from
        origin, as a state trigger started by a change, or the timer
        forked from a delayed one (APScheduler calls it with origin bound).

        :param origin: the :py:class:`Origin` of the delivery
        :param performer: the performer to notify
        :param trigger: the trigger that fired
        """
        await self._queue.put((performer, trigger, trigger.events, origin))

    def _record(
        self, appliance, source, events, old_state, new_state, caused_by
    ):
        """A new record of events delivered to appliance."""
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

    async def _keep(self, record):
        """Keep the record: a failure is logged, never raised."""
        try:
            await self._records.write(record)
        except Exception as error:
            self._logger.warning("record %s not kept: %s", record.id, error)

    async def _schedule_by_appliance_state(
        self, scheduler, appliance, old_state, new_state, record
    ):
        """
        Examine every state-type scheduler trigger registered for the
        performers of *appliance* and, for each one that matches the
        state transition, apply or enqueue its events and fork any delayed
        triggers.

        ``disable_events`` triggers are applied **synchronously** (without
        going through the async queue) so they take effect before the first
        ``await`` yields control to the event loop.  This prevents protocol
        echoes (e.g. a Sonos stop-echo arriving 55 ms after a play command)
        from sneaking past the disable during the writer timeout window.

        All other state triggers are enqueued for ``_run`` to process.

        A delayed state trigger whose timer is pending for a performer of
        *appliance* has that timer cancelled when the change ends the
        visit of its state (the appliance left the state an entering delay
        was started for, or entered again the one an exiting delay was
        started for): its events are never delivered.

        :param scheduler: the APScheduler instance used to register forked jobs
        :param appliance: the appliance whose state just changed
        :param old_state: the appliance state before the change
        :param new_state: the appliance state after the change
        :param record: the record of the change: it gets the timers armed
            and cancelled, and what it starts is led to by it
        """
        for performer in self._my_home.find_performers_by_appliance(appliance):
            for (
                scheduler_trigger
            ) in self._my_home.find_scheduler_trigger_by_performer(performer):
                if (
                    scheduler_trigger.type
                    == home.scheduler.trigger.state.Trigger.type
                ):
                    cancelled = self._cancel_if_its_state_ended(
                        scheduler_trigger, performer, old_state, new_state
                    )
                    if cancelled:
                        record.cancelled.append(
                            records.Cancelled(
                                scheduler_trigger.name, performer.name
                            )
                        )
                    if scheduler_trigger.is_triggered(old_state, new_state):
                        if isinstance(
                            scheduler_trigger,
                            home.scheduler.trigger.state.entering.disable_events.Trigger,
                        ):
                            for event in scheduler_trigger.events:
                                performer.appliance.disable(event)
                            self._logger.debug(
                                "Performer {} disabled events {} by Trigger {}".format(
                                    performer.name,
                                    scheduler_trigger.events,
                                    scheduler_trigger.name,
                                )
                            )
                        else:
                            origin = Origin(scheduler_trigger, record.id)
                            await self.schedule_from(
                                origin, performer, scheduler_trigger
                            )
                            record.armed.extend(
                                self._schedule_by_trigger_fork(
                                    scheduler,
                                    scheduler_trigger,
                                    performer,
                                    origin,
                                )
                            )

    def _cancel_if_its_state_ended(
        self, trigger, performer, old_state, new_state
    ):
        """
        Cancel the timer *trigger* has pending for *performer* when the
        state change ends the visit of its state.

        :param trigger: a state scheduler trigger of *performer*
        :param performer: the performer the timer would deliver to
        :param old_state: the appliance state before the change
        :param new_state: the appliance state after the change
        :return: whether a pending timer was cancelled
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

    def _schedule_by_trigger_fork(
        self, scheduler, trigger, performer, origin
    ) -> List[records.Armed]:
        """
        Ask *trigger* to produce forked date triggers for *performer* and
        register each one with APScheduler.

        :param scheduler: the APScheduler instance
        :param trigger: the trigger whose :py:meth:`fork` method is called
        :param performer: the performer to associate with the forked triggers
        :param origin: the :py:class:`Origin` the forked triggers deliver
            with when they fire
        :return: the timers armed
        """
        armed = []
        cancelled_when = None
        if isinstance(trigger, home.scheduler.trigger.state.delay.Trigger):
            if trigger.CANCELLED_WHEN is not None:
                cancelled_when = trigger.CANCELLED_WHEN.name.lower()
        for another_performer, another_trigger in trigger.fork(performer):
            self._my_home.schedule_performer(
                scheduler,
                functools.partial(self.schedule_from, origin),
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
        return armed

    async def _schedule_by_protocol_trigger(self, trigger):
        """
        Check every protocol-type scheduler trigger and enqueue those
        that match the incoming protocol *trigger*.

        :param trigger: the protocol trigger received from the bus
        """
        for scheduler_trigger in self._my_home.scheduler_triggers:
            if (
                scheduler_trigger.type
                == home.scheduler.trigger.protocol.Trigger.type
            ):
                try:
                    triggered = scheduler_trigger.is_triggered(trigger)
                except Exception as e:
                    triggered = False
                    self._logger.debug(e)
                if triggered:
                    for (
                        performer
                    ) in self._my_home.find_performers_by_scheduler_trigger(
                        scheduler_trigger
                    ):
                        await self.schedule(performer, scheduler_trigger)

    async def _update_performers_by_protocol_trigger(self, scheduler, trigger):
        """
        Apply a protocol trigger to every performer that listens to it.

        For each matching performer the appliance state is updated, any
        state-based scheduler triggers are evaluated, the resulting
        protocol messages are sent, and the Redis gateway is notified.

        :param scheduler: the APScheduler instance (forwarded to
            :py:meth:`_schedule_by_appliance_state`)
        :param trigger: the protocol trigger received from the bus
        """
        for performer in self._my_home.find_performers_by_trigger(trigger):
            try:
                matched = records.matching(performer, trigger)
                old_state, new_state = performer.update_by(trigger)
                if old_state and new_state:
                    record = self._record(
                        performer.appliance,
                        records.ProtocolTrigger.of(performer, matched),
                        [e for t in matched for e in t.events],
                        old_state,
                        new_state,
                        None,
                    )
                    await self._schedule_by_appliance_state(
                        scheduler,
                        performer.appliance,
                        old_state,
                        new_state,
                        record,
                    )
                    msgs = performer.execute(old_state, new_state)
                    record.commands.extend(str(msg) for msg in msgs)
                    await self._keep(record)
                    await self._redis_gateway.on_appliance_updated_by_process(
                        performer.appliance, old_state, new_state
                    )
                    if msgs:
                        for writer, timeout in self._protocols_writers:
                            try:
                                await asyncio.wait_for(
                                    writer(msgs, performer), timeout=timeout
                                )
                            except Exception as e:
                                self._logger.error(
                                    "Writer failed for performer %s: %s",
                                    performer.name,
                                    e,
                                )
            except Exception as e:
                self._logger.error(e)

    async def _on_appliance_updated_by_redis(self, scheduler, new_appliance):
        """
        React to an appliance state update broadcast by another node via Redis.

        The local appliance is updated to match the received state, then
        every trigger-less performer for that appliance is executed and its
        protocol messages are sent.

        :param scheduler: the APScheduler instance
        :param new_appliance: the updated appliance received from Redis
        """
        old_appliance = self._appliances[new_appliance.name]
        events = list(new_appliance.state - old_appliance.state)
        old_state, new_state = old_appliance.update(new_appliance)
        record = self._record(
            old_appliance, records.WebUI(), events, old_state, new_state, None
        )
        self._logger.debug(
            "Appliance {} updated by redis ({} -> {})".format(
                new_appliance.name, old_state.compute(), new_state.compute()
            )
        )
        for performer in [
            performer
            for performer in self._performers
            if performer.is_for(old_appliance)
        ]:
            if (
                not performer.triggers
            ):  # otherwise it must be executed when a trigger is triggered...
                try:
                    await self._schedule_by_appliance_state(
                        scheduler,
                        performer.appliance,
                        old_state,
                        new_state,
                        record,
                    )
                    msgs = performer.execute(old_state, new_state)
                    record.commands.extend(str(msg) for msg in msgs)
                    if msgs:
                        self._logger.debug(
                            "Performer {} sending {} ({} -> {})".format(
                                performer.name,
                                msgs,
                                old_state.compute(),
                                new_state.compute(),
                            )
                        )
                    for writer, timeout in self._protocols_writers:
                        try:
                            await asyncio.wait_for(
                                writer(msgs, performer), timeout=timeout
                            )
                        except Exception as e:
                            self._logger.error(
                                "Writer failed for performer %s: %s",
                                performer.name,
                                e,
                            )
                except Exception as e:
                    self._logger.error(e)
        if old_state != new_state:  # only a change is recorded
            await self._keep(record)

    async def _on_performer_updated_by_redis(
        self, performer, old_state, new_state
    ):
        """
        Execute a performer whose state was updated directly by Redis
        (e.g. because another node sent a command) and send the resulting
        protocol messages.

        :param performer: the performer to execute
        :param old_state: the appliance state before the Redis update
        :param new_state: the appliance state after the Redis update
        """
        try:
            msgs = performer.execute(old_state, new_state)
            self._logger.debug(
                "Performer {} updated by redis".format(performer.name)
            )
            if msgs:
                self._logger.debug(
                    "Performer {} sending {} ({} -> {})".format(
                        performer.name,
                        msgs,
                        old_state.compute(),
                        new_state.compute(),
                    )
                )
            for writer, timeout in self._protocols_writers:
                try:
                    await asyncio.wait_for(
                        writer(msgs, performer), timeout=timeout
                    )
                except Exception as e:
                    self._logger.error(
                        "Writer failed for performer %s: %s",
                        performer.name,
                        e,
                    )
        except Exception as e:
            self._logger.error(e)

    async def _on_protocol_event(self, scheduler, trigger):
        """
        Handle an incoming protocol event end-to-end: first check
        protocol-based scheduler triggers, then update performers.

        :param scheduler: the APScheduler instance
        :param trigger: the protocol trigger received from the bus
        """
        await self._schedule_by_protocol_trigger(trigger)
        await self._update_performers_by_protocol_trigger(scheduler, trigger)

    async def _run(self, scheduler):
        """
        Async queue consumer: continuously drain the event queue and
        dispatch each ``(performer, trigger, events, origin)`` item.

        Dispatch rules:

        * :py:class:`state.entering.disable_events.Trigger` →
          disable each event in the appliance state machine.
        * :py:class:`date.enable_events.Trigger` →
          re-enable each event in the appliance state machine.
        * Any other trigger → notify the performer, publish the state
          change to Redis, send protocol messages, and evaluate
          state-based scheduler triggers.

        Items with a disabled trigger or an empty event list are silently
        skipped.  Note: all ``state.delay``-family triggers (entering.delay,
        exiting.delay, entering.delay.enable_events, …) return an empty
        event list by design, so they are always skipped here and handled
        only through :py:meth:`_schedule_by_trigger_fork`.  After
        processing, :py:meth:`_schedule_by_trigger_fork` is called so that
        recurring triggers can re-arm themselves.

        :param scheduler: the APScheduler instance (forwarded to
            :py:meth:`_schedule_by_appliance_state`)
        """
        while True:
            performer, trigger, events, origin = await self._queue.get()
            # what the timers forked at the end are led to by
            caused_by = origin.caused_by
            if trigger.is_enabled and events:
                try:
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
                    elif isinstance(
                        trigger,
                        home.scheduler.trigger.date.enable_events.Trigger,
                    ):
                        for event in events:
                            performer.appliance.enable(event)
                        self._logger.debug(
                            "Performer {} enabled events {} by Trigger {}".format(
                                performer.name, events, trigger.name
                            )
                        )
                    else:
                        msgs, old_state, new_state = performer.notify(events)
                        self._logger.debug(
                            "Performer {} notified by Scheduler Trigger {}".format(
                                performer.name, trigger.name
                            )
                        )
                        record = self._record(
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
                        await self._schedule_by_appliance_state(
                            scheduler,
                            performer.appliance,
                            old_state,
                            new_state,
                            record,
                        )
                        record.commands.extend(str(msg) for msg in msgs)
                        await self._keep(record)
                        caused_by = record.id
                        await self._redis_gateway.on_performer_updated_by_process(
                            performer, old_state, new_state
                        )
                        if msgs:
                            self._logger.info(
                                "Performer {} called by Protocol Trigger {}"
                                " will send {}".format(
                                    performer.name, trigger.name, msgs
                                )
                            )
                        for writer, timeout in self._protocols_writers:
                            try:
                                await asyncio.wait_for(
                                    writer(msgs, performer), timeout=timeout
                                )
                            except Exception as e:
                                self._logger.error(
                                    "Writer failed for performer %s: %s",
                                    performer.name,
                                    e,
                                )
                except Exception as e:
                    self._logger.error(e)
            if trigger.is_enabled:
                try:
                    self._schedule_by_trigger_fork(
                        scheduler,
                        trigger,
                        performer,
                        Origin(origin.schedule, caused_by),
                    )
                except Exception as e:
                    self._logger.error(e)

    def create_tasks(self, loop, scheduler):
        """
        Initialise the event queue, create all async tasks, and start
        the APScheduler.

        Must be called from within a running event loop (e.g. from an
        ``asyncSetUp`` coroutine or just before ``loop.run_forever()``).

        :param loop: the running :py:class:`asyncio.AbstractEventLoop`
        :param scheduler: an ``AsyncIOScheduler`` that has already been
            configured via :py:meth:`MyHome.schedule`
        """
        self._queue = asyncio.Queue()
        loop.create_task(self._run(scheduler), name="Process _run(scheduler)")
        for gateway in self._protocols:
            loop.create_task(
                gateway.run(
                    [
                        lambda trigger: self._on_protocol_event(
                            scheduler, trigger
                        )
                    ]
                ),
                name=("On protocol {} event".format(gateway.PROTOCOL)),
            )
        loop.call_soon(scheduler.start)

    async def monitor(self):
        """
        Periodically log all running asyncio tasks for debugging purposes.

        Sleeps for three minutes between each log entry.
        """
        while True:
            self._logger.debug("\n\nNew tasks:\n")
            for task in asyncio.all_tasks():
                self._logger.debug(task.get_name())
            await asyncio.sleep(180)

    def run(self, scheduler):
        """
        Start the asyncio event loop and run until a :py:exc:`KeyboardInterrupt`.

        Connects the Redis gateway, registers its callbacks, and then
        enters ``loop.run_forever()``.  On exit the loop is closed cleanly.

        :param scheduler: an ``AsyncIOScheduler`` that has already been
            configured via :py:meth:`MyHome.schedule`
        """
        loop = asyncio.get_event_loop()
        loop.set_debug(enabled=False)
        self.create_tasks(loop, scheduler)
        loop.create_task(self.monitor(), name="monitor")
        try:
            loop.run_until_complete(self._redis_gateway.connect())
            self._redis_gateway.create_tasks(
                loop,
                lambda new_appliance: self._on_appliance_updated_by_redis(
                    scheduler, new_appliance
                ),
                self._on_performer_updated_by_redis,
            )
            loop.run_forever()
        except KeyboardInterrupt as e:
            self._logger.error(e)
            loop.run_until_complete(self.disconnect())
            loop.close()
        finally:
            loop.run_until_complete(self.disconnect())
            loop.close()
