# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home import event as home_event
from home.appliance import attribute
from home.appliance.sound.player import event
from home.appliance.state import State as Parent
from home.appliance.callable import DoNothing


class FadeInPlaylist(DoNothing):
    pass


class FadeInVolume(DoNothing):
    pass


class FadeOutPlaylist(DoNothing):
    pass


class FadeOutVolume(DoNothing):
    pass


class FadeInVolumeScale(DoNothing):
    pass


class FadeOutVolumeScale(DoNothing):
    pass


class CircadianPlaylistC(DoNothing):
    pass


class CircadianPlaylistB(DoNothing):
    pass


class CircadianPlaylistA(DoNothing):
    pass


class Playlist(DoNothing):
    pass


class Shuffle(DoNothing):
    pass


class SleepyShuffle(DoNothing):
    pass


class FadeInShuffle(DoNothing):
    pass


class FadeOutShuffle(DoNothing):
    pass


class CircadianShuffle(DoNothing):
    pass


class Repeat(DoNothing):
    pass


class User(DoNothing):
    pass


class Volume(DoNothing):
    pass


class SleepyVolume(DoNothing):
    pass


class VolumeScale(DoNothing):
    pass


class Elapsed(DoNothing):
    pass


class Presence(DoNothing):
    pass


class Sleepiness(DoNothing):
    pass


class Greeting(DoNothing):
    pass


class Mixin(object):
    def init_callables(self):
        callables = {
            type(event.fade_in.playlist.Event("unknown")): FadeInPlaylist(),
            type(event.fade_in.volume.Event(20)): FadeInVolume(),
            type(event.fade_out.playlist.Event("unknown")): FadeOutPlaylist(),
            type(event.fade_out.volume.Event(20)): FadeOutVolume(),
            type(event.fade_in.volume_scale.Event(100)): FadeInVolumeScale(),
            type(event.fade_out.volume_scale.Event(100)): FadeOutVolumeScale(),
            type(
                event.forced.circadian_rhythm.playlist_c.Event("unknown")
            ): CircadianPlaylistC(),
            type(
                event.forced.circadian_rhythm.playlist_b.Event("unknown")
            ): CircadianPlaylistB(),
            type(
                event.forced.circadian_rhythm.playlist_a.Event("unknown")
            ): CircadianPlaylistA(),
            type(event.playlist.Event("unknown")): Playlist(),
            type(event.shuffle.Event.Off): Shuffle(),
            type(event.sleepy_shuffle.Event.Off): SleepyShuffle(),
            type(event.fade_in.shuffle.Event.Off): FadeInShuffle(),
            type(event.fade_out.shuffle.Event.Off): FadeOutShuffle(),
            type(
                event.forced.circadian_rhythm.shuffle.Event.Off
            ): CircadianShuffle(),
            type(event.repeat.Event.All): Repeat(),
            type(event.volume.Event(30)): Volume(),
            type(event.sleepy_volume.Event(10)): SleepyVolume(),
            type(event.volume_scale.Event(100)): VolumeScale(),
            type(home_event.user.Event.A): User(),
            type(home_event.elapsed.Event.Off): Elapsed(),
            type(home_event.sleepiness.Event.Awake): Sleepiness(),
            type(home_event.presence.Event.Off): Presence(),
            type(event.greeting.Event.Off): Greeting(),
        }

        self._callables.update(callables)

        super(Mixin, self).init_callables()


class State(
    Parent,
    Mixin,
    attribute.mixin.Volume,
    attribute.mixin.Playlist,
    attribute.mixin.Shuffle,
    attribute.mixin.Repeat,
):
    """
    >>> import home
    >>> state = home.appliance.sound.player.state.off.State()
    >>> state = state.force("On")
    >>> state.compute()
    'Sleepy Forced On'
    >>> state = state.force("Off")
    >>> state.compute()
    'Off'
    """

    DEFAULTS = [
        event.fade_in.playlist.Event("Fade in"),
        event.fade_in.volume.Event(30),
        event.fade_out.playlist.Event("Fade out"),
        event.fade_out.volume.Event(20),
        event.fade_in.volume_scale.Event(100),
        event.fade_out.volume_scale.Event(100),
        event.forced.circadian_rhythm.playlist_c.Event("User C"),
        event.forced.circadian_rhythm.playlist_b.Event("User B"),
        event.forced.circadian_rhythm.playlist_a.Event("User A"),
        event.playlist.Event("Common"),
        event.volume.Event(20),
        event.sleepy_volume.Event(10),
        event.volume_scale.Event(100),
        event.shuffle.Event.Off,
        event.sleepy_shuffle.Event.Off,
        event.fade_in.shuffle.Event.Off,
        event.fade_out.shuffle.Event.Off,
        event.forced.circadian_rhythm.shuffle.Event.On,
        event.repeat.Event.All,
        home_event.user.Event.A,
        home_event.sleepiness.Event.Sleepy,
        home_event.presence.Event.Off,
        home_event.elapsed.Event.Off,
        event.greeting.Event.Off,
        event.forced.Event.Not,
    ]

    REPEAT_EVENT = event.repeat.Event

    @property
    def forced_enum(self):
        return event.forced.Event


from home.appliance.sound.player.state import (
    forced,
    off,
    fade_in,
    fade_out,
    greeting,
)
