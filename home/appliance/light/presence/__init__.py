# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.light.presence import state
from home.appliance import Appliance as Parent


class Appliance(Parent):
    """
    A light that only the user turns on, and that turns itself off when
    everybody leaves.

    Default state: **Off**.

    >>> import home
    >>> p = home.appliance.light.presence.Appliance("an indoor presence light", [])
    >>> _, new = p.notify(home.appliance.light.event.forced.Event.On)
    >>> new.compute()
    'Forced On'
    >>> _, new = p.notify(home.event.presence.Event.Off)
    >>> new.compute()
    'Off'
    >>> _, new = p.notify(home.event.presence.Event.On)
    >>> new.compute()
    'Off'
    """

    def _init_state(self):
        return state.off.State()
