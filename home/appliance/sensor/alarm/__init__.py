# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.sensor.alarm import state


class Appliance(Parent):
    """
    Follows an alarm zone: Armed when it is armed, Triggered when a sensor
    fires while it is armed. When the sensor stops, it goes back to Armed, or
    to Unarmed if the alarm was unarmed in the meantime. Arming while a sensor
    is already firing goes straight to Triggered.

    Default state: **Unarmed**.

    >>> import home
    >>> a  = home.appliance.sensor.alarm.Appliance("an alarm", [])
    >>> str(a)
    'Appliance an alarm in Unarmed (computed from events: home.event.alarm.armed.Event.Off, home.event.alarm.triggered.Event.Off) and disabled events set()'
    """

    def _init_state(self):
        return state.unarmed.State()
