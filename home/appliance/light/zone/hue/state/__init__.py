# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home import event as home_event
from home.appliance import attribute
from home.appliance.light import event
from home.appliance.light.indoor.dimmerable.event.forced import (
    Event as Forced,
)
from home.appliance.state import State as Parent


class State(
    Parent,
    attribute.mixin.Brightness,
    attribute.mixin.Hue,
    attribute.mixin.Saturation,
    attribute.mixin.Temperature,
):
    """
    A zone light state carrying brightness, hue, saturation and temperature.

    Every state reads them from the events the user sets
    (*home.appliance.light.event.brightness/hue/saturation/temperature*)
    unless it declares otherwise.

    >>> import home
    >>> state = home.appliance.light.zone.hue.state.off.State()
    >>> state = state.next(home.appliance.light.event.brightness.Event(50))
    >>> state = state.next(Forced.On)
    >>> state.compute()
    'Forced On'
    >>> state.brightness
    50
    >>> state = state.unforce()
    >>> state.compute()
    'Off'
    """

    BRIGHTNESS_EVENT = event.brightness.Event
    HUE_EVENT = event.hue.Event
    SATURATION_EVENT = event.saturation.Event
    TEMPERATURE_EVENT = event.temperature.Event

    DEFAULTS = [
        event.alarm.saturation.Event(100),
        event.alarm.hue.Event(0),
        event.alarm.brightness.Event(100),
        event.circadian_rhythm.temperature.Event(2500),
        event.circadian_rhythm.saturation.Event(0),
        event.circadian_rhythm.hue.Event(360),
        event.circadian_rhythm.brightness.Event(100),
        event.temperature.Event(2500),
        event.saturation.Event(0),
        event.hue.Event(360),
        event.brightness.Event(100),
        home_event.presence.Event.Off,
        home_event.courtesy.Event.Off,
        home_event.alarm.armed.Event.Off,
        home_event.sun.brightness.Event.Bright,
        home_event.toggle.Event.On,
        Forced.Not,
    ]

    @property
    def forced_enum(self):
        return Forced


from home.appliance.light.zone.hue.state import forced
from home.appliance.light.zone.hue.state import off
from home.appliance.light.zone.hue.state import on
from home.appliance.light.zone.hue.state import alarmed
