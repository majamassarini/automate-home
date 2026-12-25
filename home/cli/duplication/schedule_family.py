# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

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

    Three volume steps are a family, and a ramp, whose fix belongs in
    automate-home:

    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import Schedule, Source, Tagged
    >>> def volume(value):
    ...     return [Tagged("sound.player.event.volume.Event", {"value": value})]
    >>> home = Configuration({})
    >>> for step in (1, 2, 10):
    ...     home.add(Schedule(
    ...         "fade {}".format(step), "state.entering.delay", [], ["sonos"],
    ...         {"and timeout expires": step * 60,
    ...          "notify events": volume(step * 10)},
    ...         Source("fade.yaml", step)))
    >>> [ramp] = ScheduleFamily().findings(home)
    >>> print(ramp)  # doctest: +ELLIPSIS
    fade.yaml:1: 3 state.entering.delay schedules 'fade #' differ only in and timeout expires, notify events [schedule-family]
        NAME     AND TIMEOUT EXPIRES  NOTIFY EVENTS            SOURCE
        fade 1   60                   sound.player.volume 10   fade.yaml:1
        fade 2   120                  sound.player.volume 20   fade.yaml:2
        fade 10  600                  sound.player.volume 100  fade.yaml:10
        automate-home: the event values change step by step, like a ramp; ...

    Differently named schedules are a family when there are at least three
    of them with the same targets and events; a calendar of crons isn't a
    ramp, so it stays in the configuration:

    >>> awake = [Tagged("home.event.sleepiness.Event.Awake", "")]
    >>> home = Configuration({})
    >>> for line, (name, hour) in enumerate(
    ...         [("alba", 6), ("pranzo", 12), ("cena", 19)], start=1):
    ...     home.add(Schedule(name, "cron", ["luci"], [],
    ...         {"hour": hour, "notify events": awake},
    ...         Source("orari.yaml", line)))
    >>> [hours] = ScheduleFamily().findings(home)
    >>> print(hours.message)
    3 cron schedules to the same targets differ only in hour
    >>> hours.hint
    ''

    Two differently named schedules aren't a family:

    >>> home = Configuration({})
    >>> for line, name in enumerate(["alba", "cena"], start=1):
    ...     home.add(Schedule(name, "cron", ["luci"], [], {"hour": line},
    ...         Source("orari.yaml", line)))
    >>> list(ScheduleFamily().findings(home))
    []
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
