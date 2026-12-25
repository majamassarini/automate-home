# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.builder.scheduler.trigger.protocol.delay import Builder as Parent
from home.scheduler.trigger.protocol.delay.own_events import Trigger


class Builder(Parent):
    """
    Build a :py:class:`home.scheduler.trigger.protocol.delay.own_events.Trigger`.

    The events are given with ``notify events`` (not ``notify more
    events``): they are exactly the events delivered when the timer
    expires, the protocol trigger's events are not added.

    >>> import home
    >>> class T(home.protocol.Trigger):
    ...     def __init__(self):
    ...         self._label = "Trigger"
    ...     @classmethod
    ...     def make_from_yaml(cls):
    ...         return Trigger()
    ...     @classmethod
    ...     def make_from(cls, msg):
    ...         pass
    ...     def make_new_state_from(self, another_description, old_state):
    ...         pass
    ...     def is_triggered(self, another_description):
    ...         pass
    ...     @property
    ...     def events(self):
    ...         return [home.appliance.sound.player.event.forced.Event.On]
    >>> map = {
    ... "name": "turn the player off after 1 hour",
    ... "notify events": [home.appliance.sound.player.event.forced.Event.Off],
    ... "when triggered performers": "force on player",
    ... "and timeout expires": 3600,
    ... }
    >>> p = home.Performer("a performer", None, [], [T()])
    >>> l = home.builder.scheduler.trigger.protocol.delay.own_events.Builder()._run(map,
    ...       {"force on player": home.Performers([p])}
    ...     )
    >>> len(l)
    1
    >>> [(_, timer)] = l[0].fork(p)
    >>> [e.value for e in timer.events]
    ['Off']
    """

    TAG_NAME = "protocol.delay.own_events.Trigger"

    @property
    def trigger(self):
        return Trigger

    def _build_kwargs(self, mapping):
        return {
            "name": mapping["name"],
            "events": mapping["notify events"],
            "timeout_seconds": mapping["and timeout expires"],
        }
