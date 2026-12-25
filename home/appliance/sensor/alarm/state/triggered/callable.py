# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.callable import Callable


class Armed(Callable):
    def run(self, event, state):
        if home.event.alarm.armed.Event.Off == event:
            state = self.get_new_state(state, "unarmed")
        return state


class Triggered(Callable):
    def run(self, event, state):
        if home.event.alarm.triggered.Event.Off == event:
            if home.event.alarm.armed.Event.On in state:
                state = self.get_new_state(state, "armed")
            else:
                state = self.get_new_state(state, "unarmed")
        return state
