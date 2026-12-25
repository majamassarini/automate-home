# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.sensor.scene.state import State as Parent
from home.appliance.sensor.scene.state.untriggered import (
    callable as untriggered_callable,
)


class State(Parent):

    VALUE = "Untriggered"

    def init_callables(self):
        callables = {
            type(
                home.event.scene.Event.Untriggered
            ): untriggered_callable.Scene(
                triggered=home.appliance.sensor.scene.state.triggered.State
            )
        }

        self._callables.update(callables)
