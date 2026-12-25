# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.socket.energy_guard import state


class Appliance(Parent):
    """
    A socket for a power-hungry appliance, such as a washing machine or a
    dishwasher, that can be switched off to shed load. When the house's
    consumption is high and the guard is enabled, it becomes Detachable; if
    the consumption stays high for long, it switches Off, and back On once the
    consumption is low again.

    - On → Detachable needs both ``enable.On`` and ``power.consumption.High``.
    - Detachable → On when the consumption drops (``Low``, ``No``) or the
      guard is disabled (``enable.Off``); → Off on
      ``power.consumption.duration.Long``.
    - Forced On also unlocks on ``enable``.

    Default state: **On**.

    >>> import home
    >>> p = home.appliance.socket.energy_guard.Appliance("a energy guard socket", [])
    >>> old, new = p.notify(home.event.enable.Event.On)
    >>> old.compute()
    'On'
    >>> new.compute()
    'On'
    >>> _, new = p.notify(home.event.power.consumption.Event.High)
    >>> _, new = p.notify(home.event.power.consumption.duration.Event.Long)
    >>> new.compute()
    'Off'
    >>> _, new = p.notify(home.event.power.consumption.Event.No)
    >>> new.compute()
    'On'
    >>> _, new = p.notify(home.event.power.consumption.Event.High)
    >>> new.compute()
    'On'
    >>> _, new = p.notify(home.event.enable.Event.On)
    >>> _, new = p.notify(home.event.power.consumption.duration.Event.Long)
    >>> new.compute()
    'Off'
    >>> _, new = p.notify(home.event.power.consumption.Event.No)
    >>> new.compute()
    'On'
    >>> _, new = p.notify(home.appliance.socket.event.forced.Event.Off)
    >>> new.compute()
    'Forced Off'
    """

    def _init_state(self):
        return state.on.State()
