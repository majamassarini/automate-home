# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.socket.presence import state


class Appliance(Parent):
    """
    A socket that only the user switches on, and that cuts the power when
    everybody leaves, so nothing runs in an empty house.

    Default state: **Off**.

    >>> import home
    >>> p = home.appliance.socket.presence.Appliance("a presence socket", [])
    >>> _, new = p.notify(home.appliance.socket.event.forced.Event.On)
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


from home.appliance.socket.presence import christmas
