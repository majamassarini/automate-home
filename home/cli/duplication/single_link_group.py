# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Groups with a single performer, sent to by a single schedule."""

from typing import Iterator

from home.cli.duplication.base import Detector, Finding
from home.configuration import Configuration


class SingleLinkGroup(Detector):
    """
    A group one performer joins and one schedule sends to: the schedule
    can name the performer in ``for performers``.

    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import (
    ...     Group, Performer, Role, Schedule, Source)
    >>> home = Configuration({})
    >>> home.add(Group("solo", None, Source("gruppi.yaml", 1)))
    >>> home.add(Performer("comando luce", "luce", ["solo"], [], [],
    ...     Source("luce.yaml", 1), Role.MAIN))
    >>> home.add(Schedule("notte", "cron", ["solo"], [], {"hour": 23},
    ...     Source("orari.yaml", 1)))
    >>> [found] = SingleLinkGroup().findings(home)
    >>> print(found)
    gruppi.yaml:1: group 'solo' links one schedule, 'notte', to one performer, 'comando luce' [single-link-group]

    A second performer makes it a real group:

    >>> home.add(Performer("comando lampada", "lampada", ["solo"], [], [],
    ...     Source("lampada.yaml", 1), Role.MAIN))
    >>> list(SingleLinkGroup().findings(home))
    []
    """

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
