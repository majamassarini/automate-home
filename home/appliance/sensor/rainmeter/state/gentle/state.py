# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.sensor.rainmeter.state import State as Parent
from home.appliance.sensor.rainmeter.state.gentle import (
    callable as gentle_callable,
)


class State(Parent):

    VALUE = "Gentle raining"

    def init_callables(self):
        callables = {
            type(home.event.rain.Event.No): gentle_callable.Rain(
                no=home.appliance.sensor.rainmeter.state.no.State
            )
        }

        self._callables.update(callables)
