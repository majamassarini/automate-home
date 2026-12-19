# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
Families of schedules: the same type, differing only by numbers, times or
event values. Many near-identical schedules usually mean the appliance is
missing a state or an attribute.
"""

from typing import Any, Dict, Iterator, List, Tuple

from home.cli.duplication.base import (
    EVENT_FIELDS,
    Detector,
    Finding,
    event_tags,
    natural,
    numbered,
    reached,
    show,
)
from home.configuration import Configuration
from home.configuration.resource import Schedule

FIELDS = ("for groups", "for performers")

RAMP = (
    "automate-home: the event values change step by step, like a ramp; a"
    " state or an attribute (start, end, duration) of the appliance would"
    ' replace these schedules (/appliance-state-machine, "A new state'
    ' instead of more wiring")'
)


class ScheduleFamily(Detector):
    """
    Schedules of one type whose names differ only by a number; then,
    among the others, three or more of one type sending the same events to
    the same groups and performers, differing only in values.
    """

    ID = "schedule-family"
    #: the smallest family of differently named schedules
    UNNAMED = 3

    def findings(self, configuration: Configuration) -> Iterator[Finding]:
        named: Dict[Tuple[str, str], List[Schedule]] = {}
        for schedule in configuration.schedules:
            key = (schedule.type, numbered(schedule.name))
            named.setdefault(key, []).append(schedule)
        alone = []
        for (kind, name), family in named.items():
            if len(family) > 1:
                yield self._family(configuration, family, kind, repr(name))
            else:
                alone += family
        shaped: Dict[Tuple[Any, ...], List[Schedule]] = {}
        for schedule in alone:
            shaped.setdefault(_shape(schedule), []).append(schedule)
        for family in shaped.values():
            if len(family) >= self.UNNAMED:
                yield self._family(
                    configuration,
                    family,
                    family[0].type,
                    "to the same targets",
                )

    def _family(
        self,
        configuration: Configuration,
        family: List[Schedule],
        kind: str,
        called: str,
    ) -> Finding:
        family = sorted(family, key=lambda s: natural(s.name))
        varying = _varying(family)
        rows = [
            [s.name] + [show(_value(s, f)) for f in varying] + [str(s.source)]
            for s in family
        ]
        appliances = [
            p.for_appliance for s in family for p in reached(configuration, s)
        ]
        return self.finding(
            family[0].source,
            "{} {} schedules {} differ only in {}".format(
                len(family), kind, called, ", ".join(varying) or "their names"
            ),
            ["NAME"] + [f.upper() for f in varying] + ["SOURCE"],
            rows,
            appliances,
            RAMP if _ramp(family, varying) else "",
        )


def _value(schedule: Schedule, field: str) -> Any:
    if field == "for groups":
        return schedule.for_groups
    if field == "for performers":
        return schedule.for_performers
    return schedule.fields.get(field)


def _varying(family: List[Schedule]) -> List[str]:
    """The fields whose values aren't the same in every schedule."""
    fields: List[str] = list(FIELDS)
    for schedule in family:
        fields += [f for f in schedule.fields if f not in fields]
    return [f for f in fields if len({show(_value(s, f)) for s in family}) > 1]


def _ramp(family: List[Schedule], varying: List[str]) -> bool:
    """Whether the schedules send the same events with values that
    change: a volume or a brightness step by step."""
    return any(f in EVENT_FIELDS for f in varying) and (
        len({event_tags(s) for s in family}) == 1
    )


def _shape(schedule: Schedule) -> Tuple[Any, ...]:
    return (
        schedule.type,
        tuple(sorted(schedule.for_groups)),
        tuple(sorted(schedule.for_performers)),
        tuple(sorted(schedule.fields)),
        event_tags(schedule),
    )
