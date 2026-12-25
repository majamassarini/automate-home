# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.light.zone import state


class Appliance(Parent):
    """
    A light for a zone, such as a corridor or a staircase, that also takes
    part in the alarm system. It turns on when someone is in the zone
    (``presence`` or ``courtesy``) and it is very dark. While the alarm is
    armed, someone in the zone moves it to an alarmed state instead, where
    ``toggle`` switches it between Alarmed On and Alarmed Off, e.g. to make it
    blink.

    - Off → On on ``presence.On`` or ``courtesy.On`` while it is very dark and
      the alarm is unarmed, or on ``sun.brightness.DeepDark`` while someone is
      there.
    - Off or On → Alarmed On or Alarmed Off on ``presence.On`` or
      ``courtesy.On`` while the alarm is armed: the kept ``toggle`` picks
      which.
    - On → Off when both presence and courtesy are Off, or when it gets bright.
    - Alarmed On or Alarmed Off → On or Off on ``alarm.armed.Off``: On if
      someone is still there and it isn't bright.
    - Forced On unlocks on ``sun.brightness.Bright`` or ``alarm.armed.On``;
      Forced Off unlocks on any event once the natural state is Off.

    Default state: **Off**.

    >>> import home
    >>> l = home.appliance.light.zone.Appliance("a zone light", [])
    >>> _, new = l.notify(home.event.sun.brightness.Event.DeepDark)
    >>> new.compute()
    'Off'
    >>> _, new = l.notify(home.event.presence.Event.On)
    >>> new.compute()
    'On'
    >>> _, new = l.notify(home.event.presence.Event.Off)
    >>> new.compute()
    'Off'
    >>> l.disable(home.event.presence.Event.On)
    >>> l.is_enabled(home.event.presence.Event.Off)
    False
    >>> _, new = l.notify(home.event.presence.Event.On)
    >>> new.compute()
    'Off'
    >>> l.enable(home.event.presence.Event.On)
    >>> new.compute()
    'Off'
    >>> _, new = l.notify(home.event.alarm.armed.Event.On)
    >>> new.compute()
    'Off'
    >>> _, new = l.notify(home.event.presence.Event.On)
    >>> new.compute()
    'Alarmed On'
    >>> _, new = l.notify(home.appliance.light.event.forced.Event.Off)
    >>> new.compute()
    'Alarmed On'
    """

    def _init_state(self):
        return state.off.State()


from home.appliance.light.zone import hue
