# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""A state.entering.to schedule watches the appliance of the performers it
is scheduled for, and sends its events to other performers: a scene
switches a lamp on when it is triggered, by its button or from the web UI
alike (majamassarini/homino#91)."""

import unittest
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler

import home
from home import record as records
from home.configuration import Configuration
from home.configuration.build import HomeWithoutSecrets
from home.configuration.resource import (
    Appliance,
    Group,
    Performer,
    Role,
    Schedule,
    Source,
    Tagged,
)
from home.process.changes import Changes
from home.process.deliveries import Deliveries
from home.process.state import StateReactions

scene = home.event.scene.Event
lamp_on = home.appliance.light.event.forced.Event.On


def _configuration():
    configuration = Configuration(addresses={})
    source = Source("home.yaml", 1)
    configuration.add(
        Appliance("watch tv", "sensor.scene", "Scenes", [], [], source)
    )
    configuration.add(Appliance("lamp", "light", "Lights", [], [], source))
    configuration.add(Group("lamps", None, source))
    configuration.add(
        Performer(
            "watch tv button", "watch tv", [], [], [], source, Role.INPUT
        )
    )
    configuration.add(
        Performer(
            "lamp commands", "lamp", ["lamps"], [], [], source, Role.MAIN
        )
    )
    configuration.add(
        Schedule(
            "watch tv switches the lamp on",
            "state.entering.to",
            [],
            ["watch tv button"],
            {
                "when appliance state became": "Triggered",
                "and notify new events": [
                    Tagged("home.appliance.light.event.forced.Event.On", "")
                ],
                "to performers": "lamps",
            },
            source,
        )
    )
    return configuration


class TestStateEnteringTo(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.my_home = HomeWithoutSecrets(_configuration(), Path("."))
        self.deliveries = Deliveries()
        self.scheduler = AsyncIOScheduler()
        self.my_home.schedule(self.scheduler, self.deliveries.schedule)
        self.reactions = StateReactions(
            self.my_home, self.deliveries, Changes()
        )

    async def change(self, name, event):
        appliance = self.my_home.appliances.find(name)
        old_state, new_state = appliance.notify(event)
        record = records.Record.of(
            "1-0",
            0.0,
            appliance,
            records.WebUI(),
            [event],
            old_state,
            new_state,
            None,
        )
        await self.reactions.react(
            self.scheduler, appliance, old_state, new_state, record
        )

    def queued(self):
        found = []
        while not self.deliveries._queue.empty():
            found.append(self.deliveries._queue.get_nowait())
        return found

    async def test_the_scene_entering_triggered_sends_the_lamp_its_events(
        self,
    ):
        await self.change("watch tv", scene.Triggered)
        [(performer, trigger, _, origin)] = self.queued()
        self.assertEqual("lamp commands", performer.name)
        self.assertEqual([lamp_on], list(trigger.events))
        self.assertEqual("1-0", origin.caused_by)

    async def test_the_scene_gets_nothing(self):
        await self.change("watch tv", scene.Triggered)
        self.assertNotIn(
            "watch tv button", [p.name for p, _, _, _ in self.queued()]
        )

    async def test_nothing_when_the_scene_doesnt_enter_triggered(self):
        await self.change("watch tv", scene.Untriggered)
        self.assertEqual([], self.queued())

    async def test_the_lamp_changing_doesnt_start_it(self):
        await self.change("lamp", lamp_on)
        self.assertEqual([], self.queued())
