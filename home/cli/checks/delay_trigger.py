# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Delayed protocol triggers written wrong."""

from typing import Any, Iterator, List, Optional

from home.cli.checks.base import Check, Checked, Finding
from home.configuration import Configuration
from home.configuration.resource import Schedule


class DelayTriggerFields(Check):
    """
    The delayed protocol triggers, written as they should be:

    - a ``protocol.delay`` replays its protocol trigger's events after the
      timeout, which is right only in a few cases: it must say why, with a
      comment saying "the replay is" (wanted); everything else uses
      ``protocol.delay.own_events``;
    - a ``protocol.delay.own_events`` or ``protocol.delay.cancellable``
      sends its ``notify events``, and has no ``notify more events``;
    - a ``protocol.delay.cancellable`` says what cancels it, ``unless
      before triggered performers``.
    """

    ID = "delay-trigger"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            message = self._wrong(checked, schedule)
            if message:
                yield self.finding(schedule.source, message)

    def _wrong(self, checked: Checked, schedule: Schedule) -> Optional[str]:
        fields = schedule.fields
        if schedule.type == "protocol.delay":
            if "the replay is" not in _written(checked, schedule):
                return (
                    "schedule {!r} replays its protocol trigger's events"
                    " after the timeout: use protocol.delay.own_events, or"
                    " add a comment saying why the replay is"
                    " wanted".format(schedule.name)
                )
        if schedule.type in (
            "protocol.delay.own_events",
            "protocol.delay.cancellable",
        ) and (
            "notify events" not in fields or "notify more events" in fields
        ):
            return "schedule {!r} ({}) sends its 'notify events' only".format(
                schedule.name, schedule.type
            )
        if (
            schedule.type == "protocol.delay.cancellable"
            and "unless before triggered performers" not in fields
        ):
            return (
                "schedule {!r} says nothing cancels it: add 'unless before"
                " triggered performers'".format(schedule.name)
            )
        return None


def _written(checked: Checked, schedule: Schedule) -> str:
    """The text of a schedule as written, comments included: from its line
    to the next resource of its file, with the comment lines just before
    it."""
    path = checked.root / schedule.source.path
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    others = sorted(
        r.source.line
        for r in _resources(checked.configuration)
        if r.source.path == schedule.source.path
        and r.source.line > schedule.source.line
    )
    start = schedule.source.line - 1
    while start > 0 and lines[start - 1].lstrip().startswith("#"):
        start -= 1
    end = (others[0] - 1) if others else len(lines)
    return "\n".join(lines[start:end])


def _resources(configuration: Configuration) -> List[Any]:
    return (
        list(configuration.appliances)
        + list(configuration.performers)
        + list(configuration.groups)
        + list(configuration.schedules)
    )
