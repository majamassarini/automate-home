# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The Christmas sockets' state depends on the current season, presence and
darkness only: for every combination of values, delivered in every order,
from every starting combination, the socket ends in the same state.
"""

import itertools
import unittest

import home

SEASON = list(home.event.holiday.season.Event)
PRESENCE = list(home.event.presence.Event)
BRIGHTNESS = list(home.event.sun.brightness.Event)


def expected(season, presence, brightness):
    if season.is_festive:
        return "On"
    if presence != home.event.presence.Event.On:
        return "Off"
    if season == home.event.holiday.season.Event.Time:
        return (
            "On"
            if brightness == home.event.sun.brightness.Event.DeepDark
            else "Off"
        )
    return "On"


class TestTheOrderNeverMatters(unittest.TestCase):
    def check(self, appliance_type):
        combinations = list(itertools.product(SEASON, PRESENCE, BRIGHTNESS))
        for start in combinations:
            for target in combinations:
                for order in itertools.permutations(target):
                    appliance = appliance_type("x", [])
                    for event in start + order:
                        appliance.notify(event)
                    with self.subTest(start=start, order=order):
                        self.assertEqual(
                            appliance.state.VALUE, expected(*target)
                        )

    def test_the_christmas_socket(self):
        self.check(home.appliance.socket.presence.christmas.Appliance)

    def test_the_christmas_socket_with_effects(self):
        self.check(home.appliance.socket.presence.christmas.effect.Appliance)
