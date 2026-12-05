# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2026  Maja Massarini

import home
from home.appliance.attribute import mixin
from home.appliance.light import event
from home.appliance.light.zone.hue.state import State as Parent
from home.appliance.light.zone.state.alarmed.on import Mixin


class State(
    mixin.HueSaturationColorMode, Mixin, mixin.IsAlarmed, mixin.IsOn, Parent
):
    """
    Someone was detected while the zone is armed: it uses the alarm values,
    the color of the alarm hue and saturation.
    """

    VALUE = "Alarmed On"

    BRIGHTNESS_EVENT = event.alarm.brightness.Event
    HUE_EVENT = event.alarm.hue.Event
    SATURATION_EVENT = event.alarm.saturation.Event

    def __init__(self, events=None, events_disabled=None):
        self.on = home.appliance.light.zone.hue.state.on.State
        self.off = home.appliance.light.zone.hue.state.off.State
        self.alarmed_off = (
            home.appliance.light.zone.hue.state.alarmed.off.State
        )
        self.forced_on = home.appliance.light.zone.hue.state.forced.on.State
        self.forced_off = home.appliance.light.zone.hue.state.forced.off.State

        super(State, self).__init__(events, events_disabled)
