# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What the brain publishes it has pending (homino#203): a timer armed,
fired and cancelled while the process runs, and the next runs of the cron
and sun schedules."""

import asyncio
import copy
import datetime
import json
import unittest
from pathlib import Path
from unittest import mock

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import home
from home.configuration import Configuration
from home.configuration.build import HomeWithoutSecrets
from home.configuration.resource import (
    Appliance,
    Performer,
    Role,
    Schedule,
    Source,
    Tagged,
)
from home.pending import Pending
from home.process.deliveries import Deliveries
from home.redis.memory import Memory
from home.redis.pending import Horizon, Publisher

forced = home.appliance.sprinkler.event.forced.Event


def a_garden(timeout):
    """A sprinkler forced on in the evening, stopped timeout seconds
    after it's forced on."""
    configuration = Configuration(addresses={})
    configuration.add(
        Appliance(
            "sprinkler",
            "sprinkler",
            "Garden",
            [],
            [],
            Source("garden.yaml", 1),
        )
    )
    configuration.add(
        Performer(
            "sprinkler commands",
            "sprinkler",
            [],
            [],
            [],
            Source("garden.yaml", 5),
            Role.MAIN,
        )
    )
    configuration.add(
        Schedule(
            "in the evening",
            "cron",
            [],
            ["sprinkler commands"],
            {
                "notify events": [
                    Tagged(
                        "home.appliance.sprinkler.event.forced.Event.On", ""
                    )
                ],
                "hour": 21,
                "minute": 0,
            },
            Source("garden.yaml", 9),
        )
    )
    configuration.add(
        Schedule(
            "stop after a while",
            "state.entering.delay",
            [],
            ["sprinkler commands"],
            {
                "notify events": [
                    Tagged(
                        "home.appliance.sprinkler.event.forced.Event.Not", ""
                    )
                ],
                "when appliance state became": "Forced On",
                "and timeout expires": timeout,
            },
            Source("garden.yaml", 16),
        )
    )
    return HomeWithoutSecrets(configuration, Path("."))


class Kept(object):
    def __init__(self):
        self.records = []

    async def write(self, record):
        self.records.append(record)


class WhileTheProcessRuns(unittest.IsolatedAsyncioTestCase):
    """The process running, with the sprinkler stopped TIMEOUT seconds
    after it's forced on, and what is pending published."""

    TIMEOUT = 0.0

    async def asyncSetUp(self):
        self.my_home = a_garden(self.TIMEOUT)
        self.kept = Kept()
        self.process = home.Process(self.my_home, mock.AsyncMock(), self.kept)
        self.scheduler = AsyncIOScheduler()
        self.my_home.schedule(self.scheduler, self.process.schedule)
        self.client = Memory().client()
        publisher = Publisher(
            self.client,
            "brain",
            self.scheduler,
            self.process.deliveries,
            self.process.changes,
            Horizon(24, 10, 600),
        )
        self.process.create_tasks(asyncio.get_running_loop(), self.scheduler)
        self.publishing = asyncio.create_task(publisher.run())
        (self.performer,) = self.my_home.performers
        (self.in_the_evening,) = self.my_home.find_scheduler_triggers(
            "in the evening"
        )
        self.sprinkler = self.my_home.appliances.find("sprinkler")

    async def asyncTearDown(self):
        self.publishing.cancel()
        self.scheduler.shutdown(wait=False)
        for task in asyncio.all_tasks():
            if task is not asyncio.current_task():
                task.cancel()

    async def published(self, until):
        """What is published once until says so, waiting a second at most."""
        for _ in range(100):
            data = await self.client.get("pending:brain")
            if data is not None:
                pending = Pending.from_dict(json.loads(data))
                if until(pending):
                    return pending
            await asyncio.sleep(0.01)
        self.fail("never published as expected: {}".format(data))

    async def reached(self, state):
        """The sprinkler's state once it is state, waiting a second at
        most: a delivery reaches the appliance after the scheduler has
        let go of its timer, and so after what is pending is published."""
        for _ in range(100):
            await asyncio.sleep(0.01)
            if self.sprinkler.state.VALUE == state:
                break
        return self.sprinkler.state.VALUE


class TestATimerFiring(WhileTheProcessRuns):
    TIMEOUT = 0.3

    async def test_a_timer_is_listed_when_armed_and_gone_when_it_fires(self):
        await self.process.schedule(self.performer, self.in_the_evening)

        armed = await self.published(lambda pending: pending.timers)

        (timer,) = armed.timers
        (record,) = self.kept.records
        self.assertEqual(
            ("stop after a while", "sprinkler", "exiting", record.id),
            (
                timer.schedule,
                timer.appliance,
                timer.cancelled_when,
                timer.caused_by,
            ),
        )
        self.assertEqual(
            ["home.appliance.sprinkler.event.forced.Event.Not"],
            [event.name for event in timer.deliveries[0].events],
        )
        fired = await self.published(lambda pending: not pending.timers)
        self.assertEqual([], fired.timers)
        self.assertEqual("Off", await self.reached("Off"))


class TestATimerCancelled(WhileTheProcessRuns):
    TIMEOUT = 60

    async def test_a_timer_cancelled_is_gone(self):
        await self.process.schedule(self.performer, self.in_the_evening)
        await self.published(lambda pending: pending.timers)

        snapshot = copy.deepcopy(self.sprinkler)
        snapshot.notify(forced.Off)
        await self.process.web_ui.on_appliance_updated(
            self.scheduler, snapshot
        )

        cancelled = await self.published(lambda pending: not pending.timers)
        self.assertEqual([], cancelled.timers)
        self.assertEqual("Off", self.sprinkler.state.VALUE)


class TestRuns(unittest.TestCase):
    def setUp(self):
        self.deliveries = Deliveries()
        self.scheduler = AsyncIOScheduler()
        self.performer = home.Performer(
            "garden lights",
            home.appliance.light.Appliance("garden light", []),
            [],
            [],
        )
        self.rome = pytz.timezone("Europe/Rome")

    def add(self, trigger):
        self.scheduler.add_job(
            self.deliveries.schedule, trigger, args=(self.performer, trigger)
        )

    def runs(self, since, hours):
        return Pending.runs_of(
            self.scheduler.get_jobs(),
            self.deliveries,
            since,
            since + datetime.timedelta(hours=hours),
            10,
        )

    def test_the_next_sunsets_with_what_they_deliver(self):
        sunset = home.scheduler.trigger.sun.sunset.Trigger(
            "at sunset", [], 45.20, 13.20, 280
        )
        sunset._timezone = self.rome
        self.add(sunset)
        morning = self.rome.localize(datetime.datetime(2000, 12, 1, 6))

        runs = self.runs(morning, 36)

        self.assertEqual(
            [(2000, 12, 1, 16, 24), (2000, 12, 2, 16, 24)],
            [
                datetime.datetime.fromtimestamp(run.at, self.rome).timetuple()[
                    :5
                ]
                for run in runs
            ],
        )
        self.assertEqual("sun.sunset", runs[0].type)
        self.assertEqual(
            ["home.event.sun.phase.Event.Sunset"],
            [event.name for event in runs[0].deliveries[0].events],
        )

    def test_at_most_most_runs_of_one_schedule(self):
        every_minute = home.scheduler.trigger.interval.Trigger(
            "every minute", [], minutes=1
        )
        self.add(every_minute)

        runs = self.runs(datetime.datetime.now(datetime.timezone.utc), 24)

        self.assertEqual(10, len(runs))

    def test_a_circadian_rhythm_keeps_its_turn(self):
        circadian = home.scheduler.trigger.circadian_rhythm.Trigger(
            "circadian", [], [1, 2, 3, 4]
        )
        self.add(circadian)
        turn = circadian._iterator

        self.runs(datetime.datetime.now(datetime.timezone.utc), 24)

        self.assertEqual(turn, circadian._iterator)

    def test_a_circadian_rhythm_delivers_one_event_at_each_run(self):
        brightness = home.appliance.light.event.brightness.Event
        circadian = home.scheduler.trigger.circadian_rhythm.Trigger(
            "circadian",
            [],
            [brightness(10), brightness(20), brightness(30), brightness(40)],
        )
        circadian._timezone = self.rome
        self.add(circadian)
        early = self.rome.localize(datetime.datetime(2000, 12, 1, 5))

        runs = self.runs(early, 20)

        self.assertEqual(
            [("06", "20"), ("12", "30"), ("18", "40"), ("00", "10")],
            [
                (
                    datetime.datetime.fromtimestamp(
                        run.at, self.rome
                    ).strftime("%H"),
                    run.deliveries[0].events[0].value,
                )
                for run in runs
            ],
        )
        self.assertEqual(["in_turn"], [d.when for d in runs[0].deliveries])

    def test_state_and_protocol_triggers_have_no_runs(self):
        self.add(home.scheduler.trigger.state.entering.Trigger("t", [], "On"))

        self.assertEqual(
            [], self.runs(datetime.datetime.now(datetime.timezone.utc), 24)
        )
