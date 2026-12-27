# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.callable import Callable
from home.appliance.socket.presence.christmas.state import wants_on


class Natural(Callable):
    """Off as soon as the season, presence and darkness don't want it on."""

    def run(self, event, state):
        if not wants_on(state):
            state = self.get_new_state(state, "off")
        return state


class Forced(Callable):
    def run(self, event, state):
        if event == state.forced_enum.Off:
            state = self.get_new_state(state, "forced_off")
        elif event != state.forced_enum.Not:
            state = state.unforce()
        return state
