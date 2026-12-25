# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.curtain.outdoor.bedroom.state.opened import State
from home.appliance import Appliance as Parent


class Appliance(Parent):
    """
    An outdoor curtain for a bedroom window. It behaves as the outdoor
    curtain (:class:`home.appliance.curtain.outdoor.Appliance`), and it also
    closes when the occupant falls asleep and opens when they wake up. Strong
    wind always opens it.

    - ``sleepiness.Awake`` opens it, unless it is after sunset or the bright
      sun hits the window.
    - While the occupant is asleep, darkness and ``sun.hit.Sunleft`` don't open
      it.
    - Both forced states unlock on most events, sleepiness included, once the
      natural state agrees.

    Default state: **Opened**.

    >>> import home
    >>> c = home.appliance.curtain.outdoor.bedroom.Appliance("a curtain", [])
    >>> old, new = c.notify(home.event.sun.twilight.civil.Event.Sunset)
    >>> new.compute()
    'Closed'
    >>> old, new = c.notify(home.event.sleepiness.Event.Asleep)
    >>> old, new = c.notify(home.event.sun.twilight.civil.Event.Sunrise)
    >>> new.compute()
    'Closed'
    >>> old, new = c.notify(home.event.sleepiness.Event.Awake)
    >>> new.compute()
    'Opened'
    """

    def _init_state(self):
        return State()


from home.appliance.curtain.outdoor.bedroom import state
