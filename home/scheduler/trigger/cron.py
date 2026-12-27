# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

from apscheduler.triggers.cron import CronTrigger
from home.scheduler.trigger import Trigger as Parent

from typing import List


class Trigger(Parent, CronTrigger):
    """
    Delivers ``notify events`` at the times it gives, like a line of a crontab:
    ``year``, ``month``, ``day``, ``week``, ``day_of_week``, ``hour``,
    ``minute`` and ``second``, each optional, with ``start_date``, ``end_date``
    and ``timezone``. The fields are those of `APScheduler's CronTrigger
    <https://apscheduler.readthedocs.io/en/3.x/modules/triggers/cron.html>`_.

    Example::

        kind: schedule
        name: "wake up on working days"
        type: cron
        for groups: ["bedroom curtain commands"]
        notify events:
          - !home.event.sleepiness.Event.Awake
        day_of_week: "mon-fri"
        hour: 7
        minute: 15
    """

    def __init__(self, name: str, events: List[home.Event], *args, **kwargs):
        super(Trigger, self).__init__(name, events, *args, **kwargs)
