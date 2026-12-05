# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2026  Maja Massarini

from home.appliance import Appliance as Parent
from home.appliance.light.zone.hue import state


class Appliance(Parent):
    """
    A zone light whose brightness, hue, saturation and temperature can be set,
    like a Philips Hue bulb.

    It moves between states exactly like a **zone light** (*home.appliance.light.zone.Appliance*):
    automatically turned **on** when someone is in or near the light zone and the sun brightness is very low,
    turned **off** when nobody is there or the sun brightness is high, **forced on/off** by the user,
    **alarmed on/off** (blinking) when someone is detected while the alarm in the light zone is armed.

    Each state that turns the light on chooses where its values come from and its color mode,
    whether the device gets a color temperature (white) or a hue and a saturation (a color):

    - **On**: the light follows the *circadian rhythm*: brightness, hue, saturation and temperature
      are read from the *home.appliance.light.event.circadian_rhythm.(brightness|hue|saturation|temperature)*
      events, which a scheduler trigger notifies during the day.
      Color mode: *temperature*.
    - **Forced on**: the light uses the values the user sets: brightness, hue, saturation and temperature
      are read from the *home.appliance.light.event.(brightness|hue|saturation|temperature)* events.
      Color mode: *temperature*.
    - **Alarmed on**: the light uses the alarm values: brightness, hue and saturation
      are read from the *home.appliance.light.event.alarm.(brightness|hue|saturation)* events,
      red at full brightness by default.
      Color mode: *hue and saturation*.
    - **Alarmed off**: the off phase of the blinking, the light is off.

    This light model reacts to the same events as a zone light, except for the forced events:

    - **home.appliance.light.indoor.dimmerable.event.forced.Event**: tells the system a user turned on/off the light.

      - *home.appliance.light.indoor.dimmerable.event.forced.Event.On* -> the system moves the light model
        from off state to *forced on* state if the model is not already in the on state.
      - *home.appliance.light.indoor.dimmerable.event.forced.Event.Off* -> the system moves the light model
        from forced on state to *off* state, or from the on state to the *forced off* state.
      - *home.appliance.light.indoor.dimmerable.event.forced.Event.(CircadianRhythm|LuxBalance|Show)* ->
        the system does not change the light state.

    - **home.event.courtesy.Event**, **home.event.presence.Event**, **home.event.alarm.armed.Event**,
      **home.event.sun.brightness.Event** and **home.event.toggle.Event**: see the zone light.

    - **home.appliance.light.event.(brightness|hue|saturation|temperature).Event**: the values the user sets,
      used in the *forced on* state.

    - **home.appliance.light.event.circadian_rhythm.(brightness|hue|saturation|temperature).Event**:
      the circadian rhythm values, used in the *on* state.

    - **home.appliance.light.event.alarm.(brightness|hue|saturation).Event**: the alarm values,
      used in the *alarmed on* state.

    Final states:

    - **Forced on**
    - **Forced off**
    - **On**
    - **Off**
    - **Alarmed on**
    - **Alarmed off**

    Default state is **Off**.

    >>> import home
    >>> l = home.appliance.light.zone.hue.Appliance("a zone hue light", [])
    >>> _, new = l.notify(home.appliance.light.event.circadian_rhythm.brightness.Event(40))
    >>> _, new = l.notify(home.appliance.light.event.brightness.Event(70))
    >>> _, new = l.notify(home.event.sun.brightness.Event.DeepDark)
    >>> _, new = l.notify(home.event.presence.Event.On)
    >>> new.compute(), new.brightness, new.color_mode
    ('On', 40, 'Temperature')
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
    >>> new.compute(), new.brightness, new.hue, new.saturation, new.color_mode
    ('Alarmed On', 100, 0, 100, 'HueSaturation')
    """

    def _init_state(self):
        return state.off.State()
