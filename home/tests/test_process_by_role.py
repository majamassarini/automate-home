# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
An appliance whose performers have roles (homino#91): however it changes,
a schedule, a button or the web UI, its main performer sends the change,
once.
"""

import copy
import unittest
from unittest import mock

from apscheduler.schedulers.asyncio import AsyncIOScheduler

import home
from home.process.changes import Changes
from home.process.deliveries import Deliveries, Origin
from home.process.protocol import ProtocolTriggers
from home.process.recorder import Recorder
from home.process.scheduler import SchedulerTriggers
from home.process.state import StateReactions
from home.process.steps import Steps
from home.process.web_ui import WebUI
from home.process.writers import Writers
from home.redis.gateway.client.appliance import NOTIFY
from home.redis.records import Nowhere

forced = home.appliance.light.event.forced.Event
COURTESY = home.event.courtesy.Event.On


class Message(home.protocol.Description):
    """A bus message: an address, and what was written to it."""

    PROTOCOL = "test"

    def __init__(self, address, value):
        self.address = address
        self.value = value

    def __eq__(self, other):
        return (
            getattr(other, "PROTOCOL", None) == self.PROTOCOL
            and getattr(other, "address", None) == self.address
        )

    def __hash__(self):
        return hash((self.PROTOCOL, self.address))


class Switch(Message, home.protocol.Trigger):
    """A wall switch: on forces the light on, off forces it off."""

    def __init__(self, address):
        Message.__init__(self, address, None)
        self._events = []
        self.label = "switch " + address

    def is_triggered(self, description):
        return Message.__eq__(self, description)

    def make_new_state_from(self, description, old_state):
        new_state = copy.deepcopy(old_state)
        event = forced.On if description.value == "on" else forced.Off
        return new_state.next(event)


class Silent(Switch):
    """A button whose message changes nothing in the light."""

    def make_new_state_from(self, description, old_state):
        return copy.deepcopy(old_state)


class Relay(Message, home.protocol.Command):
    """A relay: sends on or off when the light turns on or off."""

    def __init__(self, address):
        Message.__init__(self, address, None)
        self.label = "relay " + address

    def execute(self):
        """Not used: the tests keep the messages, and send nothing."""

    def make_msgs_from(self, old_state, new_state):
        if old_state.is_on == new_state.is_on:
            return []
        return [
            "{} {}".format(self.address, "on" if new_state.is_on else "off")
        ]


class Chime(Message, home.protocol.Command):
    """Sends a chime whenever it is run."""

    def __init__(self, address):
        Message.__init__(self, address, None)
        self.label = "chime " + address

    def execute(self):
        """Not used: the tests keep the messages, and send nothing."""

    def make_msgs_from(self, old_state, new_state):
        return ["{} chime".format(self.address)]


class Hall(home.MyHome):
    """
    A hall light: its main performer drives two relays, one on the wall
    switch's address; an input for the wall switch; an action chiming when
    its bell button is pressed, or when the schedule "ding" fires; and the
    schedule "night" reaching the light through a group both its main
    performer and its input are in.
    """

    def __init__(self, performers):
        self._roles = performers
        super().__init__()

    def _build_appliances(self):
        self.light = home.appliance.light.Appliance("hall light", [])
        collection = home.appliance.Collection()
        collection["Lights"] = [self.light]
        return collection

    def _build_performers(self):
        main, button, action = self._roles
        return [
            main(
                "hall light", self.light, [Relay("1/1/1"), Relay("1/1/2")], []
            ),
            button("hall switch", self.light, [], [Switch("1/1/1")]),
            action(
                "hall bell", self.light, [Chime("9/9/9")], [Silent("1/1/9")]
            ),
        ]

    def _build_group_of_performers(self):
        main, switch, _ = self.performers
        return {"lights": [main, switch]}

    def _build_scheduler_triggers(self):
        self.night = home.scheduler.trigger.cron.Trigger(
            "night", [forced.Off], hour=23
        )
        self.ding = home.scheduler.trigger.cron.Trigger(
            "ding", [forced.Off], hour=12
        )
        return [self.night, self.ding]

    def _build_schedule_infos(self):
        main, switch, bell = self.performers
        return [
            (home.Performers([main, switch]), [self.night]),
            (home.Performers([bell]), [self.ding]),
        ]


class Sends(Message, home.protocol.Trigger):
    """A scene's trigger: the message at its address sends its event."""

    def __init__(self, address, event):
        Message.__init__(self, address, None)
        self._events = [event]
        self.label = "scene " + address

    def is_triggered(self, description):
        return Message.__eq__(self, description)

    def make_new_state_from(self, description, old_state):
        return copy.deepcopy(old_state).next(self._events[0])


class Dimmer(Message, home.protocol.Command):
    """A dimmer: sends on or off and the brightness, on every change."""

    def __init__(self, address):
        Message.__init__(self, address, None)
        self.label = "dimmer " + address

    def execute(self):
        """Not used: the tests keep the messages, and send nothing."""

    def make_msgs_from(self, old_state, new_state):
        return [
            "{} {} at {}".format(
                self.address,
                "on" if new_state.is_on else "off",
                new_state.brightness,
            )
        ]


class Kept:
    """Keeps the records."""

    def __init__(self):
        self.records = []

    async def write(self, record):
        self.records.append(record)


class Stage(home.MyHome):
    """
    A dimmable stage light and a scene, one message at 5/5/5, reaching two
    of its input performers, one forcing it on, the other setting its
    brightness to 30, and an action chiming at 9/9/9 (the bath show of
    homino#91: forced Show, then the hue).

    >>> [p.name for p in Stage().scene]
    ['scene forced on', 'scene brightness', 'scene bell']
    """

    def __init__(self):
        super().__init__()
        self.schedule(AsyncIOScheduler(), Deliveries().schedule)

    def _build_appliances(self):
        self.light = home.appliance.light.indoor.dimmerable.Appliance(
            "stage light", []
        )
        collection = home.appliance.Collection()
        collection["Lights"] = [self.light]
        return collection

    def _build_performers(self):
        brightness = home.appliance.light.event.brightness.Event(30)
        on = home.appliance.light.indoor.dimmerable.event.forced.Event.On
        return [
            home.performer.Main(
                "stage light", self.light, [Dimmer("2/2/2")], []
            ),
            home.performer.Input(
                "scene forced on", self.light, [], [Sends("5/5/5", on)]
            ),
            home.performer.Input(
                "scene brightness",
                self.light,
                [],
                [Sends("5/5/5", brightness)],
            ),
            home.performer.Action(
                "scene bell", self.light, [Chime("9/9/9")], [Silent("5/5/5")]
            ),
        ]

    def _build_group_of_performers(self):
        return {}

    def _build_scheduler_triggers(self):
        return []

    def _build_schedule_infos(self):
        return []

    @property
    def scene(self):
        """The performers listening to the scene, in trigger order."""
        return self.find_performers_by_trigger(Message("5/5/5", "on"))

    def protocol_triggers(self, kept):
        """
        The brain's bus path for the stage, keeping its records in kept and
        sending nothing.

        :param kept: where the records go
        """
        return ProtocolTriggers(
            self,
            Deliveries(),
            mock.AsyncMock(),
            Recorder(kept),
            mock.AsyncMock(),
            Writers(),
        )


ROLES = (home.performer.Main, home.performer.Input, home.performer.Action)
NO_ROLES = (home.Performer, home.Performer, home.Performer)


class Bus:
    """Keeps what each performer sends."""

    WRITER_TIMEOUT = 1.0

    def __init__(self):
        self.sent = []

    async def writer(self, msgs, performer):
        self.sent.append((performer.name, list(msgs)))


class Published:
    """
    The Redis gateway of :class:`Wired`: keeps the state of each appliance
    the brain publishes.

    >>> import asyncio
    >>> published = Published()
    >>> asyncio.run(published.notify(Hall(ROLES).light))
    >>> published.states
    ['Off']
    """

    def __init__(self):
        self.states = []

    async def save(self, appliance):
        pass

    async def notify(self, appliance):
        self.states.append(appliance.state.VALUE)


class Wired:
    """
    The hall, with the process's three paths (schedules, bus messages,
    the web UI) and a bus keeping what is sent.

    >>> wired = Wired(ROLES)
    >>> [p.name for p in wired.hall.performers]
    ['hall light', 'hall switch', 'hall bell']
    """

    #: the home it wires
    HALL = Hall

    def __init__(self, roles):
        """
        :param roles: the classes of the hall's main performer, switch and
            bell, in this order
        """
        self.hall = self.HALL(roles)
        self.scheduler = AsyncIOScheduler()
        deliveries = Deliveries()
        self.hall.schedule(self.scheduler, deliveries.schedule)
        self.bus = Bus()
        writers = Writers()
        writers.add(self.bus)
        reactions = StateReactions(self.hall, deliveries, Changes())
        recorder = Recorder(Nowhere())
        self.scheduler_triggers = SchedulerTriggers(
            deliveries,
            reactions,
            recorder,
            mock.AsyncMock(),
            writers,
            Changes(),
            Steps(self.hall),
        )
        self.protocol_triggers = ProtocolTriggers(
            self.hall,
            deliveries,
            reactions,
            recorder,
            mock.AsyncMock(),
            writers,
        )
        self.redis = Published()
        self.web_ui = WebUI(
            self.hall, reactions, recorder, writers, self.redis
        )
        self.main, self.switch, self.bell = self.hall.performers

    async def deliver(self, performer, trigger):
        """
        Deliver the trigger's events to performer, as a schedule does.

        >>> import asyncio
        >>> wired = Wired(ROLES)
        >>> _ = asyncio.run(wired.deliver(wired.main, cron("on", [forced.On])))
        >>> wired.bus.sent
        [('hall light', ['1/1/1 on', '1/1/2 on'])]
        """
        return await self.scheduler_triggers.deliver(
            self.scheduler,
            performer,
            trigger,
            trigger.events,
            Origin(trigger, None),
        )

    async def press(self, address, value):
        """
        A message from the bus, written to address.

        >>> import asyncio
        >>> wired = Wired(ROLES)
        >>> asyncio.run(wired.press("1/1/1", "on"))
        >>> wired.bus.sent
        [('hall light', ['1/1/2 on'])]
        """
        await self.protocol_triggers.update(
            self.scheduler, Message(address, value)
        )

    async def set_from_ui(self, event):
        """
        The web UI publishing the hall light with event.

        >>> import asyncio
        >>> wired = Wired(ROLES)
        >>> asyncio.run(wired.set_from_ui(forced.On))
        >>> wired.bus.sent
        [('hall light', ['1/1/1 on', '1/1/2 on'])]
        """
        snapshot = copy.deepcopy(self.hall.light)
        snapshot.notify(event)
        await self.web_ui.on_appliance_updated(self.scheduler, snapshot)


def cron(name, events):
    """
    A cron scheduler trigger with events, for the examples.

    >>> cron("on", [forced.On]).events
    [<Event.On: 'On'>]
    """
    return home.scheduler.trigger.cron.Trigger(name, events, hour=1)


class ByRole(unittest.IsolatedAsyncioTestCase):
    ROLES = ROLES

    def setUp(self):
        self.wired = Wired(self.ROLES)
        self.hall = self.wired.hall
        self.scheduler = self.wired.scheduler
        self.bus = self.wired.bus
        self.web_ui = self.wired.web_ui
        self.main, self.switch, self.bell = self.hall.performers

    async def deliver(self, performer, trigger):
        await self.wired.deliver(performer, trigger)

    async def press(self, address, value):
        await self.wired.press(address, value)


class TestSchedules(ByRole):
    def test_a_schedule_reaches_the_appliance_once(self):
        self.assertEqual(
            ["hall light"],
            [
                p.name
                for p in self.hall.find_performers_by_scheduler_trigger(
                    self.hall.night
                )
            ],
        )

    async def test_the_main_performer_sends_each_events_change(self):
        both = home.scheduler.trigger.cron.Trigger(
            "both", [forced.On, forced.Off], hour=1
        )
        await self.deliver(self.main, both)
        self.assertEqual(
            [
                ("hall light", ["1/1/1 on", "1/1/2 on"]),
                ("hall light", ["1/1/1 off", "1/1/2 off"]),
            ],
            self.bus.sent,
        )

    async def test_no_change_sends_nothing(self):
        await self.deliver(self.main, self.hall.night)
        self.assertEqual([], self.bus.sent)

    async def test_an_action_sends_for_its_schedule_then_the_main_performer(
        self,
    ):
        await self.press("1/1/1", "on")
        self.bus.sent.clear()
        await self.deliver(self.bell, self.hall.ding)
        self.assertEqual(
            [
                ("hall bell", ["9/9/9 chime"]),
                ("hall light", ["1/1/1 off", "1/1/2 off"]),
            ],
            self.bus.sent,
        )


class TestMessages(ByRole):
    async def test_a_button_changes_it_and_the_main_performer_sends_no_echo(
        self,
    ):
        await self.press("1/1/1", "on")
        self.assertEqual("Forced On", self.hall.light.state.VALUE)
        self.assertEqual([("hall light", ["1/1/2 on"])], self.bus.sent)

    async def test_an_actions_button_sends_its_commands(self):
        await self.press("1/1/9", "on")
        self.assertEqual([("hall bell", ["9/9/9 chime"])], self.bus.sent)


class TestWebUI(ByRole):
    async def test_the_main_performer_sends_the_change_and_no_action_runs(
        self,
    ):
        snapshot = copy.deepcopy(self.hall.light)
        snapshot.notify(forced.On)
        await self.web_ui.on_appliance_updated(self.scheduler, snapshot)
        self.assertEqual(
            [("hall light", ["1/1/1 on", "1/1/2 on"])], self.bus.sent
        )

    async def test_no_change_sends_nothing(self):
        snapshot = copy.deepcopy(self.hall.light)
        await self.web_ui.on_appliance_updated(self.scheduler, snapshot)
        self.assertEqual([], self.bus.sent)

    async def test_the_changes_asked_each_send_and_publish_once(self):
        await self.web_ui.on_changes(
            self.scheduler,
            self.hall.light,
            [[NOTIFY, forced.On], [NOTIFY, forced.Off]],
        )
        self.assertEqual(
            [
                ("hall light", ["1/1/1 on", "1/1/2 on"]),
                ("hall light", ["1/1/1 off", "1/1/2 off"]),
            ],
            self.bus.sent,
        )
        self.assertEqual(["Off"], self.wired.redis.states)

    async def test_a_failing_send_is_logged_and_still_published(self):
        with mock.patch.object(
            self.wired.web_ui._writers, "send", side_effect=OSError("down")
        ):
            with self.assertLogs("home.process.web_ui", "ERROR"):
                await self.web_ui.on_changes(
                    self.scheduler, self.hall.light, [[NOTIFY, forced.On]]
                )
        self.assertEqual(["Forced On"], self.wired.redis.states)


class EnablingHall(Hall):
    """The hall, with its main performer enabling the courtesy events again
    when the light enters Forced On (homino#174)."""

    def _build_scheduler_triggers(self):
        self.listen_again = (
            home.scheduler.trigger.state.entering.enable_events.Trigger(
                "listen again", [COURTESY], "Forced On"
            )
        )
        return super()._build_scheduler_triggers() + [self.listen_again]

    def _build_schedule_infos(self):
        main, _, _ = self.performers
        return super()._build_schedule_infos() + [
            (home.Performers([main]), [self.listen_again])
        ]


class EnablingWired(Wired):
    """
    The enabling hall, wired.

    >>> EnablingWired(ROLES).hall.listen_again.name
    'listen again'
    """

    HALL = EnablingHall


class TestEnablingOnEntering(ByRole):
    async def test_a_delivered_trigger_enables_its_events(self):
        self.hall.light.disable(forced.Off)
        enable = home.scheduler.trigger.state.entering.enable_events.Trigger(
            "listen again", [forced.Off], "Off"
        )
        await self.deliver(self.main, enable)
        self.assertTrue(self.hall.light.is_enabled(forced.Off))
        self.assertEqual([], self.bus.sent)

    async def test_entering_the_state_enables_them(self):
        wired = EnablingWired(ROLES)
        light = wired.hall.light
        light.disable(COURTESY)
        await wired.press("1/1/1", "on")
        self.assertEqual("Forced On", light.state.VALUE)
        self.assertTrue(light.is_enabled(COURTESY))


class TestWithoutRoles(ByRole):
    """Performers without a role: the appliance runs as before."""

    ROLES = NO_ROLES

    def test_a_schedule_reaches_each_performer(self):
        self.assertEqual(
            ["hall light", "hall switch"],
            [
                p.name
                for p in self.hall.find_performers_by_scheduler_trigger(
                    self.hall.night
                )
            ],
        )

    async def test_a_button_sends_only_its_own_performers_commands(self):
        await self.press("1/1/1", "on")
        self.assertEqual("Forced On", self.hall.light.state.VALUE)
        self.assertEqual([], self.bus.sent)


class TestOneMessageOneDelivery(unittest.IsolatedAsyncioTestCase):
    """A scene reaching several performers of the stage light."""

    async def asyncSetUp(self):
        self.stage = Stage()
        self.kept = Kept()
        self.bus = Bus()
        self.protocol_triggers = self.stage.protocol_triggers(self.kept)
        self.protocol_triggers._writers.add(self.bus)
        await self.protocol_triggers.update(None, Message("5/5/5", "on"))

    def test_the_main_performer_sends_the_merged_change_once(self):
        self.assertEqual(
            [
                ("scene bell", ["9/9/9 chime"]),
                ("stage light", ["2/2/2 on at 30"]),
            ],
            self.bus.sent,
        )

    def test_one_record_names_every_performer(self):
        (record,) = self.kept.records
        self.assertEqual(
            "scene forced on, scene brightness, scene bell",
            record.source.performer,
        )
        self.assertEqual(
            ("Off", "Forced On"), (record.old_state, record.new_state)
        )


if __name__ == "__main__":
    unittest.main()
