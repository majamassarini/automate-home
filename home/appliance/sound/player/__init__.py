# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices


from home.appliance import Appliance as Parent
from home.appliance.sound.player import event
from home.appliance.sound.player import state


class Appliance(Parent):
    """
    A music player that follows the household's sleep. When the occupant
    wakes up (``sleepiness.Awake``) it fades in, and when they fall asleep
    while it plays, it fades out; ``elapsed.On`` ends each fade. The user can
    force a playlist at a fixed volume (Forced On), a playlist that follows
    the time of day (Forced Circadian Rhythm), or silence (Forced Off, which
    also skips the morning's fade in). Forced on while the occupant is
    sleepy, it plays at the sleepy volume instead (Sleepy Forced On).

    A player can instead **greet** whoever gets up. While ``greeting.On`` (set
    per player and per morning by the configuration), ``Awake`` doesn't start
    a fade in: the player enters Greeting once someone is up (``presence.On``)
    and it hasn't played yet (``elapsed.Off``), whichever arrives last.
    Greeting has no end of its own: ``greeting.Off``, ``forced.Off`` or
    ``presence.Off`` ends it.

    - Off → Fade In on ``sleepiness.Awake`` only if the fade hasn't run yet
      (``elapsed.Off``) and ``greeting.Off``.
    - ``forced.On`` goes to Sleepy Forced On if the occupant is sleepy, to
      Forced On otherwise; ``sleepiness.Awake`` and ``sleepiness.Sleepy`` move
      between the two.
    - Falling asleep (``sleepiness.Asleep``) while it plays starts a Fade Out
      if someone is at home.
    - Unforcing Forced On, Sleepy Forced On or Forced Circadian Rhythm lands in
      Off without replaying the kept events, so an ``Awake`` kept from the
      morning doesn't restart the fade in. Unforcing Forced Off recomputes the
      natural state: Off, Fade In or Greeting.
    - Fade In and Greeting ignore ``forced.On`` and ``forced.CircadianRhythm``,
      because the device echoes its own play as a forced On.

    The playlist and the volume each state plays:

    - Forced On, Greeting: ``playlist`` and ``volume``; Greeting ramps from
      ``fade_in.volume`` to ``volume`` as ``fade_in.volume_scale`` goes from 0
      to 100;
    - Sleepy Forced On: ``playlist`` and ``sleepy_volume``, played at
      ``volume_scale`` percent (default 100), to fade it out without losing
      the sleepy volume;
    - Forced Circadian Rhythm: ``volume``, and the playlist of the current
      ``user`` (A, B or C) among ``forced.circadian_rhythm.playlist_a``,
      ``_b`` and ``_c``, which a schedule changes during the day;
    - Fade In: ``fade_in.playlist`` and ``fade_in.volume``, played at
      ``fade_in.volume_scale`` percent: increasing percentages step the fade
      up;
    - Fade Out: ``fade_out.playlist`` and ``fade_out.volume``, played at
      ``fade_out.volume_scale`` percent: decreasing percentages step it down.

    Whether each state shuffles its playlist, so the same state plays the
    same way whatever reached it, a button or the web UI:

    - Off, Forced Off, Forced On, Greeting: ``shuffle`` (default Off);
    - Sleepy Forced On: ``sleepy_shuffle`` (default Off);
    - Forced Circadian Rhythm: ``forced.circadian_rhythm.shuffle`` (default On);
    - Fade In: ``fade_in.shuffle``, Fade Out: ``fade_out.shuffle`` (default Off).

    ``repeat`` is the same in every state: what is played again once the
    playlist ends, Off, All (the default) or One.

    Default state: **Off**.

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
