# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.event.enumeration import Enum


class Event(Enum):
    Vacation = "Vacation"
    Over = "Over"


from home.event.holiday import christmas
from home.event.holiday import easter
from home.event.holiday import epiphany
from home.event.holiday import san_silvester
from home.event.holiday import season
