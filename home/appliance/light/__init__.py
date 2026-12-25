# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.light.state import off


class Appliance(Parent):
    """
    A courtesy light that follows the sun. It turns on when someone needs
    courtesy light and the room is very dark, and off when courtesy ends or
    the room gets bright; a forced event overrides the automation in either
    direction.

    - Off → On needs both ``courtesy.On`` and ``sun.brightness.DeepDark``, in
      any order.
    - Forced Off unlocks on a brightness change once the natural state is
      Off.

    Default state: **Off**.

    >>> import home
    >>> p = home.appliance.light.Appliance("a light", [])
    >>> _, new = p.notify(home.event.sun.brightness.Event.DeepDark)
    >>> old, new = p.notify(home.appliance.light.event.forced.Event.On)
    >>> old.compute()
    'Off'
    >>> new.compute()
    'Forced On'
    >>> _, new = p.notify(home.event.courtesy.Event.On)
    >>> new.compute()
    'Forced On'
    >>> _, new = p.notify(home.event.courtesy.Event.Off)
    >>> new.compute()
    'Forced On'
    >>> old, new = p.notify(home.appliance.light.event.forced.Event.Not)
    >>> new.compute()
    'Off'
    """

    def _init_state(self):
        return off.State()


from home.appliance.light import indoor
from home.appliance.light import event
from home.appliance.light import zone
from home.appliance.light import presence
from home.appliance.light import state
