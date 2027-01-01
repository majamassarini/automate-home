# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance import attribute
from home.appliance.sound.player import event
from home.appliance.sound.player.state import State as Parent
from home.appliance.sound.player.state.forced.circadian_rhythm import (
    callable as _callable,
)


class Mixin(object):
    def init_callables(self):
        callables = {
            type(home.event.sleepiness.Event.Awake): _callable.Sleepiness(
                fade_out=self.fade_out
            ),
            type(home.event.presence.Event.Off): _callable.Presence(
                reset=self.reset, base=self.base
            ),
            self.forced_enum: _callable.Forced(
                base=self.base,
                forced_on=self.forced_on,
                forced_off=self.forced_off,
            ),
        }

        self._callables.update(callables)

        super(Mixin, self).init_callables()


class State(
    Mixin,
    attribute.mixin.IsOn,
    attribute.mixin.IsNotFading,
    attribute.mixin.IsCircadianRhythm,
    Parent,
):

    VALUE = "Forced Circadian Rhythm"

    VOLUME_EVENT = event.volume.Event
    PLAYLIST_EVENT = None
    SHUFFLE_EVENT = event.forced.circadian_rhythm.shuffle.Event

    def __init__(self, events=None, events_disabled=None):
        self.reset = home.appliance.sound.player.state.off.State
        self.base = home.appliance.sound.player.state.off.State
        self.forced_on = home.appliance.sound.player.state.forced.on.State
        self.forced_off = home.appliance.sound.player.state.forced.off.State
        self.forced_circadian_rhythm = (
            home.appliance.sound.player.state.forced.circadian_rhythm.State
        )
        self.fade_out = home.appliance.sound.player.state.fade_out.State

        super(State, self).__init__(events, events_disabled)

    @attribute.mixin.Playlist.playlist.getter  # type: ignore[attr-defined]
    def playlist(self) -> str:
        lookup = None
        if home.event.user.Event.A in self.events:  # type: ignore[attr-defined, operator]
            lookup = (
                home.appliance.sound.player.event.forced.circadian_rhythm.playlist_a.Event
            )
        elif home.event.user.Event.B in self.events:  # type: ignore[attr-defined]
            lookup = (
                home.appliance.sound.player.event.forced.circadian_rhythm.playlist_b.Event  # type: ignore[assignment]
            )
        elif home.event.user.Event.C in self.events:  # type: ignore[attr-defined]
            lookup = (
                home.appliance.sound.player.event.forced.circadian_rhythm.playlist_c.Event  # type: ignore[assignment]
            )
        if lookup:
            for klass, obj in self._events.items():  # type: ignore[attr-defined]
                if klass == lookup:
                    return obj.value
        return "None was found"
