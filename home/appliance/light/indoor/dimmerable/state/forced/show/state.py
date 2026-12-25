# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.attribute import mixin
from home.appliance.light import event
from home.appliance.light.indoor.dimmerable.state.forced.show import (
    callable as forced_show,
)
from home.appliance.light.indoor.dimmerable.state import State as Parent


class Mixin(object):
    def init_callables(self):
        callables = {
            type(home.event.presence.Event.On): forced_show.Presence(
                reset=self.reset, base=self.base
            ),
            type(
                home.event.sun.brightness.Event.Bright
            ): forced_show.Brightness(reset=self.reset, base=self.base),
            self.forced_enum: forced_show.Forced(
                reset=self.reset,
                base=self.base,
                forced_circadian_rhythm=self.forced_circadian_rhythm,
                forced_lux_balance=self.forced_lux_balance,
                forced_on=self.forced_on,
            ),
        }

        self._callables.update(callables)

        super(Mixin, self).init_callables()


class State(
    mixin.IsOn,
    mixin.IsShowing,
    mixin.IsNotCircadianRhythm,
    mixin.IsNotLuxBalancing,
    Mixin,
    Parent,
):

    VALUE = "Forced Show"
    BRIGHTNESS_EVENT = event.show.starting_brightness.Event

    def __init__(self, events=None, events_disabled=None):
        self.reset = home.appliance.light.indoor.dimmerable.state.off.State
        self.base = home.appliance.light.indoor.dimmerable.state.off.State
        self.forced_circadian_rhythm = (
            home.appliance.light.indoor.dimmerable.state.forced.circadian_rhythm.State
        )
        self.forced_lux_balance = (
            home.appliance.light.indoor.dimmerable.state.forced.lux_balance.State
        )
        self.forced_on = (
            home.appliance.light.indoor.dimmerable.state.forced.on.State
        )

        super(State, self).__init__(events, events_disabled)
