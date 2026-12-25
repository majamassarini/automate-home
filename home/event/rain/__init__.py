# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.event.enumeration import Enum


class Event(Enum):
    No = "No"
    Mist = "Mist"
    Gentle = "Gentle"
    Heavy = "Heavy"
    Storm = "Storm"


from home.event.rain import forecast, in_the_past
