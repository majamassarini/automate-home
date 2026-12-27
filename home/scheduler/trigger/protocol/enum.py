# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

import enum
import logging

from home.scheduler.delivery import Delivery, When

from typing import Iterable, List
from apscheduler.triggers.base import BaseTrigger
from home.scheduler.trigger.protocol import Trigger as Parent


class Direction(enum.Enum):
    previous = ("previous",)
    next = ("next",)


class Trigger(Parent, BaseTrigger):
    """
    Steps through the values of an event, one per firing of the protocol
    triggers of ``when triggered performers``: it delivers ``notify more
    events``, the protocol trigger's events, then the value after (``or:
    "next"``) or before (``or: "previous"``) the one it delivered last,
    starting from ``plus selected event``, going round at the end. Here an
    up/down button chooses whose playlist a player plays.

    Example::

        kind: schedule
        name: "choose the next user"
        type: protocol.enum
        for performers: ["player commands"]
        notify more events: []
        plus selected event: !home.event.user.Event.A
        or: "next"
        when triggered performers: "next user button"
    """

    def __init__(
        self,
        name: str,
        events: Iterable[home.Event],
        selected: home.event.Enum,
        direction: str,
        protocol_trigger: home.protocol.Trigger,
    ):
        """
        >>> import home
        >>> class PT(home.protocol.Trigger):
        ...     def is_triggered(self, description):
        ...         return True
        ...     @property
        ...     def events(self):
        ...         return [3]
        ...     def make(self):
        ...         ...
        ...     def make_from(cls, msg):
        ...         ...
        >>> t = Trigger("an enum scheduler trigger", [1, 2], home.event.user.Event.A, 'next', PT(object))
        >>> t.events
        [1, 2, 3, <Event.A: 'A'>]
        >>> r = t.is_triggered(object)
        >>> t.events
        [1, 2, 3, <Event.B: 'B'>]
        >>> r = t.is_triggered(object)
        >>> t.events
        [1, 2, 3, <Event.C: 'C'>]
        >>> r = t.is_triggered(object)
        >>> t.events
        [1, 2, 3, <Event.A: 'A'>]
        >>> t = Trigger("an enum scheduler trigger", [1, 2], home.event.user.Event.A, 'previous', PT(object))
        >>> r = t.is_triggered(object)
        >>> t.events
        [1, 2, 3, <Event.C: 'C'>]

        :param name: the scheduler trigger name
        :param events: events to be notified
        :param selected: an Event taken from a enum list with other Events choices
        :param direction: choose the next or previous Event in the list of enum choices?
        :param protocol_trigger: a protocol trigger
        """
        super(Trigger, self).__init__(name, events, protocol_trigger)
        self._selected = selected
        self._direction = Direction[direction]
        self._logger = logging.getLogger(__name__)

    @property
    def events(self) -> Iterable[home.Event]:  # type: ignore[override]
        lst = super(Trigger, self).events
        lst.append(self._selected)
        return lst

    def __str__(self):
        s = ", enum scheduler trigger: %s" % self._selected
        return super(Trigger, self).__str__() + s

    def _next_or_previous_event(self):
        events = [e for e in self._selected.__class__]
        index = events.index(self._selected)
        if self._direction == Direction.next:
            index = (index + 1) % len(events)
        else:
            index = (index - 1) % len(events)
        return events[index]

    def is_triggered(self, description: home.protocol.Description) -> bool:
        if self._protocol_trigger.is_triggered(description):
            self._selected = self._next_or_previous_event()
            return True
        return False

    def deliveries(self) -> List[Delivery]:
        """Its events, the protocol trigger's, and the next (or previous)
        event of the enum, in turn: the first press sends the one after the
        selected event."""
        choices = list(self._selected.__class__)
        step = 1 if self._direction == Direction.next else -1
        start = choices.index(self._selected)
        own = tuple(self._events) + tuple(self._protocol_trigger.events)
        return [
            Delivery(
                own + (choices[(start + step * turn) % len(choices)],),
                When.IN_TURN,
                armed_by=(self._protocol_trigger,),
            )
            for turn in range(1, len(choices) + 1)
        ]
