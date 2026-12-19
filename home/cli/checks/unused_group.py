# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""Groups nothing sends to."""

from typing import Iterator

from home.cli.checks.base import Check, Checked, Finding
from home.cli.checks.base import Level


class UnusedGroup(Check):
    """A group no schedule sends to, or names: it does nothing."""

    ID = "unused-group"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        used = set()
        for schedule in checked.configuration.schedules:
            used |= set(schedule.for_groups)
            used |= set(schedule.performer_references())
        for group in checked.configuration.groups:
            if group.name not in used:
                yield self.finding(
                    group.source,
                    "no schedule sends to group {!r} or names it".format(
                        group.name
                    ),
                )
