# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home


class Event(home.event.Enum):
    On = "On"
    Off = "Off"
    CircadianRhythm = "CircadianRhythm"
    LuxBalance = "LuxBalance"
    Show = "Show"
    Not = "Not"
