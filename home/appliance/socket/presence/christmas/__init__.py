# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.socket.presence.christmas import state


class Appliance(Parent):
    """
    A socket for Christmas lights. It is on during the holidays (Christmas,
    New Year's Eve, Epiphany) and, in the Christmas season, in the dark
    evenings when someone is at home. It turns off when the holidays are
    over, in daylight, or when the house is empty outside a holiday.

    - On during a holiday's Eve or Day; in the Christmas season
      (``holiday.christmas.Time``) also when someone is at home and it is very
      dark.
    - Off, outside a holiday's Eve and Day, when nobody is at home or it isn't
      very dark, and when every holiday is ``Over``.
    - Both forced states unlock on most events once the natural state agrees.

    Default state: **On**.

    >>> import home
    >>> p = home.appliance.socket.presence.christmas.Appliance("a presence Christmas socket", [])
    >>> _, new = p.notify(home.event.holiday.christmas.Event.Time)
    >>> _, new = p.notify(home.event.sun.brightness.Event.DeepDark)
    >>> new.compute()
    'On'
    >>> _, new = p.notify(home.event.presence.Event.Off)
    >>> new.compute()
    'Off'
    >>> _, new = p.notify(home.event.holiday.christmas.Event.Over)
    >>> new.compute()
    'Off'
    """

    def _init_state(self):
        return state.on.State()


from home.appliance.socket.presence.christmas import effect
