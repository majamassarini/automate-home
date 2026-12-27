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
from home.scheduler.trigger.sun import sunrise


class Trigger(sunrise.Trigger):
    """
    Delivers ``notify more events``, then ``sun.phase.Event.Sunrise`` and
    ``sun.twilight.civil.Event.Sunrise``, when the morning civil twilight
    starts at the given ``latitude``, ``longitude`` and ``elevation`` (in
    metres). The ``sun.phase`` event is a bug
    (majamassarini/homino#229).

    Example::

        kind: schedule
        name: "dawn"
        type: sun.twilight.civil.sunrise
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
        >>> s = Trigger("sunrise", [], 46.201685, 13.209001, 280)
        >>> s._timezone = pytz.timezone('Europe/Rome')
        >>> d = s.get_next_fire_time(None, pytz.timezone('Europe/Rome').localize(datetime.datetime(year=2000, month=12, day=1, hour=16)))
        >>> (d.year, d.month, d.day, d.hour, d.minute)
        (2000, 12, 2, 6, 55)
        >>> d = s.get_next_fire_time(None, pytz.timezone('Europe/Rome').localize(datetime.datetime(year=2018, month=10, day=19, hour=1)))
        >>> (d.year, d.month, d.day, d.hour, d.minute)
        (2018, 10, 19, 6, 58)
        """
        super(Trigger, self).__init__(
            name, events, latitude, longitude, elevation
        )
        self._events.append(sun.twilight.civil.Event.Sunrise)
        self._observer.horizon = "-6"  # civil twilight
        self._next_fire_time = self._get_next_fire_time(
            None, self._localize(datetime.datetime.now())
        )
