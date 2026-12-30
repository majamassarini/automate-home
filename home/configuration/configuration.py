# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import datetime
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union

from home.configuration.resource import (
    KINDS,
    Appliance,
    Group,
    Performer,
    Schedule,
    Source,
    Tagged,
)

Resource = Union[Appliance, Performer, Group, Schedule]


@dataclass(frozen=True)
class Problem:
    """Something wrong in a configuration, where it is written.

    >>> print(Problem(Source("a.yaml", 3), "'y' needs 'collection'"))
    a.yaml:3: 'y' needs 'collection'
    """

    source: Source
    message: str

    def __str__(self) -> str:
        return "{}: {}".format(self.source, self.message)


class Configuration(object):
    """
    The resources of a configuration directory and how they refer to each
    other.

    The problems found while reading it (a duplicate name, a reference to
    a resource that doesn't exist) are collected in :attr:`problems`
    instead of being raised one by one.

    A configuration is usually read with :func:`home.configuration.load`,
    but it can be built in code:

    >>> import datetime
    >>> here = Source("bagno.yaml", 1)
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(
    ...     Appliance(
    ...         "Sonos Bagno", "sound.player", "Sound Players", [], [], here
    ...     )
    ... )
    >>> configuration.add(Group("wakeup players", None, here))
    >>> from home.configuration.resource import Role
    >>> configuration.add(
    ...     Performer(
    ...         "sonos commands bath",
    ...         "Sonos Bagno",
    ...         ["wakeup players"],
    ...         [],
    ...         [],
    ...         here,
    ...         Role.MAIN,
    ...     )
    ... )
    >>> configuration.add(
    ...     Schedule(
    ...         "christmas",
    ...         "date",
    ...         ["wakeup players"],
    ...         ["sonos commands kitchen"],
    ...         {"run_date": datetime.date(2026, 12, 25)},
    ...         Source("christmas.yaml", 1),
    ...     )
    ... )

    A second resource with the same kind and name is a problem; the first
    one is kept:

    >>> configuration.add(
    ...     Appliance(
    ...         "Sonos Bagno", "light", "Lights", [], [], Source("x.yaml", 4)
    ...     )
    ... )
    >>> [a.type for a in configuration.appliances]
    ['sound.player']

    :meth:`check` adds a problem for every dangling reference:

    >>> import textwrap
    >>> configuration.check()
    >>> for problem in configuration.problems:
    ...     print(textwrap.fill(str(problem), 70))
    christmas.yaml:1: schedule 'christmas' sends to performer 'sonos
    commands kitchen', which doesn't exist
    x.yaml:4: appliance 'Sonos Bagno' is already defined at bagno.yaml:1

    The queries follow the references:

    >>> [g.name for g in configuration.groups]
    ['wakeup players']
    >>> [p.name for p in configuration.performers_in("wakeup players")]
    ['sonos commands bath']
    >>> [s.name for s in configuration.schedules_for("sonos commands bath")]
    ['christmas']

    :meth:`dump` gives plain data, a date included:

    >>> configuration.dump()[-1]["run_date"]
    {'!!date': '2026-12-25'}
    """

    def __init__(self, addresses: Dict[str, Any]):
        """
        :param addresses: the values of the ``!address`` tags; they are
            part of the revision
        """
        self._addresses = addresses
        self._resources: Dict[str, Dict[str, Any]] = {
            kind.KIND: {} for kind in KINDS
        }
        self.problems: List[Problem] = []

    def add(self, resource: Resource) -> None:
        resources = self._resources[resource.KIND]
        if resource.name in resources:
            self.problem(
                resource.source,
                "{} {!r} is already defined at {}".format(
                    resource.KIND,
                    resource.name,
                    resources[resource.name].source,
                ),
            )
        else:
            resources[resource.name] = resource

    def problem(self, source: Source, message: str) -> None:
        self.problems.append(Problem(source, message))

    @property
    def appliances(self) -> List[Appliance]:
        return list(self._resources[Appliance.KIND].values())

    @property
    def performers(self) -> List[Performer]:
        return list(self._resources[Performer.KIND].values())

    @property
    def groups(self) -> List[Group]:
        return list(self._resources[Group.KIND].values())

    @property
    def schedules(self) -> List[Schedule]:
        return list(self._resources[Schedule.KIND].values())

    def appliance(self, name: str) -> Optional[Appliance]:
        return self._resources[Appliance.KIND].get(name)

    def performer(self, name: str) -> Optional[Performer]:
        return self._resources[Performer.KIND].get(name)

    def group(self, name: str) -> Optional[Group]:
        return self._resources[Group.KIND].get(name)

    def schedule(self, name: str) -> Optional[Schedule]:
        return self._resources[Schedule.KIND].get(name)

    def performers_of(self, appliance: str) -> List[Performer]:
        """The performers for the appliance."""
        return [p for p in self.performers if p.for_appliance == appliance]

    def performers_in(self, group: str) -> List[Performer]:
        """The performers that joined the group."""
        return [p for p in self.performers if group in p.in_groups]

    def schedules_for(self, performer: str) -> List[Schedule]:
        """The schedules sending their events to the performer, directly
        or through one of its groups."""
        found = self.performer(performer)
        groups = set(found.in_groups) if found else set()
        return [
            s
            for s in self.schedules
            if performer in s.for_performers or groups & set(s.for_groups)
        ]

    def schedules_started_by(self, performer: str) -> List[Schedule]:
        """The schedules the performer's protocol triggers start: one of
        their starting fields names the performer or one of its
        groups."""
        names = self._names(performer)
        return [
            s for s in self.schedules if names & set(s.starter_references())
        ]

    def schedules_naming(self, performer: str) -> List[Schedule]:
        """The schedules one of whose performer fields names the performer
        or one of its groups: those it starts, stops, or that send it
        their later events."""
        names = self._names(performer)
        return [
            s for s in self.schedules if names & set(s.performer_references())
        ]

    def _names(self, performer: str) -> set:
        found = self.performer(performer)
        return {performer} | (set(found.in_groups) if found else set())

    def check(self) -> None:
        """Collect a problem for every reference to a resource that doesn't
        exist."""
        for performer in self.performers:
            if not self.appliance(performer.for_appliance):
                self.problem(
                    performer.source,
                    "performer {!r} is for appliance {!r}, which doesn't"
                    " exist".format(performer.name, performer.for_appliance),
                )
            for group in performer.in_groups:
                self._check_group(performer.source, performer.name, group)
        for schedule in self.schedules:
            for group in schedule.for_groups:
                self._check_group(schedule.source, schedule.name, group)
            for performer_name in schedule.for_performers:
                if not self.performer(performer_name):
                    self.problem(
                        schedule.source,
                        "schedule {!r} sends to performer {!r}, which"
                        " doesn't exist".format(schedule.name, performer_name),
                    )
            for name in schedule.performer_references():
                if not (self.group(name) or self.performer(name)):
                    self.problem(
                        schedule.source,
                        "schedule {!r} names {!r}, which is neither a group"
                        " nor a performer".format(schedule.name, name),
                    )
        self.problems.sort(key=lambda p: (p.source.path, p.source.line))

    def _check_group(self, source: Source, name: str, group: str) -> None:
        if not self.group(group):
            self.problem(
                source,
                "{!r} names group {!r}, which isn't declared".format(
                    name, group
                ),
            )

    def dump(self) -> List[Dict[str, Any]]:
        """
        The resources as plain data, in a canonical order: by kind, then by
        name. Where they are written is left out, so the same resources
        dump the same however they are split into files.
        """
        dumped = []
        for kind in KINDS:
            resources = self._resources[kind.KIND]
            for name in sorted(resources):
                dumped.append(
                    dict(
                        kind=kind.KIND,
                        name=name,
                        **_plain(resources[name].spec()),
                    )
                )
        return dumped

    @property
    def addresses(self) -> Dict[str, Any]:
        """The values of the ``!address`` tags, as plain data."""
        return _plain(self._addresses)

    @property
    def revision(self) -> str:
        """A hash of the resources and of the addresses they use: equal
        revisions mean the same configuration. Secrets are left out, so
        a copy without them has the same revision."""
        data = json.dumps(
            {"resources": self.dump(), "addresses": self.addresses},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _plain(value: Any) -> Any:
    """The value as JSON data. A tagged value is a one-key mapping from
    its tag; a date keeps its type."""
    if isinstance(value, Tagged):
        return {"!" + value.tag: _plain(value.value)}
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return {"!!" + type(value).__name__: value.isoformat()}
    return value
