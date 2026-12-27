# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.socket.presence.christmas.effect import event
from home.appliance.socket.presence.christmas.effect import state


class Appliance(Parent):
    """
    A socket for Christmas lights that play effects, such as a Twinkly. It
    is on and off as a Christmas socket (socket.presence.christmas), and,
    while on, its lights play an effect chosen from the holiday and the
    weather:

    - the Christmas effect on Christmas Eve and Day, the New Year effect on
      New Year's Eve and Day, the Epiphany effect on the Epiphany's Eve and
      Day;
    - otherwise the rainy days effect while it rains (any rain.Event but
      No), then the foggy days effect while it is foggy (fog.Event.On);
    - otherwise the clear days effect.

    Each effect's name, one the lights know, is set with its event, under
    ``socket.presence.christmas.effect.event.effect``: ``clear.Event``,
    ``fog.Event``, ``rain.Event``, ``christmas.Event``, ``new_year.Event``
    and ``epiphany.Event``. The weather comes from ``home.event.rain.Event``
    and ``home.event.fog.Event``.

    On and Forced On play the chosen effect; Off and Forced Off have none.
    The weather and the names never change the state. The contract shows
    the clear days effect, the one chosen with the default events.

    Default state: **On**.

    >>> import home
    >>> christmas = home.appliance.socket.presence.christmas.effect
    >>> p = christmas.Appliance("Christmas lights", [christmas.event.effect.christmas.Event("Stars")])
    >>> _, new = p.notify(home.event.holiday.christmas.Event.Time)
    >>> _, new = p.notify(home.event.sun.brightness.Event.DeepDark)
    >>> _, new = p.notify(home.event.fog.Event.On)
    >>> new.compute(), new.effect
    ('On', 'fog')
    >>> _, new = p.notify(home.event.holiday.christmas.Event.Eve)
    >>> new.compute(), new.effect
    ('On', 'Stars')
    >>> _, new = p.notify(home.appliance.socket.event.forced.Event.Off)
    >>> new.compute(), hasattr(new, "effect")
    ('Forced Off', False)
    """

    def _init_state(self):
        return state.on.State()
