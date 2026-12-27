# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.attribute import mixin
from home.appliance.socket.presence.christmas.state.forced.off import Mixin
from home.appliance.socket.presence.christmas.effect.state import (
    State as Parent,
)


class State(mixin.IsOff, Mixin, Parent):
    """
    Forced Off from the switch: no effect.
    """

    VALUE = "Forced Off"

    def __init__(self, events=None, events_disabled=None):
        self.reset = (
            home.appliance.socket.presence.christmas.effect.state.off.State
        )
        self.base = (
            home.appliance.socket.presence.christmas.effect.state.on.State
        )

        super(State, self).__init__(events, events_disabled)
