# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.sensor.anemometer.state import State
from home.appliance import Appliance as Parent


class Appliance(Parent):
    """
    A wind sensor. It has a single state, and keeps the last wind speed.

    >>> import home
    >>> a  = home.appliance.sensor.anemometer.Appliance("wind sensor", [])
    >>> old, new = a.notify(4.5)
    >>> old.compute()
    '0.0 wsp'
    >>> new.compute()
    '4.5 wsp'
    """

    def _init_state(self):
        return State()
