# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home


class Event(home.event.Enum):
    """
    Whether this morning the sound player greets whoever gets up, instead of
    waking them up at a fixed time.

    - *On*: a sound player in the *off* state moves to the *greeting* state
      when someone is up (*home.event.presence.Event.On*), and an *awake*
      event doesn't start a *fade in*;
    - *Off*: an *awake* event starts a *fade in*, presence starts nothing,
      and a sound player in the *greeting* state moves to the *off* state
      (any other state ignores it).

    >>> Event.On
    <Event.On: 'On'>
    """

    On = "On"
    Off = "Off"
