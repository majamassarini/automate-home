# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""States the appliances don't have."""

from typing import Any, Iterator, List

from home.cli.checks.base import Check, Checked, Finding
from home.explain.contracts import contract_of


class UnknownState(Check):
    """A state trigger naming a state that no appliance it reaches has."""

    ID = "unknown-state"

    FIELDS = (
        "when appliance state became",
        "when appliance state became (and appliance state duration elapsed)",
        "when appliance state is no more",
    )

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            names = [
                name
                for field in self.FIELDS
                for name in _names(schedule.fields.get(field))
            ]
            if not names:
                continue
            states = set()
            types = set()
            for _, performer in checked.reached(schedule):
                appliance = checked.configuration.appliance(
                    performer.for_appliance
                )
                found = contract_of(appliance.type) if appliance else None
                if found is not None:
                    states |= set(found.states)
                    types.add(appliance.type)
            if not types:
                continue
            for name in names:
                if name not in states:
                    yield self.finding(
                        schedule.source,
                        "schedule {!r} waits for state {!r}, which {} {}"
                        " doesn't have".format(
                            schedule.name,
                            name,
                            "type" if len(types) == 1 else "types",
                            ", ".join(sorted(types)),
                        ),
                    )


def _names(value: Any) -> List[str]:
    """
    >>> _names("Fade In"), _names(["On", "Off"]), _names(None)
    (['Fade In'], ['On', 'Off'], [])

    A value that isn't a name, such as an unquoted On read as a boolean,
    is reported as written, not iterated:

    >>> _names(True)
    ['True']
    """
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if not isinstance(value, (list, tuple, set)):
        return [str(value)]
    return [str(item) for item in value]
