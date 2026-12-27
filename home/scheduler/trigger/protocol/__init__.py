# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

import datetime

from typing import Iterable, List
from apscheduler.triggers.base import BaseTrigger
from home.scheduler.trigger import Trigger as Parent
from home.scheduler.delivery import Delivery, When


class Trigger(Parent, BaseTrigger):
    """
    Delivers ``notify more events``, then the events of the protocol trigger
    that fired, every time one of the protocol triggers of ``when triggered
    performers`` (a performer or a group) fires. One device's message reaches
    many appliances: here a KNX anemometer's strong wind reaches every curtain.

    Example::

        kind: schedule
        name: "strong wind to the curtains"
        type: protocol
        for groups: ["curtain commands"]
        notify more events: []
        when triggered performers: "strong wind performer"
    """

    type = "PROTOCOL EVENT"

    def __init__(
        self,
        name: str,
        events: Iterable[home.Event],
        protocol_trigger: home.protocol.Trigger,
        *args,
        **kwargs,
    ):
        """
        :param name: human-readable trigger name used in log messages
        :param events: extra events to deliver in addition to those from
            the protocol trigger
        :param protocol_trigger: the protocol-level trigger that activates
            this scheduler trigger
        """
        super(Trigger, self).__init__(name, events, *args, **kwargs)
        self._protocol_trigger = protocol_trigger

    def is_triggered(self, description: home.protocol.Description) -> bool:
        """
        Return ``True`` when the given protocol message description
        activates the inner protocol trigger.

        :param description: a message description received from a protocol gateway
        :return: ``True`` if the protocol trigger matches the description
        """
        return self._protocol_trigger.is_triggered(description)

    def __str__(self):
        s = " protocol trigger: %s" % self._protocol_trigger
        return super(Trigger, self).__str__() + s

    def get_next_fire_time(self, _, now):
        """
        Return a fire time far in the future so that APScheduler never
        removes this trigger from the scheduler.

        Protocol-based triggers are fired manually (via
        :py:meth:`home.process.protocol.ProtocolTriggers.schedule`) whenever the
        matching protocol message arrives; they are not supposed to fire
        on their own.

        :param _: previous fire time (unused)
        :param now: current datetime (unused)
        :return: a datetime 52 weeks from now
        """
        timedelta = datetime.timedelta(
            weeks=52
        )  # prevent scheduler from removing trigger
        result = datetime.datetime.now(self._timezone) + timedelta
        return result

    def deliveries(self) -> List[Delivery]:
        """Its events, then the protocol trigger's, when the protocol
        trigger fires."""
        return [
            Delivery(
                tuple(self._events) + tuple(self._protocol_trigger.events),
                When.FIRES,
                armed_by=(self._protocol_trigger,),
            )
        ]

    @property
    def events(self):
        """
        Return the combined list of this trigger's own events and those
        carried by the inner protocol trigger.
        """
        lst = self._events.copy()
        if self._protocol_trigger:
            try:
                lst.extend(self._protocol_trigger.events)
            except TypeError as e:
                raise e
        else:
            raise AttributeError
        return lst


from home.scheduler.trigger.protocol import delay
from home.scheduler.trigger.protocol import multi
from home.scheduler.trigger.protocol import timer
from home.scheduler.trigger.protocol import mean
from home.scheduler.trigger.protocol import enum
