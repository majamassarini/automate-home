# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

import logging

from typing import Iterable, List, Optional, Tuple
from home.scheduler.trigger.state import Trigger as Parent
from home.scheduler.trigger.protocol.delay import Delay
from home.scheduler.delivery import Delivery, When


class Trigger(Parent):
    """
    A scheduler trigger that fires *timeout_seconds* after the appliance
    is in the specified state.

    This trigger itself carries no events (``events`` is always ``[]``);
    when the appliance state matches, :py:meth:`fork` is called to create
    a one-shot :py:class:`date.resettable.Trigger` that fires after the
    configured delay and delivers the actual events.  If the state is
    matched again before the timer expires, the old pending trigger is
    disabled and a fresh timer is started.

    A pending timer belongs to the visit of the state that started it:
    when the appliance leaves the state before the timeout, the timer is
    cancelled and its events are never delivered (:py:meth:`ends`,
    :py:meth:`cancel`; :py:class:`home.Process` does it on every state
    change).

    Subclasses (:py:class:`entering.delay.Trigger`,
    :py:class:`exiting.delay.Trigger`) further restrict the match to
    state *entry* or *exit* transitions respectively.

    >>> import home
    >>> player = home.appliance.sound.player.Appliance("a player", [])
    >>> performer = home.Performer("a performer", player, [], [])
    >>> off = home.appliance.sound.player.state.off.State()
    >>> fade_in = home.appliance.sound.player.state.fade_in.State()
    >>> t = Trigger("join a group", [1], "Fade In", 5)
    >>> (_, timer), = t.fork(performer)

    Leaving *Fade In* ends the visit, entering it doesn't:

    >>> t.ends(fade_in, off), t.ends(off, fade_in)
    (True, False)

    The timer was pending, so it is cancelled; there is nothing more to
    cancel afterwards:

    >>> t.cancel(performer), timer.is_enabled
    (True, False)
    >>> t.cancel(performer)
    False
    """

    #: a pending timer is cancelled when the appliance does this with the
    #: state: leaves it (:py:attr:`When.EXITING`), enters it again
    #: (:py:attr:`When.ENTERING`), or never (None)
    CANCELLED_WHEN: Optional[When] = When.EXITING

    def __init__(
        self,
        name: str,
        events: Iterable[home.Event],
        state: str,
        timeout_seconds: float,
    ):
        """
        >>> import home
        >>> t = Trigger("a delay trigger", [1, 2], "Off", 0.1)
        >>> t.events
        []
        >>> p = home.Performer("pippo", home.appliance.light.Appliance("a light", []), [], [])
        >>> l = t.fork(p)
        >>> (_, resettable_trigger) = l[0]
        >>> resettable_trigger.events
        [1, 2]
        >>> resettable_trigger.is_enabled
        True
        >>> l = t.fork(p)
        >>> (_, new_resettable_trigger) = l[0]
        >>> resettable_trigger.is_enabled
        False
        >>> new_resettable_trigger.events
        [1, 2]
        >>> new_resettable_trigger.is_enabled
        True

        :param name: human-readable trigger name used in log messages
        :param events: events to deliver when the forked date trigger fires
        :param state: the :py:attr:`State.VALUE` string that must match
        :param timeout_seconds: delay in seconds before the forked trigger fires
        """
        super(Trigger, self).__init__(name, events, state)
        self._delay = Delay(
            "delay trigger for {}".format(name),
            events,
            timeout_seconds,
            self._timezone,
        )
        self._events = (
            []
        )  # this trigger has no events, wait for the forked trigger
        self._timeout = timeout_seconds
        self._logger = logging.getLogger(__name__)

    def __str__(self):
        s = ", state delay: %s" % self._timeout
        return super(Trigger, self).__str__() + s

    def fork(
        self, performer: home.Performer
    ) -> List[Tuple[home.Performer, "home.scheduler.Trigger"]]:
        """
        Create a one-shot :py:class:`date.resettable.Trigger` that will
        fire after the configured delay and deliver events to *performer*.

        If a previous forked trigger for the same performer is still
        pending, it is disabled before the new one is created.

        :param performer: the performer to notify when the timer expires
        :return: list containing one ``(performer, resettable_trigger)`` pair
        """
        return self._delay.fork(performer)

    def ends(
        self, old_state: home.appliance.State, new_state: home.appliance.State
    ) -> bool:
        """
        Whether this state change ends the visit of the state that a
        pending timer was started for (:py:attr:`CANCELLED_WHEN`).

        :param old_state: the appliance state before the last event
        :param new_state: the appliance state after the last event
        """
        if not (old_state and new_state) or old_state.VALUE == new_state.VALUE:
            return False
        if self.CANCELLED_WHEN is When.EXITING:
            return old_state.VALUE == self._state
        if self.CANCELLED_WHEN is When.ENTERING:
            return new_state.VALUE == self._state
        return False

    def cancel(self, performer: home.Performer) -> bool:
        """
        Cancel the timer pending for *performer*, so its events are never
        delivered.

        :param performer: the performer the timer was started for
        :return: whether a timer was still pending
        """
        return self._delay.cancel(performer)

    def deliveries(self) -> List[Delivery]:
        """Its events, when the timeout expires after the appliance stays
        in, enters or leaves (:py:attr:`WHEN`) its state: doing it again
        restarts the timeout."""
        return [
            Delivery(
                tuple(self._delay.events),
                self.WHEN,
                self.ACTION,
                state=self._state,
                after=self._delay.timeout,
                cancelled_when=self.CANCELLED_WHEN,
            )
        ]
