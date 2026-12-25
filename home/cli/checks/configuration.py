# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Problems found reading the configuration."""

from typing import Iterator

from home.cli.checks.base import Check, Checked, Finding


class ConfigurationProblems(Check):
    """YAML that doesn't parse, a name defined twice, a reference to a
    resource that doesn't exist: the problems found reading it."""

    ID = "configuration"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for problem in checked.configuration.problems:
            yield self.finding(problem.source, problem.message)
