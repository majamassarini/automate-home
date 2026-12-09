# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini


from home.appliance import Appliance as Parent
from home.appliance.sound.player import event
from home.appliance.sound.player import state


class Appliance(Parent):
    """
    A sound player wich can be forced by the user in **two** different states.

      - It can follow *circadian rhythm* events when in a **forced circadian rhythm** state.
        A scheduler trigger will notify *circadian rhythm playlist events* during the day
        making the sound player adjusting the played playlist.
        The playlists, when in a circadian rhythm state, could be associated to three different users: A, B, C.
        A user will choose which are the associated playlist he wants to listen to.
      - It can have an almost *fixed* playlist and volume when in a **forced on** state.
        The playlist and volume will be adjusted only by the user.
        If the user is supposed to be sleepy while forced on, the sound player moves to a
        **sleepy forced on** state instead, keeping the same fixed playlist but using the
        *sleepy volume* in place of the regular one.

    The system puts the sound player in a **fade in** state when its time to wake up the user.

    The system puts the sound player in a **greeting** state, instead, when it greets whoever gets up:
    while *greeting* is on, the sound player waits for someone to be up rather than waking them,
    then plays the regular playlist ramping from the *fade in volume* to the regular *volume*.
    A greeting has no end of its own: the greeting window closes (*greeting* off), the user forces
    it off, or nobody is there any more.

    The system puts the sound player in a **fade out** state if the sound player is forced on or forced in a circadian
    rhythm state and its time for the user to go to bed.


    This sound player model reacts to the following events:

    - **home.appliance.sound.player.event.forced.Event**: tells the system a user turned in a forced
      **on/circadian rhythm** state the sound player.

      - *home.appliance.light.event.forced.Event.On* -> the system will put the sound player in a *forced on* state.
      - *home.appliance.light.event.forced.Event.CircadianRhythm* -> the system will put the sound player in a
        *forced circadian rhythm* state.
      - *home.appliance.light.event.forced.Event.Off* -> the system will put the sound player in a *forced off* state which is
        an *off* state.

    - **home.event.presence.Event**: tells the system someone *could/could not* being using the sound player

      - *home.event.presence.Event.On* -> the system will put the sound player in a *greeting* state, if it
        greets whoever gets up this morning and hasn't played yet; otherwise it will do nothing.
      - *home.event.presence.Event.Off* -> the system will un-force a forced sound player because
        nobody is supposed to be using it.

    - **home.event.sleepiness.Event.(Asleep|Awake|Sleepy)**: tells the system if the user should be *asleep/awake/sleepy*

      - *home.event.sleepiness.Event.Asleep* -> the system will put the sound player in a *fade out* state if already
        forced on or forced circadian rhythm.
      - *home.event.sleepiness.Event.Awake* -> the system will put the sound player in a *fade in* state.
      - *home.event.sleepiness.Event.Sleepy* -> the system will put a forced on sound player in a *sleepy forced on*
        state, where the *sleepy volume* is used in place of the regular one. From there, an *Awake* event moves it
        back to the regular *forced on* state and an *Asleep* event moves it to a *fade out* state.

    - **home.event.user.Event.(A|B|C)**: tells the system which *user profile use*, when in a
      *forced circadian rhythm* state

    - **home.appliance.sound.player.event.playlist.Event**: tells the system the playlist to be used,
      when the sound player is in a *forced on* state

    - **home.appliance.sound.player.event.volume.Event**: tells the system the volume to be used,
      when the sound player is in a *forced on/circadian rhythm* state

    - **home.appliance.sound.player.event.sleepy_volume.Event**: tells the system the volume to be used,
      when the sound player is in a *forced on/circadian rhythm* state and the user is supposed to be sleepy,
      like in the evening.

    - **home.appliance.sound.player.event.volume_scale.Event**: tells the system the percentage of the
      *sleepy volume* actually played when the sound player is in a *sleepy forced on* state (default 100).
      Sending decreasing percentages fades the player out without losing its *sleepy volume*;
      sending 100 restores it. A volume change reported by the device is rescaled into the *sleepy volume*.

    - **home.appliance.sound.player.event.play_mode.Event.(Normal|RepeatAll|RepeatOne|Shuffle|ShuffleNoRepeat|ShuffleRepeatOne)**:
      tells the system the play mode (repeat, shuffle) to be used when the sound player is in a *forced on* state
      (default *RepeatAll*). Each state that plays has its own play mode event:
      *home.appliance.sound.player.event.sleepy_play_mode.Event* for the *sleepy forced on* state (default *RepeatAll*),
      *home.appliance.sound.player.event.forced.circadian_rhythm.play_mode.Event* for the *forced circadian rhythm*
      state (default *Shuffle*), *home.appliance.sound.player.event.fade_in.play_mode.Event* and
      *home.appliance.sound.player.event.fade_out.play_mode.Event* for the *fade in* and *fade out* states
      (default *RepeatAll*).

    - **home.appliance.sound.player.event.group.Event**: tells the system the name of the player this one
      plays together with (the group coordinator), in any state. An empty name (the default) means the
      player plays on its own.

    - **home.appliance.sound.player.event.forced.circadian_rhythm.playlist_a.Event**: tells the system the playlist
      to be used for user A, when the sound player is in a *forced circadian rhythm* state

    - **home.appliance.sound.player.event.forced.circadian_rhythm.playlist_b.Event**: tells the system the playlist
      to be used for user B, when the sound player is in a *forced circadian rhythm* state

    - **home.appliance.sound.player.event.forced.circadian_rhythm.playlist_c.Event**: tells the system the playlist
      to be used for user C, when the sound player is in a *forced circadian rhythm* state

    - **home.appliance.sound.player.event.fade_in.playlist.Event**: tells the system the playlist to be used,
      when the sound player is in a *fade in* state

    - **home.appliance.sound.player.event.fade_in.volume.Event**: tells the system the volume to be used,
      when the sound player is in a *fade in* state

    - **home.appliance.sound.player.event.fade_in.volume_scale.Event**: tells the system the percentage of the
      *fade in volume* actually played when the sound player is in a *fade in* state (default 100).
      Sending increasing percentages steps the fade in up to its *fade in volume*.
      In a *greeting* state it tells how far the volume has ramped from the *fade in volume* (0) to the
      regular *volume* (100).

    - **home.appliance.sound.player.event.greeting.Event**: tells the system whether, this morning, the sound
      player greets whoever gets up instead of waking them up

      - *home.appliance.sound.player.event.greeting.Event.On* -> an *off* sound player moves to a *greeting*
        state once someone is up (*presence on*) and it hasn't played yet (*elapsed off*); an *awake* event
        doesn't start a *fade in*.
      - *home.appliance.sound.player.event.greeting.Event.Off* -> an *awake* event starts a *fade in*; a
        sound player in a *greeting* state moves to the *off* state, while any other state ignores it.

    - **home.appliance.sound.player.event.fade_out.playlist.Event**: tells the system the playlist to be used,
      when the sound player is in a *fade out* state

    - **home.appliance.sound.player.event.fade_out.volume.Event**: tells the system the volume to be used,
      when the sound player is in a *fade out* state

    - **home.appliance.sound.player.event.fade_out.volume_scale.Event**: tells the system the percentage of the
      *fade out volume* actually played when the sound player is in a *fade out* state (default 100).
      Sending decreasing percentages steps the fade out down from its *fade out volume*.


    Final states:

    - **Forced on**
    - **Sleepy forced on**
    - **Forced circadian rhythm**
    - **Fade in**
    - **Greeting**
    - **Fade out**
    - **Off**

    Default state is **Off**.

    >>> import home
    >>> p = home.appliance.sound.player.Appliance("a player", [])
    >>> old, new = p.notify(home.appliance.sound.player.event.forced.Event.On)
    >>> old.compute()
    'Off'
    >>> new.compute()
    'Sleepy Forced On'
    >>> old, new = p.notify(home.appliance.sound.player.event.forced.Event.Not)
    >>> new.compute()
    'Off'
    """

    def _init_state(self):
        return state.off.State()
