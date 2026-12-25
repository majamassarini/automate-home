# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.light import Appliance as Parent
from home.appliance.light.indoor.dimmerable import event
from home.appliance.light.indoor.dimmerable import state


class Appliance(Parent):
    """
    A dimmable light that only the user turns on: it has no automatic On.
    Each forced event picks a mode, and ``forced.Not`` or ``forced.Off`` turns
    it off, as does ``presence.Off`` when everybody leaves. The brightness
    each mode uses:

    - Forced On: ``brightness``, the user's;
    - Forced Circadian Rhythm: ``circadian_rhythm.brightness``, which a
      schedule changes during the day;
    - Forced Lux Balancing: ``lux_balancing.brightness``, which a schedule
      sends from a light sensor: the darker the room, the brighter the light;
    - Forced Show: a show from ``show.starting_brightness`` to
      ``show.ending_brightness``, lasting ``show.period``, repeated
      ``show.cycles`` times, shaped by ``waveform``.

    Default state: **Off**.

    >>> import home
    >>> l = home.appliance.light.indoor.dimmerable.Appliance("a light", [])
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
        return state.off.State()
