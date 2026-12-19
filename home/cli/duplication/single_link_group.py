# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""Groups with a single performer, sent to by a single schedule."""

from typing import Iterator

from home.cli.duplication.base import Detector, Finding
from home.configuration import Configuration


class SingleLinkGroup(Detector):
    """A group one performer joins and one schedule sends to: the schedule
    can name the performer in ``for performers``."""

    ID = "single-link-group"

    def findings(self, configuration: Configuration) -> Iterator[Finding]:
        for group in configuration.groups:
            performers = configuration.performers_in(group.name)
            schedules = [
                s
                for s in configuration.schedules
                if group.name in s.for_groups
            ]
            if len(performers) == 1 and len(schedules) == 1:
                yield self.finding(
                    group.source,
                    "group {!r} links one schedule, {!r}, to one performer,"
                    " {!r}".format(
                        group.name, schedules[0].name, performers[0].name
                    ),
                    [],
                    [],
                    [performers[0].for_appliance],
                )
