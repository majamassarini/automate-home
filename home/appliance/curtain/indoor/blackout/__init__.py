# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.curtain.indoor.blackout.state.opened import State
from home.appliance import Appliance as Parent


class Appliance(Parent):
    """
    A blackout curtain for a bedroom. It closes at civil sunset or when the
    occupant falls asleep, and opens at civil sunrise once the occupant is
    awake or sleepy.

    - Closed → Opened at ``sun.twilight.civil.Sunrise`` unless the occupant is
      asleep, or on ``sleepiness.Awake`` or ``Sleepy`` after sunrise.
    - The forced states unlock when the natural state agrees: Forced Opened at
      sunrise or on waking up, Forced Closed at sunset or on falling asleep.

    Default state: **Opened**.

    >>> import home
    >>> c = home.appliance.curtain.indoor.blackout.Appliance("a curtain", [])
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


from home.appliance.curtain.indoor.blackout import state
