# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.event.enumeration import Enum


class Event(Enum):
    """
    The day of the Christmas season, one value at a time: the season
    (``Time``), a festive Eve and Day (``Christmas``, ``NewYear``,
    ``Epiphany``), or the end of the season (``Over``).

    A calendar sends them, e.g. Time on 1 December, Christmas on the 24th,
    Time on the 26th, NewYear on the 31st, Time on 2 January, Epiphany on the
    5th, Over on the 7th.

    >>> [member.value for member in Event]
    ['Time', 'Christmas', 'NewYear', 'Epiphany', 'Over']
    """

    Time = "Time"
    Christmas = "Christmas"
    NewYear = "NewYear"
    Epiphany = "Epiphany"
    Over = "Over"

    @property
    def is_festive(self) -> bool:
        """
        Whether it is a festive Eve or Day.

        >>> Event.NewYear.is_festive, Event.Time.is_festive
        (True, False)
        """
        return self in (Event.Christmas, Event.NewYear, Event.Epiphany)
