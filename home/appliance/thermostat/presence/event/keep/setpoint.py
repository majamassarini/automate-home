# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.thermostat.presence.event.setpoint import Event as Parent


class Event(Parent):
    """
    An event carrying on setpoint data in keeping mode

    >>> Event(40.5)
    Keeping mode setpoint: 40.5°
    """

    def __init__(self, value: float):
        super(Event, self).__init__(value)
        self._str = "Keeping mode setpoint: {}°"
