# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
A saved appliance, or a history entry, can hold an event that was removed
since (the holiday events christmas, san_silvester and epiphany, replaced by
holiday.season). The appliance is read back without it.
"""

import json
import unittest

import home
from home.redis.gateway.serialization import Decoder, Encoder

REMOVED = {"home.event.Enum": "home.event.holiday.christmas.Event.Eve"}


def _socket():
    return home.appliance.socket.presence.christmas.Appliance(
        "presa", [home.event.presence.Event.On]
    )


class TestRemovedEvent(unittest.TestCase):
    def _saved_with_removed_event(self, disabled):
        saved = json.loads(json.dumps(_socket(), cls=Encoder))
        [state] = saved["home.appliance.socket.presence.christmas.Appliance"][
            "state"
        ].values()
        state["events_disabled" if disabled else "events"].append(REMOVED)
        return json.dumps(saved)

    def test_a_removed_event_is_dropped(self):
        with self.assertLogs(
            "home.redis.gateway.serialization.enumeration", "WARNING"
        ):
            read = json.loads(
                self._saved_with_removed_event(False),
                object_hook=Decoder().run,
            )
        self.assertEqual(list(read.events), list(_socket().events))
        self.assertEqual(read.state.VALUE, "On")

    def test_a_removed_disabled_event_is_dropped(self):
        with self.assertLogs(
            "home.redis.gateway.serialization.enumeration", "WARNING"
        ):
            read = json.loads(
                self._saved_with_removed_event(True),
                object_hook=Decoder().run,
            )
        self.assertEqual(
            list(read.events_disabled), list(_socket().events_disabled)
        )


if __name__ == "__main__":
    unittest.main()
