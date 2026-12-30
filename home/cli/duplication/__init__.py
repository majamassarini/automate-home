# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The detectors of ``homectl lint --duplication``: where the wiring repeats
itself. It is a report, never an error: each finding becomes a cleanup in
the configuration, or, when it says so, an automate-home change (a
missing state or attribute).

Each detector is a module of this package; :data:`DETECTORS` lists them in
the order they run.
"""

from typing import Dict, List, Optional, Sequence

from home.cli.duplication.base import Detector, Finding
from home.cli.duplication.identical_commands import IdenticalCommands
from home.cli.duplication.repeated_address import RepeatedAddress
from home.cli.duplication.repeated_wiring import RepeatedWiring
from home.cli.duplication.schedule_family import ScheduleFamily
from home.cli.duplication.single_link_group import SingleLinkGroup
from home.configuration import Configuration

__all__ = ["DETECTORS", "Detector", "Finding", "count", "run"]

DETECTORS: Sequence[Detector] = (
    ScheduleFamily(),
    RepeatedAddress(),
    IdenticalCommands(),
    SingleLinkGroup(),
    RepeatedWiring(),
)


def run(
    configuration: Configuration, appliance: Optional[str]
) -> List[Finding]:
    """
    Every finding, by detector, then file and line; with an appliance,
    only those about it.

    >>> from home.configuration.resource import (
    ...     Group, Performer, Role, Schedule, Source)
    >>> home = Configuration({})
    >>> for name, appliance in [("cucina", "luce cucina"),
    ...                         ("sala", "luce sala")]:
    ...     home.add(Group(name, None, Source("gruppi.yaml", 1)))
    ...     home.add(Performer("comando " + name, appliance, [name], [], [],
    ...         Source("luci.yaml", 1), Role.MAIN))
    ...     home.add(Schedule("notte " + name, "cron", [name], [], {},
    ...         Source("orari.yaml", 1)))
    >>> [f.message for f in run(home, None)]  # doctest: +NORMALIZE_WHITESPACE
    ["group 'cucina' links one schedule, 'notte cucina', to one performer,
      'comando cucina'",
     "group 'sala' links one schedule, 'notte sala', to one performer,
      'comando sala'"]
    >>> [f.appliances for f in run(home, "luce sala")]
    [('luce sala',)]
    >>> count(run(home, None))
    {'single-link-group': 2}
    """
    found = [
        finding
        for detector in DETECTORS
        for finding in detector.findings(configuration)
        if appliance is None or appliance in finding.appliances
    ]
    order = [d.ID for d in DETECTORS]
    return sorted(
        found,
        key=lambda f: (order.index(f.detector), f.source.path, f.source.line),
    )


def count(found: List[Finding]) -> Dict[str, int]:
    counted: Dict[str, int] = {}
    for finding in found:
        counted[finding.detector] = counted.get(finding.detector, 0) + 1
    return counted
