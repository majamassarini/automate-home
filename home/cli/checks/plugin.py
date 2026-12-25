# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Plugins that can't be imported."""

from typing import Iterator

from home.cli.checks.base import Check, Checked, Finding
from home.configuration.resource import Source


class UnimportablePlugin(Check):
    """A plugin the configuration's tags name that can't be imported: its
    performers can't be checked, nor built by the brain."""

    ID = "plugin"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for unimportable in checked.unimportable:
            first = checked.configuration.performer(unimportable.performers[0])
            yield self.finding(
                first.source if first else Source("", 0), str(unimportable)
            )
