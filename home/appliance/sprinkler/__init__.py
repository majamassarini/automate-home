# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.sprinkler import event
from home.appliance.sprinkler import state


class Appliance(Parent):
    """
    A garden sprinkler that waters from sunset to sunrise, when enabled. It
    waters less (Partially On) when it has rained recently or rain is
    forecast, and it stops when it rains. The user can force either mode, or
    force it off.

    - Off → On or Partially On at ``sun.phase.Sunset``, if it is enabled and
      not raining: Partially On if ``rain.in_the_past.On`` or
      ``rain.forecast.On``.
    - On and Partially On → Off at sunrise, on ``enable.Off``, or when it rains
      (``rain.Gentle``).
    - Every forced state ends at sunrise.
    - On and Forced On water for ``duration``, Partially On and Forced
      Partially On for ``partially_on.duration``.

    Default state: **Off**.

    >>> import home
    >>> l = home.appliance.sprinkler.Appliance("a sprinkler", [])
    >>> _, new = l.notify(home.event.enable.Event.On)
    >>> new.compute()
    'Off'
    >>> _, new = l.notify(home.event.sun.phase.Event.Sunset)
    >>> new.compute()
    'On'
    """

    def _init_state(self):
        return state.off.State()
