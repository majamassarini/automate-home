# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What every detector shares: what it finds, and how values are shown."""

import re
from dataclasses import dataclass
from typing import Any, Iterator, List, Sequence, Tuple

from home.configuration import Configuration
from home.configuration.resource import Performer, Schedule, Source, Tagged

#: the fields of a schedule holding the events it sends
EVENT_FIELDS = ("notify events", "notify more events", "and notify new events")


@dataclass(frozen=True)
class Finding:
    """
    Wiring that repeats itself, where its first copy is written.

    >>> found = Finding(Source("a.yaml", 3), "x", "two the same",
    ...     ("NAME",), (("a",), ("b",)), ("luce",), "")
    >>> print(found)
    a.yaml:3: two the same [x]
        NAME
        a
        b
    """

    source: Source
    detector: str
    message: str
    #: the repeated items, one row each, under these columns
    columns: Tuple[str, ...]
    rows: Tuple[Tuple[str, ...], ...]
    #: the appliances it is about, for --appliance
    appliances: Tuple[str, ...]
    #: where the fix belongs when it isn't homino: "automate-home: …"
    hint: str

    def __str__(self) -> str:
        from home.cli import output

        lines = [
            "{}: {} [{}]".format(self.source, self.message, self.detector)
        ]
        if self.rows:
            table = output.table(self.columns, self.rows)
            lines += ["    " + line for line in table.splitlines()]
        if self.hint:
            lines.append("    " + self.hint)
        return "\n".join(lines)


class Detector:
    ID = ""

    def findings(self, configuration: Configuration) -> Iterator[Finding]:
        raise NotImplementedError

    def finding(
        self,
        source: Source,
        message: str,
        columns: Sequence[str],
        rows: Sequence[Sequence[str]],
        appliances: Sequence[str],
        hint: str = "",
    ) -> Finding:
        return Finding(
            source,
            self.ID,
            message,
            tuple(columns),
            tuple(tuple(row) for row in rows),
            tuple(sorted(set(appliances))),
            hint,
        )


def show(value: Any) -> str:
    """
    A field's value, short.

    >>> show([Tagged("sound.player.event.fade_in.volume_scale.Event",
    ...     {"value": 30})])
    'sound.player.fade_in.volume_scale 30'
    >>> show(Tagged("home.event.sleepiness.Event.Awake", ""))
    'sleepiness.Awake'
    >>> show(["a", "b"]), show(None), show(7)
    ('a, b', '', '7')
    """
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(show(item) for item in value)
    if isinstance(value, Tagged):
        name = short_tag(value.tag)
        if isinstance(value.value, dict) and "value" in value.value:
            return "{} {}".format(name, value.value["value"])
        if value.value not in ("", None, {}, []):
            return "{} {}".format(name, show(value.value))
        return name
    if isinstance(value, dict):
        return ", ".join("{}: {}".format(k, show(v)) for k, v in value.items())
    return str(value)


def short_tag(tag: str) -> str:
    """
    >>> short_tag("home.appliance.light.event.forced.Event.Off")
    'light.forced.Off'
    >>> short_tag("knx_plugin.trigger.dpt_switch.On")
    'knx_plugin.trigger.dpt_switch.On'
    """
    for prefix in ("home.appliance.", "home.event."):
        if tag.startswith(prefix):
            tag = tag[len(prefix) :]
    return tag.replace(".event.", ".").replace(".Event", "")


def numbered(name: str) -> str:
    """
    A name with its numbers replaced by ``#``.

    >>> numbered("giorni feriali wakeup time 12")
    'giorni feriali wakeup time #'
    """
    return re.sub(r"\d+", "#", name)


def natural(name: str) -> List[Any]:
    """
    A sort key putting "time 2" before "time 10".

    >>> sorted(["t 10", "t 2"], key=natural)
    ['t 2', 't 10']
    """
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", name)]


def event_tags(schedule: Schedule) -> Tuple[str, ...]:
    """The tags of the events a schedule sends, without their values."""
    return tuple(
        item.tag if isinstance(item, Tagged) else type(item).__name__
        for field in EVENT_FIELDS
        for item in (schedule.fields.get(field) or [])
    )


def reached(
    configuration: Configuration, schedule: Schedule
) -> List[Performer]:
    """The performers a schedule sends to, through a group or by name."""
    return [
        p
        for p in configuration.performers
        if p.name in schedule.for_performers
        or set(p.in_groups) & set(schedule.for_groups)
    ]
