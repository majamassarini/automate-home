# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2026  Maja Massarini

import home
from home.appliance.attribute import mixin
from home.appliance.light.zone.hue.state import State as Parent
from home.appliance.light.zone.state.forced.on import Mixin


class State(
    mixin.TemperatureColorMode, mixin.IsOn, mixin.IsNotAlarmed, Mixin, Parent
):
    """
    Turned on by the user: it uses the values the user sets,
    white at the user color temperature.
    """

    VALUE = "Forced On"

    def __init__(self, events=None, events_disabled=None):
        self.reset = home.appliance.light.zone.hue.state.off.State
        self.base = home.appliance.light.zone.hue.state.off.State

        super(State, self).__init__(events, events_disabled)
