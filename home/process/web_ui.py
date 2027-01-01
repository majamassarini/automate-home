# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What a change from another node does: the web UI asks the brain, in
Redis, to notify, enable or disable events (or, from an older web UI,
publishes an appliance's new state)."""

import logging
from typing import Any

from home import record as records
from home.redis.gateway.client.appliance import DISABLE, ENABLE, NOTIFY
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
    >>> web_ui = WebUI(my_home, StateReactions(my_home, deliveries, Changes()), Recorder(Kept()), writers, None)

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
        redis_gateway: Any,
    ):
        """
        :param my_home: the home: its appliances and performers
        :param reactions: what a state change starts
        :param recorder: makes and keeps the records
        :param writers: send the commands' messages
        :param redis_gateway: saves and publishes the appliances the web
            UI asked to change
        """
        self._my_home = my_home
        self._reactions = reactions
        self._recorder = recorder
        self._writers = writers
        self._redis_gateway = redis_gateway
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
        await self._run_trigger_less(
            scheduler, old_appliance, old_state, new_state, events
        )

    async def on_changes(
        self, scheduler: Any, appliance: Any, changes: Any
    ) -> None:
        """
        The changes another node, the web UI, asks for: an event notified
        goes through the same steps as from any other source (the main
        performer, or the trigger-less ones without roles, and the state
        reactions), one at a time; an event enabled or disabled is only
        applied. Then the appliance is saved and published, so the web UI
        shows what came of them.

        :param scheduler: the APScheduler instance
        :param appliance: the appliance
        :param changes: a list of ``[change, event]``, change one of
            :py:data:`home.redis.gateway.client.appliance.NOTIFY`,
            ``ENABLE``, ``DISABLE``

        ``Wired(ROLES)``, in ``home.tests.test_process_by_role``, is a hall
        light whose main performer drives two relays, at 1/1/1 and 1/1/2; a wall
        switch, an input at 1/1/1, the first relay's address (on forces the light
        on, off forces it off); and a bell, an action whose button at 1/1/9
        changes nothing in the light, and which chimes at 9/9/9 whenever it runs.
        ``wired.bus.sent`` keeps what each performer sends, ``wired.redis.states``
        the states published in Redis.

        >>> import asyncio
        >>> import home
        >>> from home.redis.gateway.client.appliance import DISABLE, ENABLE, NOTIFY
        >>> from home.tests.test_process_by_role import ROLES, Wired
        >>> forced = home.appliance.light.event.forced.Event
        >>> wired = Wired(ROLES)

        Each event is a change of its own; the bell doesn't chime:

        >>> asyncio.run(wired.web_ui.on_changes(wired.scheduler, wired.hall.light,
        ...     [[NOTIFY, forced.On], [NOTIFY, forced.Off]]))
        >>> wired.bus.sent
        [('hall light', ['1/1/1 on', '1/1/2 on']), ('hall light', ['1/1/1 off', '1/1/2 off'])]
        >>> wired.redis.states
        ['Off']

        A disabled event type ignores the events that follow; nothing is
        sent, and the state is published anyway:

        >>> wired.bus.sent.clear()
        >>> asyncio.run(wired.web_ui.on_changes(wired.scheduler, wired.hall.light,
        ...     [[DISABLE, forced.On], [NOTIFY, forced.On]]))
        >>> (wired.bus.sent, wired.redis.states)
        ([], ['Off', 'Off'])

        Enabled again, it is a change:

        >>> asyncio.run(wired.web_ui.on_changes(wired.scheduler, wired.hall.light,
        ...     [[ENABLE, forced.On], [NOTIFY, forced.On]]))
        >>> wired.bus.sent
        [('hall light', ['1/1/1 on', '1/1/2 on'])]

        An unknown or malformed change is skipped, and the next one
        applied:

        >>> asyncio.run(wired.web_ui.on_changes(wired.scheduler, wired.hall.light,
        ...     [["explode", forced.Off], [NOTIFY], [NOTIFY, forced.Off]]))
        >>> wired.hall.light.state.VALUE
        'Off'
        """
        for change in changes:
            try:
                kind, event = change
                if kind == NOTIFY:
                    await self._notify(scheduler, appliance, event)
                elif kind == ENABLE:
                    appliance.enable(event)
                elif kind == DISABLE:
                    appliance.disable(event)
                else:
                    self._logger.error(
                        "Unknown change {} for {}".format(
                            change, appliance.name
                        )
                    )
            except Exception as e:
                self._logger.error(e)
        await self._redis_gateway.save(appliance)
        await self._redis_gateway.notify(appliance)

    async def _notify(
        self, scheduler: Any, appliance: Any, event: Any
    ) -> None:
        """
        Notify an event the web UI asked for, through the path of the
        appliance: by role, or every trigger-less performer without roles.

        :param scheduler: the APScheduler instance
        :param appliance: the appliance
        :param event: the event

        >>> import asyncio
        >>> import home
        >>> from home.tests.test_process_by_role import NO_ROLES, ROLES, Wired
        >>> forced = home.appliance.light.event.forced.Event
        >>> for roles in (ROLES, NO_ROLES):
        ...     wired = Wired(roles)
        ...     asyncio.run(wired.web_ui._notify(wired.scheduler, wired.hall.light, forced.On))
        ...     print(wired.hall.light.state.VALUE, wired.bus.sent)
        Forced On [('hall light', ['1/1/1 on', '1/1/2 on'])]
        Forced On [('hall light', ['1/1/1 on', '1/1/2 on'])]
        """
        if self._steps.is_for(appliance):
            await self._run_step(
                scheduler,
                appliance,
                self._steps.of_web_ui(appliance, event),
                [event],
            )
        else:
            old_state, new_state = appliance.notify(event)
            await self._run_trigger_less(
                scheduler, appliance, old_state, new_state, [event]
            )

    async def _run_trigger_less(
        self,
        scheduler: Any,
        appliance: Any,
        old_state: Any,
        new_state: Any,
        events: Any,
    ) -> None:
        """
        An appliance whose performers have no roles changed from the web
        UI: every trigger-less performer of it runs the state reactions
        and sends its commands' messages. Only a change is recorded.

        :param scheduler: the APScheduler instance
        :param appliance: the appliance
        :param old_state: its state before the change
        :param new_state: its state after the change
        :param events: the events that changed it

        ``Wired(NO_ROLES)``, in ``home.tests.test_process_by_role``, is a
        hall light whose performers have no roles: one without triggers
        drives two relays, at 1/1/1 and 1/1/2; a wall switch at 1/1/1
        forces it; a bell's button at 1/1/9 chimes at 9/9/9. ``wired.bus.sent``
        keeps what each performer sends.

        >>> import asyncio
        >>> import home
        >>> from home.tests.test_process_by_role import NO_ROLES, Wired
        >>> forced = home.appliance.light.event.forced.Event
        >>> wired = Wired(NO_ROLES)
        >>> old_state, new_state = wired.hall.light.notify(forced.On)

        Only the performer without triggers sends:

        >>> asyncio.run(wired.web_ui._run_trigger_less(
        ...     wired.scheduler, wired.hall.light, old_state, new_state, [forced.On]))
        >>> wired.bus.sent
        [('hall light', ['1/1/1 on', '1/1/2 on'])]
        """
        record = self._recorder.new(
            appliance, records.WebUI(), events, old_state, new_state, None
        )
        for performer in self._my_home.performers:
            if not performer.is_for(appliance) or performer.triggers:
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
        await self._run_step(
            scheduler,
            appliance,
            self._steps.of_update(appliance, new_appliance),
            events,
        )

    async def _run_step(
        self, scheduler: Any, appliance: Any, step: Any, events: Any
    ) -> None:
        """
        A change from the web UI to an appliance whose performers have
        roles: if it changed, the state reactions run once, the main
        performer's messages are sent, and the change is recorded.

        :param scheduler: the APScheduler instance
        :param appliance: the appliance
        :param step: the change, :py:class:`home.process.steps.Step`
        :param events: the events that made it

        ``Wired(ROLES)``, in ``home.tests.test_process_by_role``: a hall light
        whose main performer drives two relays, at 1/1/1 and 1/1/2.

        >>> import asyncio
        >>> import home
        >>> from home.tests.test_process_by_role import ROLES, Wired
        >>> forced = home.appliance.light.event.forced.Event
        >>> wired = Wired(ROLES)
        >>> step = wired.web_ui._steps.of_web_ui(wired.hall.light, forced.On)
        >>> asyncio.run(wired.web_ui._run_step(
        ...     wired.scheduler, wired.hall.light, step, [forced.On]))
        >>> wired.bus.sent
        [('hall light', ['1/1/1 on', '1/1/2 on'])]

        A step that changed nothing sends nothing:

        >>> wired.bus.sent.clear()
        >>> step = wired.web_ui._steps.of_web_ui(wired.hall.light, forced.On)
        >>> asyncio.run(wired.web_ui._run_step(
        ...     wired.scheduler, wired.hall.light, step, [forced.On]))
        >>> wired.bus.sent
        []
        """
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
        >>> web_ui = WebUI(None, None, None, writers, None)  # it only sends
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
