# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.attribute import mixin
from home.appliance.socket.presence.christmas.state.forced.off import (
    callable as forced_off_callable,
)
from home.appliance.socket.presence.christmas.state import State as Parent


class Mixin(object):
    def init_callables(self):
        callables = {
            type(
                home.event.holiday.season.Event.Over
            ): forced_off_callable.Natural(reset=self.reset, base=self.base),
            type(home.event.presence.Event.On): forced_off_callable.Natural(
                reset=self.reset, base=self.base
            ),
            type(
                home.event.sun.brightness.Event.Bright
            ): forced_off_callable.Natural(reset=self.reset, base=self.base),
            self.forced_enum: forced_off_callable.Forced(
                reset=self.reset, base=self.base
            ),
        }

        self._callables.update(callables)

        super(Mixin, self).init_callables()


class State(mixin.IsOff, Mixin, Parent):

    VALUE = "Forced Off"

    def __init__(self, events=None, events_disabled=None):
        self.reset = home.appliance.socket.presence.christmas.state.off.State
        self.base = home.appliance.socket.presence.christmas.state.on.State

        super(State, self).__init__(events, events_disabled)
