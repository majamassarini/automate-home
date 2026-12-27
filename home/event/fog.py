# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.event.enumeration import Enum


class Event(Enum):
    """
    Whether it is foggy outside, e.g. from a weather service's condition.

    >>> Event.On
    <Event.On: 'On'>
    """

    On = "On"
    Off = "Off"
