# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The checks of ``homectl validate``: what is wrong in a configuration,
where it is written.

Each check is a class with an ``ID`` and a ``findings(checked)`` method.
Some read the configuration as written; the others read the home it
builds (:mod:`home.explain.flow`), and run only when it can be built.

Errors are mistakes: the configuration doesn't do what it says. Warnings
are wiring that does nothing, or something worth a look; ``--strict``
makes them fail too.

Each check is a module of this package; :data:`CHECKS` lists them in the
order they run.
"""

from typing import Dict, List, Sequence

from home.cli.checks.always_send import AlwaysSendingCommand
from home.cli.checks.another_states_property import AnotherStatesProperty
from home.cli.checks.appliance_type import UnknownApplianceType
from home.cli.checks.base import Check, Checked, Finding, Level
from home.cli.checks.build import NotBuilt
from home.cli.checks.configuration import ConfigurationProblems
from home.cli.checks.dead_delivery import DeadDelivery, IgnoredByPartOfAGroup
from home.cli.checks.delay_trigger import DelayTriggerFields
from home.cli.checks.empty_group import EmptyGroup
from home.cli.checks.empty_schedule import EmptySchedule
from home.cli.checks.plugin import UnimportablePlugin
from home.cli.checks.reached_twice import ReachedTwice
from home.cli.checks.role import MissingRole, RoleContents, SecondMain
from home.cli.checks.ui import (
    CarrierEvent,
    SentTwice,
    UIMissesButtonCommands,
    UIMissesButtonTimers,
)
from home.cli.checks.unknown_state import UnknownState
from home.cli.checks.unused_group import UnusedGroup

__all__ = ["CHECKS", "Check", "Checked", "Finding", "Level", "count", "run"]


CHECKS: Sequence[Check] = (
    ConfigurationProblems(),
    UnknownApplianceType(),
    UnimportablePlugin(),
    NotBuilt(),
    DeadDelivery(),
    UnknownState(),
    DelayTriggerFields(),
    AnotherStatesProperty(),
    IgnoredByPartOfAGroup(),
    EmptyGroup(),
    UnusedGroup(),
    EmptySchedule(),
    ReachedTwice(),
    AlwaysSendingCommand(),
    MissingRole(),
    RoleContents(),
    SecondMain(),
    UIMissesButtonCommands(),
    UIMissesButtonTimers(),
    SentTwice(),
    CarrierEvent(),
)


def run(checked: Checked) -> List[Finding]:
    """Every finding, by file and line."""
    found = [f for check in CHECKS for f in check.findings(checked)]
    return sorted(found, key=lambda f: (f.source.path, f.source.line, f.check))


def count(found: List[Finding]) -> Dict[str, int]:
    """
    How many of each finding, by check.

    >>> from home.configuration.resource import Source
    >>> count([Finding(Source("a", 1), Level.ERROR, "x", "m")] * 2)
    {'x': 2}
    """
    counted: Dict[str, int] = {}
    for finding in found:
        counted[finding.check] = counted.get(finding.check, 0) + 1
    return counted
