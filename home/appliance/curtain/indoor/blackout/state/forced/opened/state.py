# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home

from home.appliance.attribute import mixin
from home.appliance.curtain.indoor.blackout.state.forced.opened import (
    callable as forced_opened_callable,
)
from home.appliance.curtain.indoor.blackout.state import State as Parent


class Mixin(object):
    def init_callables(self):
        callables = {
            type(
                home.event.sleepiness.Event.Awake
            ): forced_opened_callable.Sleepiness(
                base=self.base, reset=self.reset
            ),
            type(
                home.event.sun.twilight.civil.Event.Sunrise
            ): forced_opened_callable.SunTwilight(
                base=self.base, reset=self.reset
            ),
            self.forced_enum: forced_opened_callable.Forced(
                base=self.base, reset=self.reset
            ),
        }

        self._callables.update(callables)

        super(Mixin, self).init_callables()


class State(Mixin, mixin.IsOpened, Parent):

    VALUE = "Forced Opened"

    def __init__(self, events=None, events_disabled=None):
        self.reset = home.appliance.curtain.indoor.blackout.state.opened.State
        self.base = home.appliance.curtain.indoor.blackout.state.opened.State

        super(State, self).__init__(events, events_disabled)
