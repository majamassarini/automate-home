# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.attribute import mixin
from home.appliance.socket.presence.state.forced.on import (
    callable as forced_on_callable,
)
from home.appliance.socket.presence.state import State as Parent


class Mixin(object):
    def init_callables(self):
        callables = {
            type(home.event.presence.Event.On): forced_on_callable.Presence(
                base=self.base
            ),
            self.forced_enum: forced_on_callable.Forced(base=self.base),
        }

        self._callables.update(callables)

        super(Mixin, self).init_callables()


class State(mixin.IsOn, Mixin, Parent):

    VALUE = "Forced On"

    def __init__(self, events=None, events_disabled=None):
        self.base = home.appliance.socket.presence.state.off.State

        super(State, self).__init__(events, events_disabled)
