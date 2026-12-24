# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The records Process keeps of each delivery: its source, what each event
did, the commands sent, the timers armed and cancelled, and the record
that led to it (majamassarini/homino#201)."""

import asyncio
import copy
import time
import unittest
from unittest import mock

import home
from home.record import (
    matching,
    Cancelled,
    Event,
    Outcome,
    ProtocolTrigger,
    Record,
    Schedule,
    WebUI,
)
from home.redis.memory import Memory
from home.redis.records import CHANGES, DELIVERIES, Records
from home.tests.test_scheduler_trigger_state_delay_cancelled import (
    ForcedOff,
    ForcedOn,
    Home,
    sprinkler,
    stop_after_duration,
)

forced = sprinkler.event.forced.Event
FORCED = "home.appliance.sprinkler.event.forced.Event"


class Kept(object):
    """Where the records go in these tests."""

    def __init__(self):
        self.records = []

    async def write(self, record):
        self.records.append(record)


def set_duration_when_forced_on():
    """A state schedule delivering at once, on entering Forced On."""
    return home.scheduler.trigger.state.entering.Trigger(
        "set the duration when forced on",
        [sprinkler.event.duration.Event(30)],
        "Forced On",
    )


def watering_time():
    """After the sunset, the watering window opens."""
    return home.scheduler.trigger.cron.Trigger(
        "watering time",
        [home.event.sun.phase.Event.Sunset, home.event.enable.Event.On],
        hour=21,
        minute=30,
    )


class Records_(unittest.IsolatedAsyncioTestCase):
    """A home with a sprinkler, a mock scheduler, and the records kept."""

    def make(self, triggers):
        self.myhome = Home(60, triggers)
        self.kept = Kept()
        self.process = home.Process(self.myhome, mock.AsyncMock(), self.kept)
        self.process._queue = asyncio.Queue()
        self.scheduler = mock.MagicMock()
        self.myhome.schedule(self.scheduler, self.process.schedule)
        self.appliance = self.myhome.appliances.find("sprinkler")
        self.performer = self.myhome.performers[0]

    async def press(self, trigger):
        await self.process._update_performers_by_protocol_trigger(
            self.scheduler, trigger.make_from(None)
        )

    async def drain(self):
        """Deliver what is queued, and what that queues in turn."""
        task = asyncio.create_task(self.process._run(self.scheduler))
        await asyncio.sleep(0.05)
        task.cancel()

    def forked(self):
        """The jobs added for the timers forked so far: (callable,
        timer)."""
        return [
            (c.args[0], c.kwargs["args"][1])
            for c in self.scheduler.add_job.mock_calls
            if isinstance(
                c.kwargs["args"][1],
                home.scheduler.trigger.date.resettable.Trigger,
            )
        ]


class TestSources(Records_):
    async def test_a_button(self):
        self.make([])
        await self.press(ForcedOn)
        (record,) = self.kept.records
        self.assertEqual(
            ProtocolTrigger(
                "sprinkler",
                ForcedOn.NAME,
                "home.tests.test_scheduler_trigger_state_delay_cancelled.ForcedOn",
            ),
            record.source,
        )
        self.assertEqual(
            ("sprinkler", "Off", "Forced On"),
            (record.appliance, record.old_state, record.new_state),
        )
        self.assertEqual(
            [Event(FORCED + ".On", None, Outcome.CHANGED)], record.events
        )
        self.assertTrue(record.changes)
        self.assertIsNone(record.caused_by)

    async def test_a_message_is_applied_once_to_a_performer_in_a_group(self):
        """The performer is in "sprinklers" and in its own group: it used to
        get the message once per group."""
        self.make([])
        (trigger,) = [
            t for t in self.performer.triggers if isinstance(t, ForcedOn)
        ]
        self.assertEqual(
            [self.performer], self.myhome.find_performers_by_trigger(trigger)
        )

    async def test_a_cron(self):
        self.make([watering_time()])
        trigger = self.myhome.scheduler_triggers[0]
        await self.process.schedule(self.performer, trigger)
        await self.drain()
        (record,) = self.kept.records
        self.assertEqual(
            Schedule("watering time", "cron", "sprinkler"), record.source
        )
        self.assertEqual("On", record.new_state)
        self.assertIsNone(record.caused_by)

    async def test_the_web_ui(self):
        self.make([])
        changed = copy.deepcopy(self.appliance)
        changed.notify(forced.On)
        await self.process._on_appliance_updated_by_redis(
            self.scheduler, changed
        )
        (record,) = self.kept.records
        self.assertEqual(WebUI(), record.source)
        self.assertEqual(
            ("Off", "Forced On"), (record.old_state, record.new_state)
        )
        self.assertIn(FORCED + ".On", [e.name for e in record.events])

    async def test_no_change_from_the_web_ui_isnt_recorded(self):
        self.make([])
        await self.process._on_appliance_updated_by_redis(
            self.scheduler, copy.deepcopy(self.appliance)
        )
        self.assertEqual([], self.kept.records)


class TestChains(Records_):
    async def test_a_state_schedule_at_once_is_led_to_by_the_change(self):
        self.make([set_duration_when_forced_on()])
        await self.press(ForcedOn)
        await self.drain()
        change, delivery = self.kept.records
        self.assertEqual(change.id, delivery.caused_by)
        self.assertEqual(
            Schedule(
                "set the duration when forced on",
                "state.entering",
                "sprinkler",
            ),
            delivery.source,
        )
        self.assertEqual(
            [Event("sprinkler.event.duration.Event", "30", Outcome.STORED)],
            delivery.events,
        )
        self.assertFalse(delivery.changes)

    async def test_a_delayed_one_is_armed_then_led_to_by_the_change(self):
        self.make([stop_after_duration()])
        await self.press(ForcedOn)
        await self.drain()  # the trigger queued with no events re-arms it
        (change,) = self.kept.records
        (armed,) = change.armed
        self.assertEqual(
            ("stop the sprinkler after its duration", "sprinkler", "exiting"),
            (armed.schedule, armed.performer, armed.cancelled_when),
        )
        self.assertAlmostEqual(time.time() + 60, armed.due, delta=2)
        callable, timer = self.forked()[-1]  # the live timer fires
        await callable(self.performer, timer)
        await self.drain()
        delivery = self.kept.records[-1]
        self.assertEqual(change.id, delivery.caused_by)
        self.assertEqual(
            Schedule(
                "stop the sprinkler after its duration",
                "state.entering.delay.duration",
                "sprinkler",
            ),
            delivery.source,
        )
        self.assertEqual(
            ("Forced On", "Off"), (delivery.old_state, delivery.new_state)
        )

    async def test_a_cancelled_timer_is_in_the_change_that_cancelled_it(self):
        self.make([stop_after_duration()])
        await self.press(ForcedOn)
        await self.press(ForcedOff)
        self.assertEqual(
            [Cancelled("stop the sprinkler after its duration", "sprinkler")],
            self.kept.records[-1].cancelled,
        )


class TestOutcomes(Records_):
    async def deliver(self, events):
        trigger = home.scheduler.trigger.cron.Trigger("now", events, hour=21)
        await self.process.schedule(self.performer, trigger)
        await self.drain()
        return self.kept.records[-1]

    async def test_ignored(self):
        self.make([])
        record = await self.deliver([home.event.presence.Event.On])
        self.assertEqual(Outcome.IGNORED, record.events[0].outcome)
        self.assertFalse(record.changes)

    async def test_disabled(self):
        self.make([])
        self.appliance.disable(forced.On)
        record = await self.deliver([forced.On])
        self.assertEqual(Outcome.DISABLED, record.events[0].outcome)

    async def test_the_same_value_again(self):
        self.make([])
        record = await self.deliver([forced.On, forced.On])
        self.assertEqual(
            [Outcome.CHANGED, Outcome.UNCHANGED],
            [e.outcome for e in record.events],
        )


class TestAValueSensor(unittest.TestCase):
    def test_a_value_is_a_change(self):
        thermometer = home.appliance.sensor.thermometer.Appliance("t", [])
        old_state = thermometer.state
        _, new_state = thermometer.notify(21.5)
        record = Record.of(
            "1-0",
            0.0,
            thermometer,
            WebUI(),
            [21.5],
            old_state,
            new_state,
            None,
        )
        self.assertTrue(record.changes)
        self.assertEqual(
            ("0.0 centigrade", "21.5 centigrade"),
            (record.old_state, record.new_state),
        )
        self.assertEqual(
            [Event("builtins.float", "21.5", Outcome.STORED)], record.events
        )


class TestStreams(unittest.IsolatedAsyncioTestCase):
    def record(self, id, when, changes):
        return Record(
            id,
            when,
            "lamp",
            WebUI(),
            "Off",
            "On",
            [],
            changes,
            None,
            [],
            [],
            [],
        )

    async def test_old_records_are_trimmed(self):
        records = Records(Memory().client(), kept_for=60)
        now = time.time()
        old = int((now - 120) * 1000)
        await records.write(self.record("{}-0".format(old), now - 120, True))
        await records.write(
            self.record("{}-0".format(int(now * 1000)), now, True)
        )
        for stream in (DELIVERIES, CHANGES):
            self.assertEqual(
                1, len(await records.between(stream, now - 300, now + 1))
            )

    async def test_a_reader_resumes_from_its_last_id(self):
        memory = Memory()
        records = Records(memory.client(), kept_for=600)
        now = time.time()
        first = self.record("{}-0".format(int(now * 1000)), now, False)
        await records.write(first)
        # the reader saw the first record, then lost its connection
        reader = Records(memory.client(), kept_for=600)
        for i in (1, 2):
            await records.write(
                self.record("{}-0".format(int(now * 1000) + i), now, False)
            )
        missed = await reader.after(DELIVERIES, first.id, block=10)
        self.assertEqual(2, len(missed))

    async def test_a_reader_waits_for_the_next_record(self):
        memory = Memory()
        records = Records(memory.client(), kept_for=600)
        now = time.time()
        waiting = asyncio.create_task(
            Records(memory.client(), kept_for=600).after(
                DELIVERIES, "0-0", block=1000
            )
        )
        await asyncio.sleep(0.01)
        await records.write(
            self.record("{}-0".format(int(now * 1000)), now, False)
        )
        self.assertEqual(1, len(await waiting))

    async def test_a_failure_is_logged_not_raised(self):
        client = mock.AsyncMock()
        client.xadd.side_effect = ConnectionError("Redis is away")
        with self.assertLogs("home.redis.records", "WARNING"):
            await Records(client, kept_for=60).write(
                self.record("1-0", 0.0, True)
            )

    async def test_the_latest_records_newest_first(self):
        records = Records(Memory().client(), kept_for=600)
        now = time.time()
        for i in range(3):
            await records.write(
                self.record("{}-0".format(int(now * 1000) + i), now, False)
            )
        latest = await records.latest(DELIVERIES, 2)
        self.assertEqual(
            ["{}-0".format(int(now * 1000) + i) for i in (2, 1)],
            [r.id for r in latest],
        )

    async def test_an_unreadable_record_is_logged_and_skipped(self):
        memory = Memory()
        client = memory.client()
        now = time.time()
        records = Records(client, kept_for=600)
        await records.write(
            self.record("{}-0".format(int(now * 1000)), now, False)
        )
        await client.xadd(
            DELIVERIES,
            {"record": "{not json"},
            id="{}-1".format(int(now * 1000)),
            minid="0-0",
            approximate=True,
        )
        with self.assertLogs("home.redis.records", "ERROR"):
            found = await records.between(DELIVERIES, now - 1, now + 1)
        self.assertEqual(1, len(found))

    async def test_nothing_new_after_waiting(self):
        records = Records(Memory().client(), kept_for=600)
        self.assertEqual([], await records.after(DELIVERIES, "0-0", block=10))


class TestFailures(Records_):
    async def test_a_record_not_kept_doesnt_stop_the_delivery(self):
        self.make([])
        self.process._records = mock.AsyncMock()
        self.process._records.write.side_effect = ConnectionError("away")
        with self.assertLogs("home.process", "WARNING"):
            await self.press(ForcedOn)
        self.assertEqual("Forced On", self.appliance.state.VALUE)

    def test_a_trigger_failing_to_tell_isnt_matching(self):
        class Failing:
            def is_triggered(self, description):
                raise ValueError("no value in the description")

        performer = mock.Mock(triggers=[Failing()])
        self.assertEqual([], matching(performer, None))

    def test_a_trigger_without_a_name_is_named_by_its_type(self):
        class On:
            pass

        source = ProtocolTrigger.of(home.Performer("p", None, [], []), [On()])
        self.assertEqual("On", source.trigger)
