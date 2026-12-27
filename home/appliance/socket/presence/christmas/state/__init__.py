# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home import event
from home.appliance.socket.event.forced.event import Event as Forced
from home.appliance.state import State as Parent


def wants_on(state) -> bool:
    """
    Whether the socket is on, from the events the state holds now (never
    from the order they came in):

    - all day on a festive Eve or Day (Christmas, NewYear, Epiphany);
    - in the season (Time), when someone is at home and it is very dark;
    - outside the season (Over), when someone is at home.

    >>> import home
    >>> season, presence = home.event.holiday.season.Event, home.event.presence.Event
    >>> state = home.appliance.socket.presence.christmas.state.on.State()
    >>> wants_on(state.next(season.Time).next(presence.On))
    False
    >>> wants_on(state.next(season.Time).next(presence.On).next(home.event.sun.brightness.Event.DeepDark))
    True
    >>> wants_on(state.next(season.NewYear).next(presence.Off))
    True
    >>> wants_on(state.next(season.Over).next(presence.On))
    True
    """
    for festive in (
        event.holiday.season.Event.Christmas,
        event.holiday.season.Event.NewYear,
        event.holiday.season.Event.Epiphany,
    ):
        if festive in state:
            return True
    if event.presence.Event.On not in state:
        return False
    if event.holiday.season.Event.Time in state:
        return event.sun.brightness.Event.DeepDark in state
    return True


class State(Parent):
    """
    >>> import home
    >>> state = home.appliance.socket.presence.christmas.state.on.State()
    >>> state = state.next(home.event.holiday.season.Event.Time)
    >>> state = state.next(home.event.sun.brightness.Event.DeepDark)
    >>> state.compute()
    'On'
    >>> state = state.next(Forced.Off)
    >>> state.compute()
    'Forced Off'
    >>> state = state.unforce()
    >>> state.compute()
    'On'
    """

    DEFAULTS = [
        event.presence.Event.On,
        event.holiday.season.Event.Over,
        event.sun.brightness.Event.Bright,
        Forced.Not,
    ]

    @property
    def forced_enum(self):
        return Forced


from home.appliance.socket.presence.christmas.state import on
from home.appliance.socket.presence.christmas.state import off
from home.appliance.socket.presence.christmas.state import forced
