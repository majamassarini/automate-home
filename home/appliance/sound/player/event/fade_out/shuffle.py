# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home


class Event(home.event.Enum):
    """
    Whether a sound player fading out plays its playlist in random order

    >>> import home
    >>> home.appliance.sound.player.event.fade_out.shuffle.Event.On.value
    'On'
    """

    On = "On"
    Off = "Off"
