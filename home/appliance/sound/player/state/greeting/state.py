# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance import attribute
from home.appliance.sound.player import event
from home.appliance.sound.player.state import State as Parent
from home.appliance.sound.player.state.greeting import callable as _callable


class Mixin(object):
    def init_callables(self):
        callables = {
            type(home.event.presence.Event.Off): _callable.Presence(
                off=self.off
            ),
            type(event.greeting.Event.Off): _callable.Greeting(off=self.off),
            self.forced_enum: _callable.Forced(
                forced_off=self.forced_off,
            ),
        }
        self._callables.update(callables)
        super(Mixin, self).init_callables()


class State(
    Mixin,
    attribute.mixin.IsOn,
    attribute.mixin.IsFading,
    attribute.mixin.IsNotCircadianRhythm,
    attribute.mixin.InterpolatedVolume,
    Parent,
):
    """
    Someone is up: the sound player plays the regular playlist, ramping from
    the *fade in volume* to the regular *volume* as the *fade in volume
    scale* goes from 0 to 100.

    It has no end of its own: the greeting window closes, the user forces it
    off, or nobody is there any more.

    >>> import home
    >>> event = home.appliance.sound.player.event
    >>> greeting = home.appliance.sound.player.state.greeting.State()
    >>> greeting.compute()
    'Greeting'
    >>> greeting.next(event.forced.Event.On).compute()
    'Greeting'
    >>> greeting.next(home.event.elapsed.Event.On).compute()
    'Greeting'
    >>> greeting.next(event.greeting.Event.Off).compute()
    'Off'
    >>> greeting.next(event.forced.Event.Off).compute()
    'Forced Off'
    >>> greeting.next(home.event.presence.Event.Off).compute()
    'Off'
    """

    VALUE = "Greeting"
    STARTING_VOLUME_EVENT = event.fade_in.volume.Event
    VOLUME_EVENT = event.volume.Event
    VOLUME_SCALE_EVENT = event.fade_in.volume_scale.Event
    PLAYLIST_EVENT = event.playlist.Event
    SHUFFLE_EVENT = event.shuffle.Event

    def __init__(self, events=None, events_disabled=None):
        self.off = home.appliance.sound.player.state.off.State
        self.forced_off = home.appliance.sound.player.state.forced.off.State
        super(State, self).__init__(events, events_disabled)
