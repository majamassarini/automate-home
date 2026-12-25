# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.event import Str


class Event(Str):
    """
    An event carrying a playlist

    >>> Event("a wonderful playlist")
    Playlist: a wonderful playlist
    """

    def __init__(self, value: str):
        super(Event, self).__init__(value)
        self._str = "Playlist: {}"
