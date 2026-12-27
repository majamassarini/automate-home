# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

from apscheduler.triggers.interval import IntervalTrigger
from home.scheduler.trigger import Trigger as Parent

from typing import Iterable


class Trigger(Parent, IntervalTrigger):
    """
    Delivers ``notify events`` over and over, every ``weeks``, ``days``,
    ``hours``, ``minutes`` and ``seconds`` (each optional, added together),
    from ``start_date`` to ``end_date`` if given. With no events, it only runs
    its performers' commands: a command that always sends, such as a reading
    request, polls a device.

    Example::

        kind: schedule
        name: "read the thermostat"
        type: interval
        for performers: ["thermostat reading"]
        notify events: []
        minutes: 5
    """

    def __init__(
        self, name: str, events: Iterable[home.Event], *args, **kwargs
    ):
        super(Trigger, self).__init__(name, events, *args, **kwargs)
