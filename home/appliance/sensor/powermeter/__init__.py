# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.sensor.powermeter.state import State


class Appliance(Parent):
    """
    A power meter. It has a single state, and keeps the last power it
    measured.

    >>> import home
    >>> a  = home.appliance.sensor.powermeter.Appliance("a meter", [])
    >>> str(a)
    'Appliance a meter in 0.0 W (computed from events: 0.0) and disabled events set()'
    """

    def _init_state(self):
        return State()
