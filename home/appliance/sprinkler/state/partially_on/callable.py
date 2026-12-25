# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.callable import Callable


class Enable(Callable):
    def run(self, event, state):
        if event == home.event.enable.Event.Off:
            state = self.get_new_state(state, "off")
        return state


class SunPhase(Callable):
    def run(self, event, state):
        if event == home.event.sun.phase.Event.Sunrise:
            state = self.get_new_state(state, "off")
        return state


class HasRained(Callable):
    def run(self, event, state):
        if event == home.event.rain.in_the_past.Event.On:
            if home.event.rain.forecast.Event.On in state:
                state = self.get_new_state(state, "off")
        else:
            if (
                home.event.rain.forecast.Event.Off in state
                and home.event.rain.Event.No in state
                and home.event.sun.phase.Event.Sunset in state
                and home.event.enable.Event.On in state
            ):
                state = self.get_new_state(state, "on")
        return state


class WillRain(Callable):
    def run(self, event, state):
        if event == home.event.rain.forecast.Event.On:
            if home.event.rain.in_the_past.Event.On in state:
                state = self.get_new_state(state, "off")
        else:
            if (
                home.event.rain.in_the_past.Event.Off in state
                and home.event.rain.Event.No in state
                and home.event.sun.phase.Event.Sunset in state
                and home.event.enable.Event.On in state
            ):
                state = self.get_new_state(state, "on")
        return state


class IsRaining(Callable):
    def run(self, event, state):
        if event == home.event.rain.Event.Gentle:
            state = self.get_new_state(state, "off")
        return state


class Forced(Callable):
    def run(self, event, state):
        if event == state.forced_enum.Off:
            state = self.get_new_state(state, "forced_off")
        elif event == state.forced_enum.On:
            state = state.next(state.forced_enum.Not)
        elif event != state.forced_enum.Not:
            state = state.unforce()
        return state
