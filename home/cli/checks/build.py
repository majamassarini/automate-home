# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What the home can't build."""

from typing import Iterator

from home.cli.checks.base import Check, Checked, Finding
from home.cli.describe.common import contract_of


class NotBuilt(Check):
    """What can't be built: a performer whose triggers or commands its
    plugin can't make, a schedule its type rejects, or, stopping the
    build, a schedule type that doesn't exist or a value that can't be
    resolved."""

    ID = "build"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.not_built is not None and not any(
            contract_of(a.type) is None
            for a in checked.configuration.appliances
        ):
            yield self.finding(
                checked.not_built.source,
                "{}: the home can't be built, so what it delivers isn't"
                " checked".format(checked.not_built.message),
            )
        if checked.home is None:
            return
        missing = tuple(
            "nothing builds !{}.".format(u.module)
            for u in checked.unimportable
        )
        for failure in checked.home.failures:
            if missing and failure.message.startswith(missing):
                continue  # the plugin check says it once
            yield self.finding(
                failure.source, "{}; it does nothing".format(failure.message)
            )
