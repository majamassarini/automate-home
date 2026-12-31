# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The roles of performers (homino#91): written, and kept."""

from typing import Dict, Iterator, List, Optional, Tuple

from home.cli.checks.base import Check, Checked, Finding
from home.cli.checks.base import Level
from home.configuration.resource import Performer, Role, Source


class MissingRole(Check):
    """
    A performer without a ``role:``. Until every performer has one, the
    configuration is being migrated.

    >>> print(MissingRole().finding_for(_performer("p", None, [], ["c"])))
    a.yaml:1: warning: performer 'p' has no role: input, main or action [no-role]
    """

    ID = "no-role"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for performer in checked.configuration.performers:
            if performer.role is None:
                yield self.finding_for(performer)

    def finding_for(self, performer: Performer) -> Finding:
        return self.finding(
            performer.source,
            "performer {!r} has no role: {}".format(
                performer.name, Role.described()
            ),
        )


class RoleContents(Check):
    """
    A performer with what its role forbids: commands in an input
    performer, triggers in a main performer. An action performer may have
    triggers, and may be empty while it is written.

    >>> check = RoleContents()
    >>> print(check.problem(_performer("p", Role.INPUT, ["t"], ["c"])))
    an input performer has no commands
    >>> print(check.problem(_performer("p", Role.MAIN, ["t"], ["c"])))
    a main performer has no triggers: it runs on every change of its appliance
    >>> print(check.problem(_performer("p", Role.ACTION, ["t"], ["c"])))
    None
    >>> print(check.problem(_performer("p", None, ["t"], ["c"])))
    None
    """

    ID = "role"
    LEVEL = Level.ERROR

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for performer in checked.configuration.performers:
            problem = self.problem(performer)
            if problem:
                yield self.finding(
                    performer.source,
                    "performer {!r}: {}".format(performer.name, problem),
                )

    def problem(self, performer: Performer) -> Optional[str]:
        """What the performer's role forbids, if it has it."""
        if performer.role is Role.INPUT and performer.commands:
            return "an input performer has no commands"
        if performer.role is Role.MAIN and performer.triggers:
            return (
                "a main performer has no triggers: it runs on every change"
                " of its appliance"
            )
        return None


class SecondMain(Check):
    """
    An appliance with more than one main performer: its main behaviour is
    in one performer, which may mix plugins.

    >>> mains = [_performer("a", Role.MAIN, [], ["c"]),
    ...          _performer("b", Role.MAIN, [], ["c"]),
    ...          _performer("c", Role.INPUT, ["t"], [])]
    >>> for performer, first in SecondMain().seconds(mains):
    ...     print(performer.name, first.name)
    b a
    """

    ID = "second-main"
    LEVEL = Level.ERROR

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for performer, first in self.seconds(checked.configuration.performers):
            yield self.finding(
                performer.source,
                "performer {!r} is a second main performer of {!r}, after"
                " {!r} ({}): put its commands in one".format(
                    performer.name,
                    performer.for_appliance,
                    first.name,
                    first.source,
                ),
            )

    def seconds(
        self, performers: List[Performer]
    ) -> Iterator[Tuple[Performer, Performer]]:
        """Each main performer after the first of its appliance, with the
        first."""
        first: Dict[str, Performer] = {}
        for performer in performers:
            if performer.role is not Role.MAIN:
                continue
            if performer.for_appliance in first:
                yield performer, first[performer.for_appliance]
            else:
                first[performer.for_appliance] = performer


def _performer(
    name: str, role: Optional[Role], triggers: List[str], commands: List[str]
) -> Performer:
    """A performer for the examples above."""
    return Performer(
        name, "luce", [], triggers, commands, Source("a.yaml", 1), role
    )
