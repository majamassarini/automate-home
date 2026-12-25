# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.sensor.motion.state import State as Parent
from home.appliance.sensor.motion.state.missed import (
    callable as missed_callable,
)


class State(Parent):

    VALUE = "Missed"

    def init_callables(self):
        callables = {
            type(home.event.motion.Event.Missed): missed_callable.Motion(
                spotted=home.appliance.sensor.motion.state.spotted.State
            )
        }

        self._callables.update(callables)
