# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What the parts of home.process do when something fails, the protocol
schedules, and how Process wires the event loop."""

import asyncio
import copy
import unittest
from unittest import mock

import home
from home.process import Process
from home.process.changes import Changes
from home.process.deliveries import Deliveries, Origin
from home.process.protocol import ProtocolTriggers
from home.process.recorder import Recorder
from home.process.scheduler import SchedulerTriggers
from home.process.steps import Steps
from home.process.web_ui import WebUI
from home.process.writers import Writers
from home.redis.records import Nowhere

forced = home.appliance.sprinkler.event.forced.Event


class Failing(object):
    """A command failing to make its messages."""

    label = "failing"

    def make_msgs_from(self, old_state, new_state):
        raise ValueError("no message")


def a_protocol_schedule(is_triggered):
    """A protocol scheduler trigger, triggered as is_triggered says."""
    trigger = mock.Mock(type=home.scheduler.trigger.protocol.Trigger.type)
    trigger.is_triggered.side_effect = is_triggered
    trigger.name = "protocol schedule"
    trigger.events = [forced.On]
    return trigger


class TestProtocolTriggers(unittest.IsolatedAsyncioTestCase):
    def make(self, my_home):
        my_home.by_role.return_value = False  # no roles: as before
        self.deliveries = Deliveries()
        self.protocol_triggers = ProtocolTriggers(
            my_home,
            self.deliveries,
            mock.AsyncMock(),
            Recorder(Nowhere()),
            mock.AsyncMock(),
            Writers(),
        )

    async def test_a_protocol_schedule_matching_is_queued(self):
        def fails(trigger):
            raise ValueError("no value in the description")

        failing = a_protocol_schedule(fails)
        matching = a_protocol_schedule(lambda trigger: True)
        cron = mock.Mock(type="cron")
        my_home = mock.Mock(scheduler_triggers=[cron, failing, matching])
        my_home.find_performers_by_scheduler_trigger.return_value = [
            "performer"
        ]
        self.make(my_home)

        await self.protocol_triggers.schedule("a message")

        performer, trigger, events, origin = await self.deliveries.next()
        self.assertEqual(("performer", matching), (performer, trigger))
        self.assertEqual(Origin(matching, None), origin)
        my_home.find_performers_by_scheduler_trigger.assert_called_once_with(
            matching
        )

    async def test_a_message_changing_nothing_is_not_recorded(self):
        performer = mock.Mock(triggers=[])
        performer.update_by.return_value = (None, None)
        my_home = mock.Mock()
        my_home.find_performers_by_trigger.return_value = [performer]
        self.make(my_home)

        await self.protocol_triggers.update(None, "a message")

        performer.execute.assert_not_called()

    async def test_a_performer_failing_is_logged(self):
        performer = mock.Mock(triggers=[])
        performer.update_by.side_effect = ValueError("broken")
        my_home = mock.Mock()
        my_home.find_performers_by_trigger.return_value = [performer]
        self.make(my_home)

        with self.assertLogs("home.process.protocol", "ERROR"):
            await self.protocol_triggers.update(None, "a message")


class TestSchedulerTriggers(unittest.IsolatedAsyncioTestCase):
    def make(self, reactions):
        self.scheduler_triggers = SchedulerTriggers(
            Deliveries(),
            reactions,
            Recorder(Nowhere()),
            mock.AsyncMock(),
            Writers(),
            Changes(),
            Steps(mock.Mock(by_role=mock.Mock(return_value=False))),
        )

    async def test_a_delivery_failing_is_logged_and_the_trigger_forked(self):
        reactions = mock.AsyncMock()
        reactions.fork = mock.Mock(return_value=[])
        self.make(reactions)
        performer = mock.Mock()
        performer.notify.side_effect = ValueError("broken")
        trigger = mock.Mock(is_enabled=True, events=[forced.On])

        with self.assertLogs("home.process.scheduler", "ERROR"):
            await self.scheduler_triggers.deliver(
                None,
                performer,
                trigger,
                trigger.events,
                Origin(trigger, "1-0"),
            )

        reactions.fork.assert_called_once_with(
            None, trigger, performer, Origin(trigger, "1-0")
        )

    async def test_a_fork_failing_is_logged(self):
        reactions = mock.AsyncMock()
        reactions.fork = mock.Mock(side_effect=ValueError("broken"))
        self.make(reactions)
        trigger = mock.Mock(is_enabled=True, events=[])

        with self.assertLogs("home.process.scheduler", "ERROR"):
            await self.scheduler_triggers.deliver(
                None, mock.Mock(), trigger, [], Origin(trigger, None)
            )


class TestWebUI(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sprinkler = home.appliance.sprinkler.Appliance("sprinkler", [])
        self.performer = home.Performer(
            "sprinkler commands", self.sprinkler, [Failing()], []
        )
        my_home = mock.Mock(performers=[self.performer])
        my_home.appliances.find.return_value = self.sprinkler
        my_home.by_role.return_value = False  # no roles: as before
        self.web_ui = WebUI(
            my_home,
            mock.AsyncMock(),
            Recorder(Nowhere()),
            Writers(),
            mock.AsyncMock(),
        )

    async def test_a_performer_failing_is_logged(self):
        snapshot = copy.deepcopy(self.sprinkler)
        snapshot.notify(forced.On)

        with self.assertLogs("home.process.web_ui", "ERROR"):
            await self.web_ui.on_appliance_updated(None, snapshot)

        self.assertEqual("Forced On", self.sprinkler.state.VALUE)

    async def test_a_performer_run_by_another_node_failing_is_logged(self):
        old_state, new_state = self.sprinkler.notify(forced.On)

        with self.assertLogs("home.process.web_ui", "ERROR"):
            await self.web_ui.on_performer_updated(
                self.performer, old_state, new_state
            )


class TestProcess(unittest.TestCase):
    def setUp(self):
        self.redis_gateway = mock.MagicMock()
        self.redis_gateway.connect = mock.AsyncMock()
        self.redis_gateway.disconnect = mock.AsyncMock()
        self.my_home = mock.Mock()
        self.process = Process(self.my_home, self.redis_gateway, Nowhere())
        self.gateway = mock.MagicMock(PROTOCOL="knx", WRITER_TIMEOUT=1.0)
        self.gateway.disconnect = mock.AsyncMock()
        self.process.add(self.gateway)

    def loop(self):
        """A loop running nothing: each coroutine given to it is closed."""

        def close(coroutine, name=None):
            coroutine.close()

        loop = mock.MagicMock()
        loop.create_task.side_effect = close
        loop.run_until_complete.side_effect = close
        return loop

    def test_disconnecting_disconnects_every_gateway(self):
        asyncio.run(self.process.disconnect())

        self.redis_gateway.disconnect.assert_awaited_once()
        self.gateway.disconnect.assert_awaited_once()

    def test_the_monitor_logs_the_tasks(self):
        async def stop(seconds):
            raise asyncio.CancelledError()

        with mock.patch("home.process.asyncio.sleep", stop):
            with self.assertLogs("home.process", "DEBUG"):
                with self.assertRaises(asyncio.CancelledError):
                    asyncio.run(self.process.monitor())

    def test_running_routes_each_source_to_its_part(self):
        loop = self.loop()
        loop.run_forever.side_effect = KeyboardInterrupt()
        scheduler = mock.Mock()

        with mock.patch(
            "home.process.asyncio.get_event_loop", return_value=loop
        ):
            with self.assertLogs("home.process", "ERROR"):
                self.process.run(scheduler)

        loop.call_soon.assert_called_once_with(scheduler.start)
        loop.close.assert_called()
        (callbacks,) = self.gateway.run.call_args.args
        _, on_appliance, on_performer = (
            self.redis_gateway.create_tasks.call_args.args
        )
        self.assertEqual(
            self.process.web_ui.on_performer_updated, on_performer
        )
        with mock.patch.object(
            self.process.protocol_triggers, "on_event", mock.Mock()
        ) as on_event:
            callbacks[0]("a message")
        on_event.assert_called_once_with(scheduler, "a message")
        with mock.patch.object(
            self.process.web_ui, "on_appliance_updated", mock.Mock()
        ) as on_appliance_updated:
            on_appliance("an appliance")
        on_appliance_updated.assert_called_once_with(scheduler, "an appliance")

    def test_running_until_the_loop_stops_disconnects(self):
        loop = self.loop()

        with mock.patch(
            "home.process.asyncio.get_event_loop", return_value=loop
        ):
            self.process.run(mock.Mock())

        loop.run_forever.assert_called_once()
        loop.close.assert_called_once()
