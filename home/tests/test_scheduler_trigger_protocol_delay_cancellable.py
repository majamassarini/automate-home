# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import asyncio
import unittest

import home
from home.tests.testcase import Command, TestCase, Trigger

TIMEOUT = 0.5


class SensorOn(Trigger):
    NAME = "motion sensor sends on"

    def is_triggered(self, another_description):
        return isinstance(another_description, SensorOn)


class SensorOff(Trigger):
    NAME = "motion sensor sends off"

    def is_triggered(self, another_description):
        return isinstance(another_description, SensorOff)


class CommandLight(Command):
    NAME = "command for the zone light"


class Stub(home.MyHome):
    """
    A zone light switched by a motion sensor: *on* notifies
    ``presence.Event.On`` at once, *off* notifies ``presence.Event.Off``
    after ``TIMEOUT`` seconds, through the given delay trigger builder.
    """

    def __init__(self, delay_trigger_builder):
        self._delay_trigger_builder = delay_trigger_builder
        super(Stub, self).__init__()

    def _build_appliances(self):
        light = home.appliance.light.zone.Appliance("light", [])
        light.notify(home.event.sun.brightness.Event.DeepDark)
        collection = home.appliance.Collection()
        collection["lights"] = set([light])
        collection["sensors"] = set(
            [home.appliance.sensor.motion.Appliance("sensor", [])]
        )
        return collection

    def _build_performers(self):
        light = self.appliances.find("light")
        sensor = self.appliances.find("sensor")
        return [
            home.Performer("light", light, [CommandLight()], []),
            home.Performer("sensor on", sensor, [], [SensorOn()]),
            home.Performer("sensor off", sensor, [], [SensorOff()]),
        ]

    def _build_group_of_performers(self):
        return {
            performer.name: home.Performers([performer])
            for performer in self._performers
        }

    def _build_scheduler_triggers(self):
        presence_on = home.builder.scheduler.trigger.protocol.Builder()._run(
            {
                "name": "presence on",
                "notify more events": [home.event.presence.Event.On],
                "when triggered performers": "sensor on",
            },
            self._group_of_performers,
        )
        presence_off = self._delay_trigger_builder._run(
            {
                "name": "presence off",
                "notify events": [home.event.presence.Event.Off],
                "when triggered performers": "sensor off",
                "and timeout expires": TIMEOUT,
                "unless before triggered performers": "sensor on",
            },
            self._group_of_performers,
        )
        return presence_on + presence_off

    def _build_schedule_infos(self):
        light = self.find_group_of_performers("light")
        return [
            (light, self.find_scheduler_triggers("presence on")),
            (light, self.find_scheduler_triggers("presence off")),
        ]


class TestPresenceBackBeforeTheDelayedOff(TestCase):
    """
    The sensor sends *on*, *off* and, before the delayed *off* expires,
    *on* again: someone is still there.
    """

    def _run_sensor(self, delay_trigger_builder):
        tc = self
        tc.myhome = Stub(delay_trigger_builder)
        tc.make_process(tc.myhome)
        light = tc.myhome.appliances.find("light")
        states = []

        class Test(unittest.IsolatedAsyncioTestCase):
            async def asyncSetUp(self):
                tc.create_tasks(asyncio.get_event_loop(), tc.myhome)

            async def asyncTearDown(self):
                tc.scheduler.shutdown()

            async def _send(self, trigger):
                await tc.process.protocol_triggers.on_event(
                    tc.scheduler, trigger
                )
                await asyncio.sleep(0.1)

            async def test_sensor(self):
                await self._send(SensorOn())
                states.append(light.state.compute())
                await self._send(SensorOff())
                await self._send(SensorOn())
                await asyncio.sleep(TIMEOUT * 2)
                states.append(light.state.compute())

        result = Test("test_sensor").run()
        tc.assertTrue(result.wasSuccessful(), result.errors)
        return states

    def test_cancellable_delay_keeps_the_light_on(self):
        states = self._run_sensor(
            home.builder.scheduler.trigger.protocol.delay.cancellable.Builder()
        )
        self.assertEqual(states, ["On", "On"])

    def test_plain_delay_turns_the_light_off(self):
        """The bug the cancellable delay fixes."""
        states = self._run_sensor(
            home.builder.scheduler.trigger.protocol.delay.own_events.Builder()
        )
        self.assertEqual(states, ["On", "Off"])


if __name__ == "__main__":
    unittest.main()
