# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.socket.presence.christmas import state


class Appliance(Parent):
    """
    A socket for Christmas lights, driven by the day of the Christmas season
    (holiday.season), presence and darkness. Its state depends only on their
    current values, never on the order they came in:

    - **On** all day on a festive Eve or Day (Christmas, NewYear, Epiphany);
    - in the season (Time), **On** when someone is at home and it is very
      dark (sun.brightness DeepDark), otherwise Off;
    - outside the season (Over), **On** when someone is at home, like a
      presence socket.

    Presence is whatever says the lights are wanted: an alarm zone for a
    socket indoors, or, for lights outdoors, a schedule that sends
    presence On when the season starts and Off when it ends.

    Forced On and Forced Off, from the socket's own switch, hold until the
    natural state agrees with them; Forced On also ends when presence goes
    Off.

    Default state: **On**.

    >>> import home
    >>> season = home.event.holiday.season.Event
    >>> p = home.appliance.socket.presence.christmas.Appliance("a presence Christmas socket", [])
    >>> _, new = p.notify(season.Time)
    >>> new.compute()
    'Off'
    >>> _, new = p.notify(home.event.sun.brightness.Event.DeepDark)
    >>> new.compute()
    'On'
    >>> _, new = p.notify(home.event.presence.Event.Off)
    >>> new.compute()
    'Off'
    >>> _, new = p.notify(season.Christmas)
    >>> new.compute()
    'On'
    >>> _, new = p.notify(season.Over)
    >>> new.compute()
    'Off'
    """

    def _init_state(self):
        return state.on.State()


from home.appliance.socket.presence.christmas import effect
