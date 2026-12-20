# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import asyncio
from unittest.mock import AsyncMock

import home
from home.tests.testcase import TestCase, Trigger


class TriggerForcedOff(Trigger):

    DEFAULT_EVENTS = [
        home.appliance.light.indoor.dimmerable.event.forced.Event.Off
    ]
    NAME = "Trigger forced off"

    def is_triggered(self, another_description):
        return True


class TriggerBroken(Trigger):
    """A trigger that can't make a new state from the description"""

    NAME = "Trigger broken"

    def is_triggered(self, another_description):
        return True

    def make_new_state_from(self, another_description, old_state):
        raise TypeError("no value in the description")


class Stub(home.MyHome):
    def _build_appliances(self):
        light = home.appliance.light.indoor.dimmerable.Appliance("light", [])
        light.notify(
            home.appliance.light.indoor.dimmerable.event.forced.Event.On
        )
        collection = home.appliance.Collection()
        collection["lights"] = set([light])
        return collection

    def _build_performers(self):
        appliance = self.appliances.find("light")
        return [
            home.Performer(
                appliance.name,
                appliance,
                [],
                [TriggerForcedOff(), TriggerBroken()],
            )
        ]

    def _build_group_of_performers(self):
        return {}

    def _build_scheduler_triggers(self):
        return []

    def _build_schedule_infos(self):
        return []


class TestPerformerUpdateByTriggerError(TestCase):
    def setUp(self):
        super().setUp()
        self.myhome = Stub()
        self.light = self.myhome.appliances.find("light")
        self.performer = self.myhome.performers[0]

    def test_a_failing_trigger_keeps_the_others_changes(self):
        old_state, new_state = self.performer.update_by(
            TriggerForcedOff.make_from(None)
        )

        self.assertEqual(old_state.VALUE, "Forced On")
        self.assertEqual(new_state.VALUE, "Off")
        self.assertEqual(self.light.state.VALUE, "Off")

    def test_the_change_is_saved_when_a_trigger_fails(self):
        self.make_process(self.myhome)
        self.myhome.schedule(None, self.process.schedule)
        saved = AsyncMock()
        self.process._redis_gateway.on_appliance_updated_by_process = saved

        asyncio.run(
            self.process._update_performers_by_protocol_trigger(
                None, TriggerForcedOff.make_from(None)
            )
        )

        saved.assert_awaited_once()
        _, old_state, new_state = saved.await_args.args
        self.assertEqual(old_state.VALUE, "Forced On")
        self.assertEqual(new_state.VALUE, "Off")
