# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What a change from another node does: the web UI publishes an
appliance's new state in Redis."""

import logging
from typing import Any

from home import record as records
from home.process.recorder import Recorder
from home.process.steps import Steps
from home.process.state import StateReactions
from home.process.writers import Writers


class WebUI(object):
    """
    The appliances changed by another node, the web UI.

    >>> import home
    >>> import asyncio, copy
    >>> from pathlib import Path
    >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
    >>> from home.configuration import Configuration
    >>> from home.configuration.build import HomeWithoutSecrets
    >>> from home.configuration.resource import Appliance, Source
    >>> from home.process.changes import Changes
    >>> from home.process.deliveries import Deliveries
    >>> class Valve:  # a command: plugins have the real ones
    ...     label = "valve"
    ...     def make_msgs_from(self, old_state, new_state):
    ...         return ["open"] if new_state.is_on and not old_state.is_on else []
    >>> class Garden(HomeWithoutSecrets):
    ...     def _build_performers(self):
    ...         sprinkler = self._appliances.find("sprinkler")
    ...         return [home.Performer("sprinkler commands", sprinkler, [Valve()], [])]
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(Appliance(
    ...     "sprinkler", "sprinkler", "Garden", [], [], Source("garden.yaml", 1)))
    >>> my_home = Garden(configuration, Path("."))
    >>> class Kept:
    ...     async def write(self, record):
    ...         print(record.source.KIND, ":", record.old_state, "->", record.new_state,
    ...               record.commands)
    >>> class Bus:
    ...     WRITER_TIMEOUT = 1.0
    ...     async def writer(self, msgs, performer):
    ...         if msgs:
    ...             print(performer.name, "sends", msgs)
    >>> writers = Writers()
    >>> writers.add(Bus())
    >>> deliveries = Deliveries()
    >>> web_ui = WebUI(my_home, StateReactions(my_home, deliveries, Changes()), Recorder(Kept()), writers)

    A snapshot changing nothing isn't recorded; a change is, and the
    performer without triggers sends its commands' messages:

    >>> snapshot = copy.deepcopy(my_home.appliances.find("sprinkler"))
    >>> asyncio.run(web_ui.on_appliance_updated(AsyncIOScheduler(), snapshot))
    >>> _ = snapshot.notify(home.appliance.sprinkler.event.forced.Event.On)
    >>> asyncio.run(web_ui.on_appliance_updated(AsyncIOScheduler(), snapshot))
    sprinkler commands sends ['open']
    web UI : Off -> Forced On ['open']
    """

    def __init__(
        self,
        my_home: Any,
        reactions: StateReactions,
        recorder: Recorder,
        writers: Writers,
    ):
        """
        :param my_home: the home: its appliances and performers
        :param reactions: what a state change starts
        :param recorder: makes and keeps the records
        :param writers: send the commands' messages
        """
        self._my_home = my_home
        self._reactions = reactions
        self._recorder = recorder
        self._writers = writers
        self._steps = Steps(my_home)
        self._logger = logging.getLogger(__name__)

    async def on_appliance_updated(
        self, scheduler: Any, new_appliance: Any
    ) -> None:
        """
        The appliance as another node published it: the local one takes
        its state, then every trigger-less performer of it runs the state
        reactions and sends its commands' messages (the others react when
        the bus confirms the change). Only a change is recorded.

        :param scheduler: the APScheduler instance
        :param new_appliance: the appliance received from Redis
        """
        old_appliance = self._my_home.appliances.find(new_appliance.name)
        events = list(new_appliance.state - old_appliance.state)
        if self._steps.is_for(old_appliance):
            await self._update_by_role(
                scheduler, old_appliance, new_appliance, events
            )
            return
        old_state, new_state = old_appliance.update(new_appliance)
        self._logger.debug(
            "Appliance {} updated by redis ({} -> {})".format(
                new_appliance.name, old_state.compute(), new_state.compute()
            )
        )
        record = self._recorder.new(
            old_appliance, records.WebUI(), events, old_state, new_state, None
        )
        for performer in self._my_home.performers:
            if not performer.is_for(old_appliance) or performer.triggers:
                continue
            try:
                await self._reactions.react(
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
                await self._writers.send(msgs, performer)
            except Exception as e:
                self._logger.error(e)
        if old_state != new_state:
            await self._recorder.keep(record)

    async def _update_by_role(
        self,
        scheduler: Any,
        appliance: Any,
        new_appliance: Any,
        events: Any,
    ) -> None:
        """
        Take the published state for an appliance whose performers have
        roles: if it changed, the state reactions run once, and the main
        performer sends the change. Action performers don't run: their own
        triggers and schedules do.

        :param scheduler: the APScheduler instance
        :param appliance: the local appliance
        :param new_appliance: the appliance received from Redis
        :param events: the events the published state has and the local
            one hasn't

        ``Wired(ROLES)``, in ``home.tests.test_process_by_role``, is a hall
        light whose main performer drives two relays, at 1/1/1 and 1/1/2; a wall
        switch, an input at 1/1/1, the first relay's address (on forces the light
        on, off forces it off); and a bell, an action whose button at 1/1/9
        changes nothing in the light, and which chimes at 9/9/9 whenever it runs.
        It runs them through the brain's schedules, bus messages and web UI, and
        ``wired.bus.sent`` keeps what each performer sends.

        >>> import asyncio
        >>> import home
        >>> from home.tests.test_process_by_role import ROLES, Wired
        >>> forced = home.appliance.light.event.forced.Event
        >>> wired = Wired(ROLES)
        >>> import copy
        >>> published = copy.deepcopy(wired.hall.light)
        >>> _ = published.notify(forced.On)

        Both relays are sent to, and the bell doesn't chime:

        >>> asyncio.run(wired.web_ui._update_by_role(
        ...     wired.scheduler, wired.hall.light, published, [forced.On]))
        >>> (wired.hall.light.state.VALUE, wired.bus.sent)
        ('Forced On', [('hall light', ['1/1/1 on', '1/1/2 on'])])

        The same state published again sends nothing:

        >>> wired.bus.sent.clear()
        >>> asyncio.run(wired.web_ui._update_by_role(
        ...     wired.scheduler, wired.hall.light, published, []))
        >>> wired.bus.sent
        []
        """
        step = self._steps.of_update(appliance, new_appliance)
        if not step.changed:
            return
        record = self._recorder.new(
            appliance,
            records.WebUI(),
            events,
            step.old_state,
            step.new_state,
            None,
        )
        try:
            await self._reactions.react(
                scheduler, appliance, step.old_state, step.new_state, record
            )
            record.commands.extend(str(msg) for msg in step.msgs)
            for sender, msgs in step.sent:
                await self._writers.send(msgs, sender)
        except Exception as e:
            self._logger.error(e)
        await self._recorder.keep(record)

    async def on_performer_updated(
        self, performer: Any, old_state: Any, new_state: Any
    ) -> None:
        """
        A performer another node ran: send its commands' messages.

        :param performer: the performer to run
        :param old_state: the appliance state before the update
        :param new_state: the appliance state after the update

        >>> import asyncio
        >>> import home
        >>> class Valve:
        ...     label = "valve"
        ...     def make_msgs_from(self, old_state, new_state):
        ...         return ["open"] if new_state.is_on else ["close"]
        >>> class Bus:
        ...     WRITER_TIMEOUT = 1.0
        ...     async def writer(self, msgs, performer):
        ...         print(performer.name, "sends", msgs)
        >>> writers = Writers()
        >>> writers.add(Bus())
        >>> sprinkler = home.appliance.sprinkler.Appliance("sprinkler", [])
        >>> performer = home.Performer("sprinkler commands", sprinkler, [Valve()], [])
        >>> old_state, new_state = sprinkler.notify(
        ...     home.appliance.sprinkler.event.forced.Event.On)
        >>> web_ui = WebUI(None, None, None, writers)  # it only sends
        >>> asyncio.run(web_ui.on_performer_updated(performer, old_state, new_state))
        sprinkler commands sends ['open']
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
            await self._writers.send(msgs, performer)
        except Exception as e:
            self._logger.error(e)
