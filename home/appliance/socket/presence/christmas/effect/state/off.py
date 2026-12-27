# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.attribute import mixin
from home.appliance.socket.presence.christmas.state.off import Mixin
from home.appliance.socket.presence.christmas.effect.state import (
    State as Parent,
)


class State(Mixin, mixin.IsOff, Parent):
    """
    Off: no effect.
    """

    def __init__(self, events=None, events_disabled=None):
        self.on = (
            home.appliance.socket.presence.christmas.effect.state.on.State
        )
        self.forced_on = (
            home.appliance.socket.presence.christmas.effect.state.forced.on.State
        )
        self.forced_off = (
            home.appliance.socket.presence.christmas.effect.state.forced.off.State
        )

        super(State, self).__init__(events, events_disabled)
