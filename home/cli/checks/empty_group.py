# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""Groups no performer joins."""

from typing import Iterator

from home.cli.checks.base import Check, Checked, Finding
from home.cli.checks.base import Level


class EmptyGroup(Check):
    """A group no performer joins: whatever is sent to it reaches
    nobody."""

    ID = "empty-group"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for group in checked.configuration.groups:
            if not checked.configuration.performers_in(group.name):
                yield self.finding(
                    group.source,
                    "group {!r} has no performers".format(group.name),
                )
