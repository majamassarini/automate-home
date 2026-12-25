# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.callable import Callable


def greets(state) -> bool:
    """This morning the sound player greets whoever gets up, someone is up
    and it hasn't played yet."""
    return (
        home.appliance.sound.player.event.greeting.Event.On in state
        and home.event.presence.Event.On in state
        and home.event.elapsed.Event.On not in state
    )


class Sleepiness(Callable):
    """An awake user is woken up with a fade in, unless this morning the
    sound player greets whoever gets up instead."""

    def run(self, event, state):
        if event == home.event.sleepiness.Event.Awake:
            if (
                home.event.elapsed.Event.On not in state
                and home.appliance.sound.player.event.greeting.Event.On
                not in state
            ):
                state = self.get_new_state(state, "fade_in")
        return state


class Greets(Callable):
    """The last of greeting on, presence on and elapsed off to arrive starts
    the greeting."""

    def run(self, event, state):
        if greets(state):
            state = self.get_new_state(state, "greeting")
        return state


class Forced(Callable):
    def run(self, event, state):
        if event == state.forced_enum.On:
            if home.event.sleepiness.Event.Sleepy in state:
                state = self.get_new_state(state, "sleepy_on")
            else:
                state = self.get_new_state(state, "forced_on")
        elif event == state.forced_enum.CircadianRhythm:
            state = self.get_new_state(state, "forced_circadian_rhythm")
        elif event != state.forced_enum.Not:
            state = state.unforce()
        return state
