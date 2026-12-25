# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.sensor.thermometer.state import State
from home.appliance import Appliance as Parent


class Appliance(Parent):
    """
    A thermometer. It has a single state, and keeps the last temperature.

    >>> import home
    >>> a  = home.appliance.sensor.thermometer.Appliance("a meter", [])
    >>> str(a)
    'Appliance a meter in 0.0 centigrade (computed from events: 0.0) and disabled events set()'
    """

    def _init_state(self):
        return State()
