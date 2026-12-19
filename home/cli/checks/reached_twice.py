# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""Performers one schedule reaches twice."""

from typing import Dict, Iterator, List

from home.cli.checks.base import Check, Checked, Finding
from home.cli.checks.base import Level


class ReachedTwice(Check):
    """A performer one schedule reaches through more than one group or
    field: its commands run once per notified event, so they run twice."""

    ID = "reached-twice"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            ways: Dict[str, List[str]] = {}
            for through, performer in checked.reached(schedule):
                ways.setdefault(performer.name, []).append(through)
            for name, links in ways.items():
                if len(links) > 1:
                    yield self.finding(
                        schedule.source,
                        "schedule {!r} reaches performer {!r} {} times,"
                        " through {}".format(
                            schedule.name,
                            name,
                            len(links),
                            ", ".join(repr(link) for link in links),
                        ),
                    )
