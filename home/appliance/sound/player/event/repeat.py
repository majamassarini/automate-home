# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home


class Event(home.event.Enum):
    """
    What a sound player plays again once its playlist ends, in every
    state: nothing (Off), the whole playlist (All) or the same track (One)

    >>> import home
    >>> home.appliance.sound.player.event.repeat.Event.All.value
    'All'
    """

    Off = "Off"
    All = "All"
    One = "One"
