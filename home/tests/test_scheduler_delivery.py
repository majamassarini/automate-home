# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Every scheduler trigger describes what it delivers
(:py:meth:`home.scheduler.Trigger.deliveries`). Each test checks the
description against what the trigger really delivers: its ``events`` when
it fires, and the events of the triggers it forks.
"""

import unittest

import home
from home.scheduler.delivery import Action, Delivery, When
from home.scheduler.trigger import (
    circadian_rhythm,
    cron,
    date,
    protocol,
    state,
    sun,
)

On = home.appliance.sound.player.event.forced.Event.On
Off = home.appliance.sound.player.event.forced.Event.Off
Triggered = home.event.scene.Event.Triggered
Untriggered = home.event.scene.Event.Untriggered
Asleep = home.event.sleepiness.Event.Asleep


class Button(home.protocol.Trigger):
    """A protocol trigger carrying the given events, always triggered."""

    def __init__(self, events):
        self._button_events = list(events)

    def is_triggered(self, another_description):
        return True

    @property
    def events(self):
        return self._button_events

    def make(self):
        pass

    @classmethod
    def make_from(cls, msg):
        pass


PERFORMER = home.Performer(
    "player commands",
    home.appliance.sound.player.Appliance("a player", []),
    [],
    [],
)


def forked_events(trigger):
    """The events of the triggers it forks, in order."""
    return [tuple(forked.events) for _, forked in trigger.fork(PERFORMER)]


class TestFiring(unittest.TestCase):
    def test_a_cron_trigger_notifies_its_events(self):
        trigger = cron.Trigger("asleep time", [Asleep], hour=23)
        self.assertEqual(
            trigger.deliveries(), [Delivery((Asleep,), When.FIRES)]
        )
        self.assertEqual(tuple(trigger.events), trigger.deliveries()[0].events)

    def test_a_date_trigger_notifies_its_events(self):
        trigger = date.Trigger(
            "once", [Asleep], run_date="2030-01-01 10:00:00"
        )
        self.assertEqual(
            trigger.deliveries(), [Delivery((Asleep,), When.FIRES)]
        )

    def test_a_sun_trigger_adds_its_phase(self):
        trigger = sun.sunrise.Trigger("sunrise", [Asleep], 45.20, 13.20, 280)
        [delivery] = trigger.deliveries()
        self.assertEqual(
            delivery.events, (Asleep, home.event.sun.phase.Event.Sunrise)
        )
        self.assertEqual(tuple(trigger.events), delivery.events)

    def test_a_twilight_delivers_only_its_own_event(self):
        twilight = home.event.sun.twilight
        for trigger_class, event in (
            (sun.twilight.civil.sunrise.Trigger, twilight.civil.Event.Sunrise),
            (sun.twilight.civil.sunset.Trigger, twilight.civil.Event.Sunset),
            (
                sun.twilight.astronomical.sunrise.Trigger,
                twilight.astronomical.Event.Sunrise,
            ),
            (
                sun.twilight.astronomical.sunset.Trigger,
                twilight.astronomical.Event.Sunset,
            ),
        ):
            with self.subTest(trigger_class.__module__):
                trigger = trigger_class("dawn", [Asleep], 45.20, 13.20, 280)
                [delivery] = trigger.deliveries()
                self.assertEqual((Asleep, event), delivery.events)
                self.assertIs(type(event), type(delivery.events[1]))

    def test_a_sunleft_delivers_only_sunleft(self):
        position = sun.Position(20, 90, 120, 240)
        trigger = sun.sunleft.Trigger(
            "sunleft", [Asleep], 45.20, 13.20, 280, position
        )
        [delivery] = trigger.deliveries()
        self.assertEqual(
            (Asleep, home.event.sun.hit.Event.Sunleft), delivery.events
        )

    def test_a_sunhit_delivers_sunhit(self):
        position = sun.Position(20, 90, 120, 240)
        trigger = sun.sunhit.Trigger(
            "sunhit", [Asleep], 45.20, 13.20, 280, position
        )
        [delivery] = trigger.deliveries()
        self.assertEqual(
            (Asleep, home.event.sun.hit.Event.Sunhit), delivery.events
        )

    def test_a_circadian_rhythm_sends_one_event_in_a_day_in_turn(self):
        trigger = circadian_rhythm.Trigger("rhythm", ["e1"], ["e2", "e3"])
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(("e1", "e2"), When.IN_TURN),
                Delivery(("e1", "e3"), When.IN_TURN),
            ],
        )
        self.assertIn(
            tuple(trigger.events), [d.events for d in trigger.deliveries()]
        )


class TestProtocol(unittest.TestCase):
    def setUp(self):
        self.button = Button([On])

    def test_it_adds_the_protocol_trigger_events_after_its_own(self):
        trigger = protocol.Trigger("pressed", [Asleep], self.button)
        self.assertEqual(
            trigger.deliveries(),
            [Delivery((Asleep, On), When.FIRES, armed_by=(self.button,))],
        )
        self.assertEqual(tuple(trigger.events), trigger.deliveries()[0].events)

    def test_a_delay_replays_the_protocol_trigger_events_later(self):
        trigger = protocol.delay.Trigger("later", [Off], self.button, 3600)
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off, On), When.FIRES, after=3600, armed_by=(self.button,)
                )
            ],
        )
        self.assertEqual(list(trigger.events), [])
        self.assertEqual(forked_events(trigger), [(Off, On)])

    def test_a_delay_with_own_events_delivers_only_them(self):
        trigger = protocol.delay.own_events.Trigger(
            "later", [Off], self.button, 3600
        )
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off,), When.FIRES, after=3600, armed_by=(self.button,)
                )
            ],
        )
        self.assertEqual(forked_events(trigger), [(Off,)])

    def test_a_cancellable_delay_delivers_only_its_events(self):
        trigger = protocol.delay.cancellable.Trigger(
            "later", [Off], self.button, 3600
        )
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off,), When.FIRES, after=3600, armed_by=(self.button,)
                )
            ],
        )
        self.assertEqual(forked_events(trigger), [(Off,)])

    def test_its_canceller_delivers_nothing(self):
        trigger = protocol.delay.cancellable.Trigger(
            "later", [Off], self.button, 3600
        )
        canceller = protocol.delay.cancellable.Canceller(
            "later", Button([Off]), [trigger]
        )
        self.assertEqual(canceller.deliveries(), [])
        self.assertEqual(canceller.triggers, [trigger])

    def test_a_timer_sends_now_and_new_events_later(self):
        others = home.performer.Performers([PERFORMER])
        trigger = protocol.timer.Trigger(
            "mood", [Triggered], self.button, 3, [Untriggered], others
        )
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery((Triggered, On), When.FIRES, armed_by=(self.button,)),
                Delivery(
                    (Untriggered,),
                    When.FIRES,
                    after=3,
                    armed_by=(self.button,),
                    to=others,
                ),
            ],
        )
        self.assertEqual(tuple(trigger.events), trigger.deliveries()[0].events)
        self.assertEqual(forked_events(trigger), [(Untriggered,)])

    def test_an_enum_sends_the_next_choice_each_time(self):
        User = home.event.user.Event
        trigger = protocol.enum.Trigger(
            "next user", [Asleep], User.A, "next", self.button
        )
        self.assertEqual(
            [d.events for d in trigger.deliveries()],
            [
                (Asleep, On, User.B),
                (Asleep, On, User.C),
                (Asleep, On, User.A),
            ],
        )
        self.assertEqual(
            {d.when for d in trigger.deliveries()}, {When.IN_TURN}
        )
        trigger.is_triggered(object)
        self.assertEqual(tuple(trigger.events), (Asleep, On, User.B))

    def test_an_enum_backwards(self):
        User = home.event.user.Event
        trigger = protocol.enum.Trigger(
            "previous user", [], User.A, "previous", self.button
        )
        self.assertEqual(
            [d.events[-1] for d in trigger.deliveries()],
            [User.C, User.B, User.A],
        )

    def test_a_multi_waits_for_both_protocol_triggers(self):
        a, not_a, b, not_b = (
            Button([On]),
            Button([]),
            Button([Off]),
            Button([]),
        )
        trigger = protocol.multi.Trigger("both", [Asleep], a, not_a, b, not_b)
        self.assertEqual(
            trigger.deliveries(),
            [Delivery((Asleep, Off, Asleep, On), When.FIRES, armed_by=(a, b))],
        )
        self.assertEqual(tuple(trigger.events), trigger.deliveries()[0].events)


class TestState(unittest.TestCase):
    def test_staying_in_a_state(self):
        trigger = state.Trigger("stays", [Off], "On")
        self.assertEqual(
            trigger.deliveries(), [Delivery((Off,), When.STAYING, state="On")]
        )

    def test_entering_a_state(self):
        trigger = state.entering.Trigger("enters", [Off], "On")
        self.assertEqual(
            trigger.deliveries(), [Delivery((Off,), When.ENTERING, state="On")]
        )

    def test_leaving_a_state(self):
        trigger = state.exiting.Trigger("leaves", [Off], "On")
        self.assertEqual(
            trigger.deliveries(), [Delivery((Off,), When.EXITING, state="On")]
        )

    def test_staying_in_a_state_for_a_while(self):
        trigger = state.delay.Trigger("stays", [Off], "On", 60)
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off,),
                    When.STAYING,
                    state="On",
                    after=60,
                    cancelled_when=When.EXITING,
                )
            ],
        )
        self.assertEqual(list(trigger.events), [])
        self.assertEqual(forked_events(trigger), [(Off,)])

    def test_entering_a_state_and_waiting(self):
        trigger = state.entering.delay.Trigger("enters", [Off], "On", 60)
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off,),
                    When.ENTERING,
                    state="On",
                    after=60,
                    cancelled_when=When.EXITING,
                )
            ],
        )
        self.assertEqual(forked_events(trigger), [(Off,)])

    def test_leaving_a_state_and_waiting(self):
        trigger = state.exiting.delay.Trigger("leaves", [Off], "On", 60)
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off,),
                    When.EXITING,
                    state="On",
                    after=60,
                    cancelled_when=When.ENTERING,
                )
            ],
        )

    def test_waiting_for_the_state_duration(self):
        trigger = state.entering.delay.duration.Trigger("lasts", [Off], "On")
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off,),
                    When.ENTERING_FOR_ITS_DURATION,
                    state="On",
                    cancelled_when=When.EXITING,
                )
            ],
        )

    def test_disabling_events_on_entering(self):
        trigger = state.entering.disable_events.Trigger("filter", [Off], "On")
        self.assertEqual(
            trigger.deliveries(),
            [Delivery((Off,), When.ENTERING, Action.DISABLE, state="On")],
        )

    def test_enabling_events_on_entering(self):
        trigger = state.entering.enable_events.Trigger("unfilter", [Off], "On")
        self.assertEqual(
            trigger.deliveries(),
            [Delivery((Off,), When.ENTERING, Action.ENABLE, state="On")],
        )

    def test_enabling_events_later(self):
        trigger = state.entering.delay.enable_events.Trigger(
            "unfilter", [Off], "On", 8
        )
        self.assertEqual(
            trigger.deliveries(),
            [
                Delivery(
                    (Off,), When.ENTERING, Action.ENABLE, state="On", after=8
                )
            ],
        )
        [(_, forked)] = trigger.fork(PERFORMER)
        self.assertEqual(
            forked.deliveries(), [Delivery((Off,), When.FIRES, Action.ENABLE)]
        )


if __name__ == "__main__":
    unittest.main()
