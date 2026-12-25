# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.light.zone.hue import state


class Appliance(Parent):
    """
    A zone light for a bulb whose brightness, hue, saturation and colour
    temperature can be set, such as a Philips Hue. It has the same states and
    transitions as :class:`home.appliance.light.zone.Appliance`. As for every
    light, a saturation of 0 means white at the colour temperature, and any
    other saturation the colour of the hue.

    Each state reads its values from its own events:

    - On: ``circadian_rhythm.brightness``, ``.hue``, ``.saturation`` and
      ``.temperature``, scheduled during the day;
    - Alarmed On: ``alarm.brightness``, ``alarm.hue`` and ``alarm.saturation``
      (red by default: 100%, 0°, 100%), and ``temperature``;
    - Forced On and the off states: ``brightness``, ``hue``, ``saturation`` and
      ``temperature``, the user's values.

    Its forced events are ``home.appliance.light.indoor.dimmerable.event.forced``,
    the ones the Home Assistant and KNX triggers of hue lights send. Only
    ``On``, ``Off`` and ``Not`` move it: ``CircadianRhythm``, ``LuxBalance``
    and ``Show`` leave it as it is.

    Default state: **Off**.

    >>> import home
    >>> l = home.appliance.light.zone.hue.Appliance("a zone hue light", [])
    >>> _, new = l.notify(home.appliance.light.event.circadian_rhythm.brightness.Event(40))
    >>> _, new = l.notify(home.appliance.light.event.brightness.Event(70))
    >>> _, new = l.notify(home.event.sun.brightness.Event.DeepDark)
    >>> _, new = l.notify(home.event.presence.Event.On)
    >>> new.compute(), new.brightness
    ('On', 40)
    >>> _, new = l.notify(home.event.presence.Event.Off)
    >>> new.compute()
    'Off'
    >>> _, new = l.notify(home.appliance.light.indoor.dimmerable.event.forced.Event.On)
    >>> new.compute(), new.brightness
    ('Forced On', 70)
    >>> _, new = l.notify(home.appliance.light.indoor.dimmerable.event.forced.Event.Off)
    >>> new.compute()
    'Off'
    >>> _, new = l.notify(home.event.alarm.armed.Event.On)
    >>> _, new = l.notify(home.event.presence.Event.On)
    >>> new.compute(), new.brightness, new.hue, new.saturation
    ('Alarmed On', 100, 0, 100)
    """

    def _init_state(self):
        return state.off.State()
