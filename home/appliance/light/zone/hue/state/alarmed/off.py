# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.attribute import mixin
from home.appliance.light.zone.hue.state import State as Parent
from home.appliance.light.zone.state.alarmed.off import Mixin


class State(Mixin, mixin.IsAlarmed, mixin.IsOff, Parent):
    """
    The off phase of an alarmed light blinking: the light is off.
    """

    VALUE = "Alarmed Off"

    def __init__(self, events=None, events_disabled=None):
        self.on = home.appliance.light.zone.hue.state.on.State
        self.off = home.appliance.light.zone.hue.state.off.State
        self.alarmed_on = home.appliance.light.zone.hue.state.alarmed.on.State
        self.forced_on = home.appliance.light.zone.hue.state.forced.on.State
        self.forced_off = home.appliance.light.zone.hue.state.forced.off.State

        super(State, self).__init__(events, events_disabled)
