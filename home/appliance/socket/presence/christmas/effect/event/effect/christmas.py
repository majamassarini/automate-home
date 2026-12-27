# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.event import Str


class Event(Str):
    """
    The name of the effect played on Christmas Eve and Christmas Day.

    >>> Event("Stars")
    Christmas effect: Stars
    """

    def __init__(self, value: str):
        super(Event, self).__init__(value)
        self._str = "Christmas effect: {}"
