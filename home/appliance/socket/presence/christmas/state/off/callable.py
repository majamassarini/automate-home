# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.callable import Callable
from home.appliance.socket.presence.christmas.state import wants_on


class Natural(Callable):
    """On as soon as the season, presence and darkness want it on."""

    def run(self, event, state):
        if wants_on(state):
            state = self.get_new_state(state, "on")
        return state


class Forced(Callable):
    def run(self, event, state):
        if event == state.forced_enum.On:
            state = self.get_new_state(state, "forced_on")
        elif event != state.forced_enum.Not:
            state = state.unforce()
        return state
