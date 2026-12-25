# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.curtain.event.forced import Event as Forced
from home.appliance.state import State as Parent


class State(Parent):
    """
    >>> import home
    >>> state = home.appliance.curtain.outdoor.bedroom.state.opened.State()
    >>> state.compute()
    'Opened'
    >>> state = state.next(home.appliance.curtain.event.forced.Event.Closed)
    >>> state.compute()
    'Forced Closed'
    >>> state = state.unforce()
    >>> state.compute()
    'Opened'
    >>> state = state.next(home.event.sun.twilight.civil.Event.Sunset)
    >>> state.compute()
    'Closed'
    >>> state = state.next(home.event.sleepiness.Event.Asleep)
    >>> state.compute()
    'Closed'
    >>> state = state.next(home.event.sun.twilight.civil.Event.Sunrise)
    >>> state.compute()
    'Closed'
    >>> state = state.next(home.event.sleepiness.Event.Awake)
    >>> state.compute()
    'Opened'
    """

    DEFAULTS = [
        home.event.wind.Event.Weak,
        home.event.sun.brightness.Event.Dark,
        home.event.sun.twilight.civil.Event.Sunrise,
        home.event.sun.hit.Event.Sunleft,
        home.event.sleepiness.Event.Awake,
        Forced.Not,
    ]

    @property
    def forced_enum(self):
        return Forced


from home.appliance.curtain.outdoor.bedroom.state import opened
from home.appliance.curtain.outdoor.bedroom.state import closed
from home.appliance.curtain.outdoor.bedroom.state import forced
