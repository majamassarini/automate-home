# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.light import Appliance as Parent
from home.appliance.light.indoor.hue.state import off


class Appliance(Parent):
    """
    A dimmable light for a bulb whose hue, saturation and colour temperature
    can be set too, such as a Philips Hue. It has the same states and
    transitions as :class:`home.appliance.light.indoor.dimmerable.Appliance`. The values
    each mode uses:

    - Forced On: ``brightness``, ``hue``, ``saturation`` and ``temperature``,
      the user's;
    - Forced Circadian Rhythm: ``circadian_rhythm.brightness``, ``.hue``,
      ``.saturation`` and ``.temperature``, which a schedule changes during
      the day;
    - Forced Lux Balancing: ``lux_balancing.brightness``, and the user's
      colour;
    - Forced Show: a show from ``show.starting_brightness``,
      ``starting_hue`` and ``starting_saturation`` to the ``show.ending_*``
      ones, lasting ``show.period``, repeated ``show.cycles`` times, shaped
      by ``waveform``.

    Default state: **Off**.

    >>> import home
    >>> l = home.appliance.light.indoor.hue.Appliance("a light", [])
    >>> old, new = l.notify(home.appliance.light.indoor.dimmerable.event.forced.Event.On)
    >>> old.compute()
    'Off'
    >>> new.compute()
    'Forced On'
    >>> old, new = l.notify(home.appliance.light.indoor.dimmerable.event.forced.Event.Off)
    >>> new.compute()
    'Off'
    """

    def _init_state(self):
        return off.State()


from home.appliance.light.indoor.hue import state
