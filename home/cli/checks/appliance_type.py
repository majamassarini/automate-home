# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""Appliance types that don't exist."""

from typing import Iterator

from home.cli.checks.base import Check, Checked, Finding
from home.cli.describe.common import contract_of


class UnknownApplianceType(Check):
    """An appliance of a type automate-home doesn't have."""

    ID = "appliance-type"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for appliance in checked.configuration.appliances:
            if contract_of(appliance.type) is None:
                yield self.finding(
                    appliance.source,
                    "appliance {!r} is of type {!r}, which doesn't"
                    " exist".format(appliance.name, appliance.type),
                )
