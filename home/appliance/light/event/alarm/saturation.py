# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.light.event.saturation import Event as Parent


class Event(Parent):
    """
    An event carrying on the saturation a light uses while it is alarmed

    >>> Event(80)
    Alarm saturation: 80%
    """

    def __init__(self, value: int):
        super(Event, self).__init__(value)
        self._str = "Alarm saturation: {}%"
