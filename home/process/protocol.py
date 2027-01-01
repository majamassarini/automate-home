# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What a message from a bus does: the protocol schedules it starts, and
the performers whose protocol triggers it matches."""

import logging
from typing import Any

import home
from home import record as records
from home.process.deliveries import Deliveries
from home.process.recorder import Recorder
from home.process.steps import Steps
from home.process.state import StateReactions
from home.process.writers import Writers


class ProtocolTriggers(object):
    """
    The messages from the buses, as protocol triggers.

    A garden button forcing a sprinkler on (plugins have the real
    protocol triggers):

    >>> import asyncio
    >>> from unittest import mock
    >>> from pathlib import Path
    >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
    >>> from home.configuration import Configuration
    >>> from home.configuration.build import HomeWithoutSecrets
    >>> from home.configuration.resource import Appliance, Source
    >>> forced = home.appliance.sprinkler.event.forced.Event
    >>> class Button(home.protocol.Trigger):
    ...     DEFAULT_EVENTS = [forced.On]
    ...     def __init__(self):
    ...         super().__init__(None)
    ...         self.label = "garden button"
    ...     def is_triggered(self, description):
    ...         return isinstance(description, Button)
    ...     def __eq__(self, other):
    ...         return isinstance(other, Button)
    ...     def __hash__(self):
    ...         return hash(Button)
    >>> class Garden(HomeWithoutSecrets):
    ...     def _build_performers(self):
    ...         sprinkler = self._appliances.find("sprinkler")
    ...         return [home.Performer("garden button", sprinkler, [], [Button()])]
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(Appliance(
    ...     "sprinkler", "sprinkler", "Garden", [], [], Source("garden.yaml", 1)))
    >>> my_home = Garden(configuration, Path("."))
    >>> class Kept:
    ...     async def write(self, record):
    ...         print(record.source.trigger, ":", record.old_state, "->", record.new_state,
    ...               [(event.name, event.outcome.value) for event in record.events])
    >>> from home.process.changes import Changes
    >>> deliveries, scheduler = Deliveries(), AsyncIOScheduler()
    >>> my_home.schedule(scheduler, deliveries.schedule)
    >>> protocol_triggers = ProtocolTriggers(
    ...     my_home, deliveries, StateReactions(my_home, deliveries, Changes()),
    ...     Recorder(Kept()), mock.AsyncMock(), Writers())

    The press is recorded, with the button as its source:

    >>> asyncio.run(protocol_triggers.update(scheduler, Button()))
    Button : Off -> Forced On [('home.appliance.sprinkler.event.forced.Event.On', 'changed')]
    """

    def __init__(
        self,
        my_home: Any,
        deliveries: Deliveries,
        reactions: StateReactions,
        recorder: Recorder,
        redis_gateway: Any,
        writers: Writers,
    ):
        """
        :param my_home: the home: who listens to which protocol trigger
        :param deliveries: where the protocol schedules' deliveries go
        :param reactions: what a state change starts
        :param recorder: makes and keeps the records
        :param redis_gateway: saves and publishes the changed appliances
        :param writers: send the commands' messages
        """
        self._my_home = my_home
        self._deliveries = deliveries
        self._reactions = reactions
        self._recorder = recorder
        self._redis_gateway = redis_gateway
        self._writers = writers
        self._steps = Steps(my_home)
        self._logger = logging.getLogger(__name__)

    async def on_event(self, scheduler: Any, trigger: Any) -> None:
        """
        A message from a bus: first the protocol schedules it starts are
        queued, then the performers listening to it are updated.

        :param scheduler: the APScheduler instance
        :param trigger: the protocol trigger received from the bus
        """
        await self.schedule(trigger)
        await self.update(scheduler, trigger)

    async def schedule(self, trigger: Any) -> None:
        """
        Queue a delivery of every protocol scheduler trigger the message
        starts, to each of its performers.

        :param trigger: the protocol trigger received from the bus
        """
        for scheduler_trigger in self._my_home.scheduler_triggers:
            if (
                scheduler_trigger.type
                != home.scheduler.trigger.protocol.Trigger.type
            ):
                continue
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
                    await self._deliveries.schedule(
                        performer, scheduler_trigger
                    )

    async def update(self, scheduler: Any, trigger: Any) -> None:
        """
        Apply the message to each performer listening to it: its appliance
        changes, the state reactions run, the change is recorded, saved and
        published, and the commands' messages are sent.

        :param scheduler: the APScheduler instance
        :param trigger: the protocol trigger received from the bus
        """
        for performer in self._my_home.find_performers_by_trigger(trigger):
            if self._steps.is_for(performer.appliance):
                await self._update_by_role(scheduler, performer, trigger)
                continue
            try:
                matched = records.matching(performer, trigger)
                old_state, new_state = performer.update_by(trigger)
                if not (old_state and new_state):
                    continue
                record = self._recorder.new(
                    performer.appliance,
                    records.ProtocolTrigger.of(performer, matched),
                    [e for t in matched for e in t.events],
                    old_state,
                    new_state,
                    None,
                )
                await self._reactions.react(
                    scheduler,
                    performer.appliance,
                    old_state,
                    new_state,
                    record,
                )
                msgs = performer.execute(old_state, new_state)
                record.commands.extend(str(msg) for msg in msgs)
                await self._recorder.keep(record)
                await self._redis_gateway.on_appliance_updated_by_process(
                    performer.appliance, old_state, new_state
                )
                if msgs:
                    await self._writers.send(msgs, performer)
            except Exception as e:
                self._logger.error(e)

    async def _update_by_role(
        self, scheduler: Any, performer: Any, trigger: Any
    ) -> None:
        """
        Apply the message to a performer of an appliance whose performers
        have roles: the appliance changes, the state reactions run, the
        change is recorded, saved and published; the performer sends its
        commands if it is an action performer, then the main performer
        sends the change, but nothing back to the device the message came
        from.

        :param scheduler: the APScheduler instance
        :param performer: a performer listening to the message
        :param trigger: the protocol trigger received from the bus

        ``Wired(ROLES)``, in ``home.tests.test_process_by_role``, is a hall
        light whose main performer drives two relays, at 1/1/1 and 1/1/2; a wall
        switch, an input at 1/1/1, the first relay's address (on forces the light
        on, off forces it off); and a bell, an action whose button at 1/1/9
        changes nothing in the light, and which chimes at 9/9/9 whenever it runs.
        It runs them through the brain's schedules, bus messages and web UI, and
        ``wired.bus.sent`` keeps what each performer sends.

        >>> import asyncio
        >>> from home.tests.test_process_by_role import ROLES, Wired
        >>> forced = home.appliance.light.event.forced.Event
        >>> wired = Wired(ROLES)
        >>> from home.tests.test_process_by_role import Message
        >>> light, switch, bell = wired.hall.performers

        The wall switch shares its address with the first relay: only the
        second relay is sent to:

        >>> asyncio.run(wired.protocol_triggers._update_by_role(
        ...     wired.scheduler, switch, Message("1/1/1", "on")))
        >>> (wired.hall.light.state.VALUE, wired.bus.sent)
        ('Forced On', [('hall light', ['1/1/2 on'])])

        A message the performer doesn't listen to does nothing:

        >>> wired.bus.sent.clear()
        >>> asyncio.run(wired.protocol_triggers._update_by_role(
        ...     wired.scheduler, switch, Message("7/7/7", "off")))
        >>> (wired.hall.light.state.VALUE, wired.bus.sent)
        ('Forced On', [])

        The bell's button chimes, and changes nothing in the light:

        >>> asyncio.run(wired.protocol_triggers._update_by_role(
        ...     wired.scheduler, bell, Message("1/1/9", "on")))
        >>> wired.bus.sent
        [('hall bell', ['9/9/9 chime'])]
        """
        try:
            matched = records.matching(performer, trigger)
            step = self._steps.of_message(performer, trigger)
            if step is None:
                return
            record = self._recorder.new(
                performer.appliance,
                records.ProtocolTrigger.of(performer, matched),
                [e for t in matched for e in t.events],
                step.old_state,
                step.new_state,
                None,
            )
            if step.changed:
                await self._reactions.react(
                    scheduler,
                    performer.appliance,
                    step.old_state,
                    step.new_state,
                    record,
                )
            record.commands.extend(str(msg) for msg in step.msgs)
            await self._recorder.keep(record)
            await self._redis_gateway.on_appliance_updated_by_process(
                performer.appliance, step.old_state, step.new_state
            )
            for sender, msgs in step.sent:
                if msgs:
                    await self._writers.send(msgs, sender)
        except Exception as e:
            self._logger.error(e)
