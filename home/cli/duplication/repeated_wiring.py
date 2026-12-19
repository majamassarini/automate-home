# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
Appliances wired the same way: input for the defaults a future
``homectl create`` could write.
"""

from typing import Any, Dict, Iterator, List, Tuple

from home.cli.duplication.base import Detector, Finding, event_tags, reached
from home.configuration import Configuration
from home.configuration.resource import Appliance, Performer, Tagged

STATE_FIELDS = (
    "when appliance state became",
    "when appliance state became (and appliance state duration elapsed)",
    "when appliance state is no more",
)


class RepeatedWiring(Detector):
    """Appliances of one type whose performers and schedules have the same
    shape (protocol tags, events, schedule types and states), differing
    only by names and addresses."""

    ID = "repeated-wiring"

    def findings(self, configuration: Configuration) -> Iterator[Finding]:
        shaped: Dict[Tuple[Any, ...], List[Appliance]] = {}
        sizes: Dict[str, Tuple[int, int]] = {}
        for appliance in configuration.appliances:
            performers = [
                p
                for p in configuration.performers
                if p.for_appliance == appliance.name
            ]
            if not performers:
                continue
            schedules = [
                s
                for s in configuration.schedules
                if set(p.name for p in reached(configuration, s))
                & set(p.name for p in performers)
            ]
            shape = (
                appliance.type,
                tuple(sorted(_performer(p) for p in performers)),
                tuple(sorted(_schedule(s) for s in schedules)),
            )
            shaped.setdefault(shape, []).append(appliance)
            sizes[appliance.name] = (len(performers), len(schedules))
        for (kind, _, _), appliances in shaped.items():
            if len(appliances) < 2:
                continue
            yield self.finding(
                appliances[0].source,
                "{} {} appliances are wired the same way, differing only by"
                " names and addresses".format(len(appliances), kind),
                ["APPLIANCE", "PERFORMERS", "SCHEDULES", "SOURCE"],
                [
                    [
                        a.name,
                        str(sizes[a.name][0]),
                        str(sizes[a.name][1]),
                        str(a.source),
                    ]
                    for a in appliances
                ],
                [a.name for a in appliances],
            )


def _performer(performer: Performer) -> Tuple[Any, ...]:
    return (
        tuple(sorted(_protocol(t) for t in performer.triggers)),
        tuple(_protocol(c) for c in performer.commands),
    )


def _protocol(item: Any) -> Tuple[Any, ...]:
    if not isinstance(item, Tagged):
        return (type(item).__name__,)
    events = item.value.get("events") if isinstance(item.value, dict) else None
    return (item.tag, repr(events))


def _schedule(schedule: Any) -> Tuple[Any, ...]:
    return (
        schedule.type,
        event_tags(schedule),
        tuple(str(schedule.fields.get(f)) for f in STATE_FIELDS),
    )
