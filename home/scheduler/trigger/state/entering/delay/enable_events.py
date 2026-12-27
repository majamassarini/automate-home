# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

import copy
import datetime
from typing import Iterable, List, Tuple

from home.scheduler.trigger.date import enable_events as date_enable_events
from home.scheduler.trigger.protocol.delay import Delay
from home.scheduler.trigger.state.entering.delay import Trigger as Parent
from home.scheduler.delivery import Action


class _EnableEventsDelay(Delay):
    """
    A :py:class:`Delay` variant that forks into a
    :py:class:`date.enable_events.Trigger` instead of the default
    :py:class:`date.resettable.Trigger`.

    When the forked trigger fires, the :py:class:`Process` recognises it
    as an ``enable_events`` trigger and calls
    :py:meth:`Appliance.enable` for each event, re-activating them in
    the appliance state machine.
    """

    def fork(
        self, performer: home.Performer
    ) -> List[Tuple[home.Performer, "home.scheduler.Trigger"]]:
        result = list()
        name = (
            "date.enable_events.Trigger for parent trigger"
            " {} and performer {}".format(self._trigger_name, performer.name)
        )
        run_date = datetime.datetime.now() + datetime.timedelta(
            seconds=self._timeout
        )
        if name in self._last_resettable_trigger:
            self._last_resettable_trigger[name].disable()
        self._last_resettable_trigger[name] = date_enable_events.Trigger(
            name,
            self._scheduler_trigger_events,
            run_date=run_date,
            timezone=self._timezone,
        )
        result.append((performer, self._last_resettable_trigger[name]))
        return result


class Trigger(Parent):
    """
    Enables ``enable events`` on the appliance ``and timeout expires`` seconds
    after it enters the state ``when appliance state became``: the second half
    of an echo filter (see ``state.entering.disable_events``). Unlike the other
    delayed state triggers, leaving the state doesn't cancel the timer, or the
    events would stay disabled for good.

    Example::

        kind: schedule
        name: "accept stops again after fading in"
        type: state.entering.delay.enable_events
        for performers: ["bathroom player triggers"]
        enable events:
          - !home.appliance.sound.player.event.forced.Event.Off
        when appliance state became: "Fade In"
        and timeout expires: 8

    >>> import home
    >>> off = home.appliance.sound.player.state.off.State()
    >>> fade_in = home.appliance.sound.player.state.fade_in.State()
    >>> trigger = Trigger("re-enable forced off", [], 'Fade In', 1)
    >>> trigger.is_triggered(off, fade_in)
    True
    """

    ACTION = Action.ENABLE
    #: never cancelled: leaving the state before the timeout must not leave
    #: the events disabled for good
    CANCELLED_WHEN = None

    def __init__(
        self,
        name: str,
        events: Iterable[home.Event],
        state: str,
        timeout_seconds: float,
    ):
        """
        :param name: human-readable trigger name used in log messages
        :param events: events to re-enable when the timer expires
        :param state: the :py:attr:`State.VALUE` string that starts the timer
        :param timeout_seconds: seconds to wait before re-enabling the events
        """
        super().__init__(name, events, state, timeout_seconds)
        self._delay = _EnableEventsDelay(
            "delay trigger for {}".format(name),
            copy.deepcopy(events),
            timeout_seconds,
            self._timezone,
        )
