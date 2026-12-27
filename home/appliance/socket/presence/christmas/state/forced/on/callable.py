# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance import callable


class Presence(callable.Callable):
    """Nobody at home: back to what the season and the darkness want."""

    def run(self, event, state):
        if event == home.event.presence.Event.Off:
            state = self.compute_new_state(
                state, "base", [state.forced_enum.On]
            )
        return state


class Natural(callable.Forced):
    """Unforced once the season and the darkness want it on too."""


class Forced(callable.Callable):
    def run(self, event, state):
        if event in (state.forced_enum.Not, state.forced_enum.Off):
            state = self.compute_new_state(state, "base", [event])
        return state
