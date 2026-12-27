# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, List, Tuple

if TYPE_CHECKING:
    import home

from home.scheduler.trigger.protocol import Trigger as ProtocolTrigger
from home.scheduler.trigger.protocol.delay.own_events import Trigger as Parent
from home.scheduler.delivery import Delivery


class Trigger(Parent):
    """
    Like ``protocol.delay.own_events``, and a protocol trigger of ``unless
    before triggered performers`` cancels the pending timer. A motion sensor
    sends *off* when it stops seeing someone and *on* when it sees them again:
    the light goes off 10 seconds after *off*, unless *on* comes first.

    Example::

        kind: schedule
        name: "presence off from the entrance"
        type: protocol.delay.cancellable
        for groups: ["zone light commands"]
        notify events:
          - !home.event.presence.Event.Off
        when triggered performers: "entrance motion off"
        and timeout expires: 10
        unless before triggered performers: "entrance motion on"

    >>> import home
    >>> class PT(home.protocol.Trigger):
    ...     def is_triggered(self):
    ...         return True
    ...     @property
    ...     def events(self):
    ...         return []
    ...     def make(self):
    ...         ...
    ...     def make_from(cls, msg):
    ...         ...
    >>> p = home.Performer("pippo", home.appliance.light.zone.Appliance("a light", []), [], [])
    >>> t = Trigger("presence off", [home.event.presence.Event.Off], PT(object), 10)
    >>> [(_, timer)] = t.fork(p)
    >>> timer.is_enabled
    True
    >>> t.cancel(p)
    >>> timer.is_enabled
    False

    Cancelling with no pending timer does nothing:

    >>> t.cancel(p)
    """

    def cancel(self, performer: home.Performer) -> None:
        """
        Disable the pending timer for *performer*, if any.

        :param performer: the performer whose pending timer is cancelled
        """
        self._delay.cancel(performer)


class Canceller(ProtocolTrigger):
    """
    A scheduler trigger, activated by its protocol trigger, that cancels
    the pending timers of the given cancellable delay *triggers* instead
    of delivering events.

    It carries no events, so :py:class:`home.Process` only calls its
    :py:meth:`fork`, which does the cancelling.

    >>> import home
    >>> class PT(home.protocol.Trigger):
    ...     def is_triggered(self):
    ...         return True
    ...     @property
    ...     def events(self):
    ...         return []
    ...     def make(self):
    ...         ...
    ...     def make_from(cls, msg):
    ...         ...
    >>> p = home.Performer("pippo", home.appliance.light.zone.Appliance("a light", []), [], [])
    >>> t = Trigger("presence off", [home.event.presence.Event.Off], PT(object), 10)
    >>> [(_, timer)] = t.fork(p)
    >>> c = Canceller("presence off", PT(object), [t])
    >>> c.events
    []
    >>> c.fork(p)
    []
    >>> timer.is_enabled
    False
    """

    def __init__(
        self,
        name: str,
        protocol_trigger: home.protocol.Trigger,
        triggers: Iterable[Trigger],
    ):
        """
        :param name: human-readable trigger name, the same as *triggers*'
            so that it is scheduled for the same performers
        :param protocol_trigger: the protocol trigger that cancels the timers
        :param triggers: the cancellable delay triggers to cancel
        """
        super(Canceller, self).__init__(name, [], protocol_trigger)
        self._triggers = list(triggers)

    def fork(
        self, performer: home.Performer
    ) -> List[Tuple[home.Performer, "home.scheduler.Trigger"]]:
        """
        Cancel the pending timers of *performer* and fork nothing.

        :param performer: the performer whose pending timers are cancelled
        :return: an empty list
        """
        for trigger in self._triggers:
            trigger.cancel(performer)
        return []

    def deliveries(self) -> List[Delivery]:
        """Nothing: it cancels the pending timers of its triggers
        (:py:attr:`triggers`)."""
        return []

    @property
    def triggers(self) -> List[Trigger]:
        """The triggers whose pending timers it cancels."""
        return self._triggers
