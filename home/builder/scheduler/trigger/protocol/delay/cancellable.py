# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import logging

from home.builder.scheduler.trigger.protocol.delay.own_events import (
    Builder as Parent,
)
from home.scheduler.trigger.protocol.delay.cancellable import (
    Canceller,
    Trigger,
)


class Builder(Parent):
    """
    Build a :py:class:`home.scheduler.trigger.protocol.delay.cancellable.Trigger`
    for each trigger of the ``when triggered performers``, and a
    :py:class:`home.scheduler.trigger.protocol.delay.cancellable.Canceller`
    for each trigger of the ``unless before triggered performers``.

    Like ``protocol.delay.own_events.Trigger``, the events are given with
    ``notify events`` and the protocol trigger's events are not added.

    They share the same name, so the schedule of that name binds all of
    them to the same performers: the first start a timer, the second
    cancel it.

    >>> import home
    >>> class T(home.protocol.Trigger):
    ...     def __init__(self):
    ...         self._label = "Trigger"
    ...     @classmethod
    ...     def make_from_yaml(cls):
    ...         return T()
    ...     @classmethod
    ...     def make_from(cls, msg):
    ...         pass
    ...     def make_new_state_from(self, another_description, old_state):
    ...         pass
    ...     def is_triggered(self, another_description):
    ...         pass
    ...     @property
    ...     def events(self):
    ...         return []
    >>> map = {
    ... "name": "presence off da interno ingresso",
    ... "notify events": [home.event.presence.Event.Off],
    ... "when triggered performers": "sensor off",
    ... "and timeout expires": 10,
    ... "unless before triggered performers": "sensor on",
    ... }
    >>> l = home.builder.scheduler.trigger.protocol.delay.cancellable.Builder()._run(map,
    ...       {
    ...        "sensor off": home.Performers([home.Performer("off", None, [], [T()])]),
    ...        "sensor on": home.Performers([home.Performer("on", None, [], [T()])]),
    ...       }
    ...     )
    >>> [type(t).__name__ for t in l]
    ['Trigger', 'Canceller']
    >>> [t.name for t in l]
    ['presence off da interno ingresso', 'presence off da interno ingresso']
    >>> p = home.Performer("a light", None, [], [])
    >>> [(_, timer)] = l[0].fork(p)
    >>> l[1].fork(p)
    []
    >>> timer.is_enabled
    False
    """

    TAG_NAME = "protocol.delay.cancellable.Trigger"

    @property
    def trigger(self):
        return Trigger

    def _run(self, mapping, group_of_performers):
        triggers = super(Builder, self)._run(mapping, group_of_performers)
        try:
            performers = group_of_performers[
                mapping["unless before triggered performers"]
            ]
        except KeyError as e:
            logging.getLogger(__name__).error(e)
            return triggers
        cancellers = [
            Canceller(mapping["name"], protocol_trigger, triggers)
            for protocol_trigger in performers.triggers
        ]
        return triggers + cancellers
