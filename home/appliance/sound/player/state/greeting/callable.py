# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.callable import Callable


class Presence(Callable):
    def run(self, event, state):
        if event == home.event.presence.Event.Off:
            state = self.get_new_state(state, "off")
        return state


class Greeting(Callable):
    """The greeting window closes: whoever is still listening has to go.
    Unlike a forced off, the player is left free for its other states."""

    def run(self, event, state):
        if event == home.appliance.sound.player.event.greeting.Event.Off:
            state = self.get_new_state(state, "off")
        return state


class Forced(Callable):
    """Only a forced off ends a greeting: the device echoes its play as a
    forced on, like in the *fade in* state."""

    def run(self, event, state):
        if event == state.forced_enum.Off:
            state = self.get_new_state(state, "forced_off")
        return state
