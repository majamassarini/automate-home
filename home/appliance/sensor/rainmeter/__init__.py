# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.sensor.rainmeter import state


class Appliance(Parent):
    """
    Whether it is raining now: Gentle raining or Not raining. The sprinklers
    react to the same ``rain`` event.

    Default state: **Not raining**.

    >>> import home
    >>> a  = home.appliance.sensor.rainmeter.Appliance("a meter", [])
    >>> str(a)
    'Appliance a meter in Not raining (computed from events: home.event.rain.Event.No) and disabled events set()'
    """

    def _init_state(self):
        return state.no.State()
