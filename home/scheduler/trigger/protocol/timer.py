# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import datetime

from apscheduler.triggers.base import BaseTrigger
from home.scheduler.trigger import date
from home.scheduler.trigger.protocol import Trigger as Parent
from home.scheduler.delivery import Delivery, When
from typing import List


class Trigger(Parent, BaseTrigger):
    """
    When one of the protocol triggers of ``when triggered performers`` fires,
    delivers ``notify more events`` and the protocol trigger's events at once,
    and arms a timer: ``wait for seconds`` later it delivers ``and notify new
    events`` to ``to performers``. The timer can't be reset: every firing arms
    another one. Here a scene button closes a curtain and, three seconds later,
    ends the scene.

    Example::

        kind: schedule
        name: "study mood for the curtain"
        type: protocol.timer
        for groups: ["study curtain commands"]
        notify more events:
          - !home.appliance.curtain.event.forced.Event.Closed
        when triggered performers: "study mood button"
        wait for seconds: 3
        and notify new events:
          - !home.event.scene.Event.Untriggered
        to performers: "study mood button"

    >>> import home
    >>> class PT(home.protocol.Trigger):
    ...     def is_triggered(self):
    ...         return False
    ...     @property
    ...     def events(self):
    ...         return [home.event.scene.Event.Triggered]
    ...     def make(self):
    ...         ...
    ...     def make_from(cls, msg):
    ...         ...
    >>> t = Trigger("a timer trigger", [], PT(object), 10, [home.event.scene.Event.Untriggered], [])
    >>> tt = t.fork(None)
    """

    def __init__(
        self,
        name,
        events,
        protocol_trigger,
        timeout_seconds,
        stop_timer_events,
        stop_timer_performers,
        *args,
        **kwargs,
    ):
        super(Trigger, self).__init__(
            name, events, protocol_trigger, *args, **kwargs
        )
        self._timeout = timeout_seconds
        self._stop_timer_events = stop_timer_events
        self._stop_timer_performers = stop_timer_performers

    def __str__(self):
        s = ", timeout: %s, stop_timer_actions: %s" % (
            self._timeout,
            self._stop_timer_events,
        )
        return super(Trigger, self).__str__() + s

    def fork(self, performer):
        result = list()
        for another_performer in self._stop_timer_performers:
            name = "stop trigger for trigger %s and %s" % (
                self._name,
                another_performer,
            )
            run_date = datetime.datetime.now() + datetime.timedelta(
                seconds=self._timeout
            )
            result.append(
                (
                    another_performer,
                    date.Trigger(
                        name,
                        self._stop_timer_events,
                        run_date=run_date,
                        timezone=self._timezone,
                    ),
                )
            )
        return result

    def deliveries(self) -> List[Delivery]:
        """Its events, then the protocol trigger's, when the protocol
        trigger fires; its new events to the timer's performers when the
        timeout expires. Firing again starts another timer: it doesn't
        restart the first."""
        return [
            Delivery(
                tuple(self._events) + tuple(self._protocol_trigger.events),
                When.FIRES,
                armed_by=(self._protocol_trigger,),
            ),
            Delivery(
                tuple(self._stop_timer_events),
                When.FIRES,
                after=self._timeout,
                armed_by=(self._protocol_trigger,),
                to=self._stop_timer_performers,
            ),
        ]
