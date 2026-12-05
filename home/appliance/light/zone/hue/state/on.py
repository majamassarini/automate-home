# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2026  Maja Massarini

import home
from home.appliance.attribute import mixin
from home.appliance.light import event
from home.appliance.light.zone.hue.state import State as Parent
from home.appliance.light.zone.state.on import Mixin


class State(
    mixin.TemperatureColorMode, Mixin, mixin.IsOn, mixin.IsNotAlarmed, Parent
):
    """
    Turned on by the system: it follows the circadian rhythm,
    white at the circadian color temperature.
    """

    VALUE = "On"

    BRIGHTNESS_EVENT = event.circadian_rhythm.brightness.Event
    HUE_EVENT = event.circadian_rhythm.hue.Event
    SATURATION_EVENT = event.circadian_rhythm.saturation.Event
    TEMPERATURE_EVENT = event.circadian_rhythm.temperature.Event

    def __init__(self, events=None, events_disabled=None):
        self.off = home.appliance.light.zone.hue.state.off.State
        self.alarmed_on = home.appliance.light.zone.hue.state.alarmed.on.State
        self.alarmed_off = (
            home.appliance.light.zone.hue.state.alarmed.off.State
        )
        self.forced_on = home.appliance.light.zone.hue.state.forced.on.State
        self.forced_off = home.appliance.light.zone.hue.state.forced.off.State

        super(State, self).__init__(events, events_disabled)
