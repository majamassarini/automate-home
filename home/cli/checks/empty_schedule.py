# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Schedules that reach nobody."""

from typing import Iterator

from home.cli.checks.base import Check, Checked, Finding
from home.cli.checks.base import Level


class EmptySchedule(Check):
    """A schedule with neither ``for groups`` nor ``for performers`` (nor a
    timer's ``to performers``): its events reach nobody."""

    ID = "empty-schedule"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            if (
                not schedule.for_groups
                and not schedule.for_performers
                and not schedule.fields.get("to performers")
            ):
                yield self.finding(
                    schedule.source,
                    "schedule {!r} sends to no group and no"
                    " performer".format(schedule.name),
                )
