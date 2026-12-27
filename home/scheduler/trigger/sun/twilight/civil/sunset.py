# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

import datetime

from typing import Iterable
from home.event import sun
from home.scheduler.trigger.sun import sunset


class Trigger(sunset.Trigger):
    """
    Delivers ``notify more events``, then ``sun.phase.Event.Sunset`` and
    ``sun.twilight.civil.Event.Sunset``, when the evening civil twilight ends
    at the given ``latitude``, ``longitude`` and ``elevation`` (in metres). The ``sun.phase`` event is a bug
    (majamassarini/homino#229).

    Example::

        kind: schedule
        name: "dusk"
        type: sun.twilight.civil.sunset
        for groups: ["curtain commands"]
        notify more events: []
        latitude: 45.65
        longitude: 13.77
        elevation: 280
    """

    def __init__(
        self,
        name: str,
        events: Iterable[home.Event],
        latitude: float,
        longitude: float,
        elevation: int,
    ):
        """
        >>> import datetime
        >>> import pytz
        >>> s = Trigger("sunset", [], 46.201685, 13.209001, 280)
        >>> s._timezone = pytz.timezone('Europe/Rome')
        >>> d = s.get_next_fire_time(None, pytz.timezone('Europe/Rome').localize(datetime.datetime(year=2000, month=12, day=1, hour=6)))
        >>> (d.year, d.month, d.day, d.hour, d.minute)
        (2000, 12, 1, 16, 57)
        >>> d = s.get_next_fire_time(None, pytz.timezone('Europe/Rome').localize(datetime.datetime(year=2018, month=10, day=19, hour=6)))
        >>> (d.year, d.month, d.day, d.hour, d.minute)
        (2018, 10, 19, 18, 45)
        """
        super(Trigger, self).__init__(
            name, events, latitude, longitude, elevation
        )
        self._events.append(sun.twilight.civil.Event.Sunset)
        self._observer.horizon = "-6"  # civil twilight
        self._next_fire_time = self._get_next_fire_time(
            None, datetime.datetime.now(tz=self._timezone)
        )
