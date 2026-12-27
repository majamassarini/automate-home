# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING, List, Tuple

if TYPE_CHECKING:
    import home

from home.scheduler.trigger.protocol.delay import Trigger as Parent
from home.scheduler.delivery import Delivery, When


class Trigger(Parent):
    """
    Delivers ``notify events``, and only those, ``and timeout expires`` seconds
    after one of the protocol triggers of ``when triggered performers`` fires;
    firing again restarts the timer. Use it for a delayed action that changes
    what the protocol trigger did, such as switching off, one hour later, a
    player a button forced on.

    Example::

        kind: schedule
        name: "player off after 1 hour"
        type: protocol.delay.own_events
        for groups: ["player commands"]
        notify events:
          - !home.appliance.sound.player.event.forced.Event.Off
        when triggered performers: "force on player"
        and timeout expires: 3600

    >>> import home
    >>> class PT(home.protocol.Trigger):
    ...     def is_triggered(self):
    ...         return True
    ...     @property
    ...     def events(self):
    ...         return [home.appliance.sound.player.event.forced.Event.On]
    ...     def make(self):
    ...         ...
    ...     def make_from(cls, msg):
    ...         ...
    >>> off = [home.appliance.sound.player.event.forced.Event.Off]

    The parent replays the button's ``On`` after the ``Off``:

    >>> p = home.Performer("pippo", home.appliance.sound.player.Appliance("a player", []), [], [])
    >>> replaying = home.scheduler.trigger.protocol.delay.Trigger("off in 1h", off, PT(object), 3600)
    >>> [(_, timer)] = replaying.fork(p)
    >>> [e.value for e in timer.events]
    ['Off', 'On']

    This trigger delivers ``Off`` alone:

    >>> t = Trigger("off in 1h", off, PT(object), 3600)
    >>> t.events
    []
    >>> [(_, timer)] = t.fork(p)
    >>> [e.value for e in timer.events]
    ['Off']

    Firing the protocol trigger again restarts the timer:

    >>> timer.is_enabled
    True
    >>> [(_, new_timer)] = t.fork(p)
    >>> timer.is_enabled
    False
    >>> new_timer.is_enabled
    True
    """

    def fork(
        self, performer: home.Performer
    ) -> List[Tuple[home.Performer, "home.scheduler.Trigger"]]:
        """
        Create a one-shot resettable trigger carrying only this trigger's
        events, without the protocol trigger's.

        :param performer: the performer to notify when the timer fires
        :return: list containing one ``(performer, resettable_trigger)`` pair
        """
        return self._delay.fork(performer)

    def deliveries(self) -> List[Delivery]:
        """Its events only, when the timeout expires after the protocol
        trigger fires: firing again restarts it."""
        return [
            Delivery(
                tuple(self._delay.events),
                When.FIRES,
                after=self._delay.timeout,
                armed_by=(self._protocol_trigger,),
            )
        ]
