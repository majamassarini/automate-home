# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

from apscheduler.triggers.date import DateTrigger
from home.scheduler.trigger import Trigger as Parent

from typing import Iterable


class Trigger(Parent, DateTrigger):
    """
    An extension of the `APScheduler DateTrigger <https://apscheduler.readthedocs.io/en/stable/modules/triggers/date.html>`_.
    """

    def __init__(
        self, name: str, events: Iterable[home.Event], *args, **kwargs
    ):
        super(Trigger, self).__init__(name, events, *args, **kwargs)


from home.scheduler.trigger.date import resettable
from home.scheduler.trigger.date import enable_events
