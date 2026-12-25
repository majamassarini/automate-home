# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.sprinkler.event.duration import Event as Parent


class Event(Parent):
    """
    An event carrying on partially on sprinkling duration

    >>> Event(80)
    Partially on duration: 80 seconds
    """

    def __init__(self, value: int):
        super(Event, self).__init__(value)
        self._str = "Partially on duration: {} seconds"
