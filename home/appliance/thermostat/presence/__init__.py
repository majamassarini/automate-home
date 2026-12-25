# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.thermostat.presence import event
from home.appliance.thermostat.presence import state


class Appliance(Parent):
    """
    A thermostat driven by a command and by presence. ``clima.command``
    chooses Off, Keeping or On, and On applies only while someone is at home.
    The user can force On, Off or Keeping.

    - On needs both ``clima.command.On`` and ``presence.On``; with the command
      On and nobody at home, it is Keeping.
    - Keeping and Forced Keeping hold ``keep.setpoint`` (e.g. a frost guard),
      the other states ``setpoint``.

    Default state: **Keeping**.

    >>> import home
    >>> p = home.appliance.thermostat.presence.Appliance("a thermostat", [])
    >>> old, new = p.notify(home.appliance.thermostat.presence.event.forced.Event.On)
    >>> old.compute()
    'Keeping'
    >>> new.compute()
    'Forced On'
    >>> old, new = p.notify(home.appliance.thermostat.presence.event.forced.Event.Off)
    >>> new.compute()
    'Forced Off'
    >>> old, new = p.notify(home.appliance.thermostat.presence.event.forced.Event.Not)
    >>> new.compute()
    'Keeping'
    """

    def _init_state(self):
        return state.keep.State()
