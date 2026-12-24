# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""A delayed reaction to a state belongs to the visit of that state: when
the appliance leaves the state before the timeout, the pending timer is
cancelled (majamassarini/homino#194)."""

import asyncio
import logging
import unittest
from unittest import mock

import home
import home.record
import home.redis.records
from home.tests.testcase import Command, TestCase, Trigger

sprinkler = home.appliance.sprinkler
forced = sprinkler.event.forced.Event


class ForcedOn(Trigger):
    DEFAULT_EVENTS = [forced.On]
    NAME = "forced on of the sprinkler"

    def is_triggered(self, another_description):
        return another_description.name == self.name


class ForcedOff(Trigger):
    DEFAULT_EVENTS = [forced.Off]
    NAME = "forced off of the sprinkler"

    def is_triggered(self, another_description):
        return another_description.name == self.name


class ForcedPartiallyOn(Trigger):
    DEFAULT_EVENTS = [forced.PartiallyOn]
    NAME = "forced partially on of the sprinkler"

    def is_triggered(self, another_description):
        return another_description.name == self.name


class Home(home.MyHome):
    """A sprinkler that a delayed state trigger stops after its duration,
    and any other state triggers the test gives."""

    def __init__(self, duration, scheduler_triggers):
        self._duration = duration
        self._given = scheduler_triggers
        super(Home, self).__init__()

    def _build_appliances(self):
        appliance = sprinkler.Appliance("sprinkler", [])
        appliance.notify(sprinkler.event.duration.Event(self._duration))
        collection = home.appliance.Collection()
        collection["sprinklers"] = set([appliance])
        return collection

    def _build_performers(self):
        appliance = self.appliances.find("sprinkler")
        return [
            home.Performer(
                "sprinkler",
                appliance,
                [Command()],
                [ForcedOn(), ForcedOff(), ForcedPartiallyOn()],
            )
        ]

    def _build_group_of_performers(self):
        return {"sprinklers": [self._performers[0]]}

    def _build_scheduler_triggers(self):
        return list(self._given)

    def _build_schedule_infos(self):
        return [
            (self.find_group_of_performers("sprinklers"), [trigger])
            for trigger in self._given
        ]


def stop_after_duration():
    return home.scheduler.trigger.state.entering.delay.duration.Trigger(
        name="stop the sprinkler after its duration",
        events=[forced.Not],
        state="Forced On",
    )


class TestAPartialRunIsntCutShort(TestCase):
    """The sprinkler case of the issue: a forced run, stopped by hand, then
    a forced partial run. The timer of the first run used to stop the
    second one, in a state it wasn't started for. (Forcing on again was
    already fine: forking the same trigger again disables its old timer.)"""

    def test_the_first_runs_timer_is_cancelled(tc):
        tc.myhome = Home(1.5, [stop_after_duration()])
        tc.make_process(tc.myhome)
        states = {}

        class Test(unittest.IsolatedAsyncioTestCase):
            async def asyncSetUp(self):
                tc.create_tasks(asyncio.get_running_loop(), tc.myhome)

            async def asyncTearDown(self):
                tc.scheduler.shutdown()

            async def press(self, trigger):
                await tc.process._update_performers_by_protocol_trigger(
                    tc.scheduler, trigger.make_from(None)
                )

            def state(self):
                return tc.myhome.appliances.find("sprinkler").state.VALUE

            async def test_it(self):
                await asyncio.sleep(0.1)
                await self.press(ForcedOn)  # its timer expires at 1.6 s
                await asyncio.sleep(0.4)
                await self.press(ForcedOff)
                await asyncio.sleep(0.4)
                await self.press(ForcedPartiallyOn)
                states["partial run"] = self.state()
                await asyncio.sleep(1.1)  # 2.0 s: past the first timer
                states["after the first run's timeout"] = self.state()

        result = Test("test_it").run()
        tc.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        tc.assertEqual("Forced Partially On", states["partial run"])
        tc.assertEqual(
            "Forced Partially On", states["after the first run's timeout"]
        )


class TestCancellation(unittest.IsolatedAsyncioTestCase):
    """What each delayed state trigger does on each state change, through
    Process, without waiting for the timers."""

    def make(self, trigger):
        self.myhome = Home(60, [trigger])
        self.process = home.Process(
            self.myhome, mock.AsyncMock(), home.redis.records.Nowhere()
        )
        self.process._queue = asyncio.Queue()
        self.scheduler = mock.MagicMock()
        self.myhome.schedule(self.scheduler, self.process.schedule)
        self.appliance = self.myhome.appliances.find("sprinkler")

    async def notify(self, event):
        old_state, new_state = self.appliance.notify(event)
        await self.process._schedule_by_appliance_state(
            self.scheduler,
            self.appliance,
            old_state,
            new_state,
            home.record.Record.of(
                "1-0",
                0.0,
                self.appliance,
                home.record.WebUI(),
                [event],
                old_state,
                new_state,
                None,
            ),
        )

    def timers(self):
        """The timers forked so far, oldest first."""
        return [
            c.kwargs["args"][1]
            for c in self.scheduler.add_job.mock_calls
            if isinstance(
                c.kwargs["args"][1],
                home.scheduler.trigger.date.resettable.Trigger,
            )
        ]

    async def test_an_entering_delay_is_cancelled_on_leaving(self):
        self.make(stop_after_duration())
        await self.notify(forced.On)
        (timer,) = self.timers()
        with self.assertLogs("home.process", logging.INFO) as logs:
            await self.notify(forced.Off)
        self.assertFalse(timer.is_enabled)
        self.assertIn(
            'cancelled "stop the sprinkler after its duration" for'
            " sprinkler: sprinkler went from Forced On to Off",
            "\n".join(logs.output),
        )

    async def test_an_entering_delay_is_kept_while_staying(self):
        self.make(stop_after_duration())
        await self.notify(forced.On)
        await self.notify(sprinkler.event.duration.Event(30))
        (timer,) = self.timers()
        self.assertTrue(timer.is_enabled)

    async def test_an_exiting_delay_is_cancelled_on_entering_again(self):
        self.make(
            home.scheduler.trigger.state.exiting.delay.Trigger(
                "after a forced run", [forced.Off], "Forced On", 60
            )
        )
        await self.notify(forced.On)
        await self.notify(forced.Off)
        (timer,) = self.timers()
        await self.notify(forced.On)
        self.assertFalse(timer.is_enabled)

    async def test_re_enabling_events_is_never_cancelled(self):
        self.make(
            home.scheduler.trigger.state.entering.delay.enable_events.Trigger(
                "re-enable forced off", [forced.Off], "Forced On", 60
            )
        )
        await self.notify(forced.On)
        (timer,) = self.timers()
        await self.notify(forced.Off)
        self.assertTrue(timer.is_enabled)

    async def test_a_timer_that_fired_isnt_reported(self):
        self.make(stop_after_duration())
        await self.notify(forced.On)
        (timer,) = self.timers()
        timer.disable()  # as superseded, or after firing
        with self.assertNoLogs("home.process", logging.INFO):
            await self.notify(forced.Off)


class TestDeliveries(unittest.TestCase):
    """homectl says when a pending delivery is cancelled."""

    def test_when_each_delay_is_cancelled(self):
        When = home.scheduler.delivery.When
        state = home.scheduler.trigger.state
        expected = {
            state.entering.delay.Trigger("a", [1], "On", 5): When.EXITING,
            stop_after_duration(): When.EXITING,
            state.exiting.delay.Trigger("b", [1], "On", 5): When.ENTERING,
            state.entering.delay.enable_events.Trigger(
                "c", [1], "On", 5
            ): None,
        }
        for trigger, cancelled_when in expected.items():
            (delivery,) = trigger.deliveries()
            self.assertIs(cancelled_when, delivery.cancelled_when, trigger)
