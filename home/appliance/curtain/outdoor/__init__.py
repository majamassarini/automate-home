# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.curtain.outdoor.state.opened import State
from home.appliance import Appliance as Parent


class Appliance(Parent):
    """
    An outdoor curtain that shades a window and protects itself from the
    wind. It closes when the bright sun hits the window, and at civil sunset.
    It opens at civil sunrise, when the sun leaves the window, when it gets
    dark, and always when the wind is strong.

    - Bright sun closes it only while the sun hits the window
      (``sun.hit.Sunhit``), and the other way round.
    - It closes only while the wind is weak: ``wind.Weak`` closes it if a
      reason to close is already there.
    - Darkness and ``sun.hit.Sunleft`` open it only before civil sunset.
    - Both forced states unlock on most events once the natural state agrees.

    Default state: **Opened**.

    >>> import home
    >>> c = home.appliance.curtain.outdoor.Appliance("a curtain", [])
    >>> old, new = c.notify(home.appliance.curtain.event.forced.Event.Closed)
    >>> old.compute()
    'Opened'
    >>> new.compute()
    'Forced Closed'
    >>> old, new = c.notify(home.event.wind.Event.Strong)
    >>> new.compute()
    'Forced Closed'
    >>> old, new = c.notify(home.appliance.curtain.event.forced.Event.Not)
    >>> new.compute()
    'Opened'

    *Curtain States change slowly thus Forced States are designed to unlock themselves.* \
    If a Curtain has been Forced it will not remain Forced forever. \
    A Forced State will be unlocked when it will *transit* through a *reset* State.

    *Said it in other words; if the system and the user agree than the Appliance \
    will be unlocked.*

    >>> old, new = c.notify(home.event.wind.Event.Weak)
    >>> old, new = c.notify(home.appliance.curtain.event.forced.Event.Closed)
    >>> new.compute()
    'Forced Closed'
    >>> old, new = c.notify(home.event.sun.brightness.Event.Bright)
    >>> new.compute()
    'Forced Closed'
    >>> old, new = c.notify(home.event.sun.hit.Event.Sunhit)
    >>> new.compute()
    'Closed'
    >>> old, new = c.notify(home.event.sun.hit.Event.Sunleft)
    >>> new.compute()
    'Opened'
    """

    def _init_state(self):
        return State()


from home.appliance.curtain.outdoor import state
from home.appliance.curtain.outdoor import bedroom
