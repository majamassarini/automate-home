# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.event.enumeration import Enum


class Event(Enum):
    Bright = "Bright"
    Dark = "Dark"
    DeepDark = "DeepDark"
