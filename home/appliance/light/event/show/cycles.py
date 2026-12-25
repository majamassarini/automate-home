# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices


from home.appliance.event import Int


class Event(Int):
    """
    An event carrying on show cycles data

    >>> Event(80)
    Show cycles: 80
    """

    def __init__(self, value: int):
        super(Event, self).__init__(value)
        self._str = "Show cycles: {}"
