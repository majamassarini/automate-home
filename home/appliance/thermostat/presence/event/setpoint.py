# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.event import Float


class Event(Float):
    """
    An event carrying on setpoint data

    >>> Event(40.5)
    Setpoint: 40.5°
    """

    def __init__(self, value: float):
        super(Event, self).__init__(value)
        self._setpoint = value % 50
        self._str = "Setpoint: {}°"
