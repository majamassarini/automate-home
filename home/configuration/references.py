# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What refers to a resource, and what deleting it takes with it.

A reference is either one name among others in a list (``in groups``,
``for groups``, ``for performers``) or the one name a resource can't do
without (a performer's ``for appliance``, a schedule's ``when triggered
performers`` and the other fields of its type naming performers).

>>> from home.tests.configuration.test_configuration import (
...     ConfigurationDirectory, MANIFESTS)
>>> from home.configuration import load
>>> directory = ConfigurationDirectory(MANIFESTS)
>>> configuration = load(directory.root)
>>> for reference in references_to(configuration, "performer",
...                                "sonos triggers bath"):
...     print(reference)
schedule 'turn sonos off after 1 hours' needs it in 'when triggered performers'

Deleting a resource deletes what needs it, and takes its name out of the
lists naming it. A schedule left sending to nobody is deleted too, and so
is a group whose performers are all deleted:

>>> cascade = Cascade.of(configuration, "performer", "sonos commands bath")
>>> cascade.deleted
[('performer', 'sonos commands bath'), ('group', 'sound players commands for wakeup bath'), ('schedule', 'wake up'), ('schedule', 'turn sonos off after 1 hours')]
>>> cascade.trimmed
{}
>>> cascade = Cascade.of(configuration, "group",
...                      "sound players commands for wakeup bath")
>>> cascade.deleted
[('group', 'sound players commands for wakeup bath'), ('schedule', 'wake up')]
>>> cascade.trimmed
{('performer', 'sonos commands bath'): {'in groups': []}}
>>> directory.cleanup()
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from home.configuration.configuration import Configuration
from home.configuration.resource import Appliance, Group, Performer, Schedule

#: a resource, by kind and name
Key = Tuple[str, str]


@dataclass(frozen=True)
class Reference:
    """A resource naming another in one of its fields."""

    kind: str
    name: str
    field: str
    #: whether the resource can't do without the name, or the name is one
    #: in a list
    needed: bool

    def __str__(self) -> str:
        return "{} {!r} {} it in {!r}".format(
            self.kind,
            self.name,
            "needs" if self.needed else "lists",
            self.field,
        )


def references_to(
    configuration: Configuration, kind: str, name: str
) -> List[Reference]:
    """Every resource naming the resource kind name."""
    found: List[Reference] = []
    if kind == Appliance.KIND:
        found += [
            Reference(Performer.KIND, p.name, "for appliance", True)
            for p in configuration.performers
            if p.for_appliance == name
        ]
    if kind == Group.KIND:
        found += [
            Reference(Performer.KIND, p.name, "in groups", False)
            for p in configuration.performers
            if name in p.in_groups
        ]
    for schedule in configuration.schedules:
        if kind == Group.KIND and name in schedule.for_groups:
            found.append(
                Reference(Schedule.KIND, schedule.name, "for groups", False)
            )
        if kind == Performer.KIND and name in schedule.for_performers:
            found.append(
                Reference(
                    Schedule.KIND, schedule.name, "for performers", False
                )
            )
        if kind in (Performer.KIND, Group.KIND):
            found += [
                Reference(Schedule.KIND, schedule.name, field_name, True)
                for field_name in Schedule.PERFORMER_FIELDS
                if schedule.fields.get(field_name) == name
            ]
    return found


@dataclass
class Cascade:
    """
    What deleting a resource deletes, in order, and the lists it takes
    names out of: the new value of each list field, by resource.
    """

    deleted: List[Key] = field(default_factory=list)
    trimmed: Dict[Key, Dict[str, List[str]]] = field(default_factory=dict)
    #: each name taken out of a list: the resource, its field and the name
    taken_out: List[Tuple[Key, str, str]] = field(default_factory=list)

    @classmethod
    def of(
        cls, configuration: Configuration, kind: str, name: str
    ) -> "Cascade":
        cascade = cls()
        cascade._delete(configuration, (kind, name))
        for key in cascade.deleted:
            cascade.trimmed.pop(key, None)
        cascade.taken_out = [
            t for t in cascade.taken_out if t[0] not in cascade.deleted
        ]
        return cascade

    def describe(self) -> List[str]:
        """
        What it does, one line each, after the resource asked for.

        >>> cascade = Cascade([("group", "g"), ("schedule", "s")], {},
        ...                   [(("performer", "p"), "in groups", "g")])
        >>> print("\\n".join(cascade.describe()))
        delete schedule 's'
        take 'g' out of 'in groups' of performer 'p'
        """
        return ["delete {} {!r}".format(*key) for key in self.deleted[1:]] + [
            "take {!r} out of {!r} of {} {!r}".format(name, field_name, *key)
            for key, field_name, name in self.taken_out
        ]

    def _delete(self, configuration: Configuration, key: Key) -> None:
        if key in self.deleted:
            return
        self.deleted.append(key)
        if key[0] == Performer.KIND:
            self._delete_emptied_groups(configuration, key[1])
        for reference in references_to(configuration, *key):
            holder = (reference.kind, reference.name)
            if holder in self.deleted:
                continue
            if reference.needed:
                self._delete(configuration, holder)
                continue
            lists = self.trimmed.setdefault(holder, {})
            names = lists.get(
                reference.field,
                list(_list(configuration, holder, reference.field)),
            )
            lists[reference.field] = [n for n in names if n != key[1]]
            self.taken_out.append((holder, reference.field, key[1]))
            if reference.kind == Schedule.KIND and not self._targets(
                configuration, holder
            ):
                self._delete(configuration, holder)

    def _delete_emptied_groups(
        self, configuration: Configuration, performer: str
    ) -> None:
        """Delete the performer's groups whose performers are all
        deleted."""
        found = configuration.performer(performer)
        for group in found.in_groups if found else []:
            members = configuration.performers_in(group)
            if all((Performer.KIND, m.name) in self.deleted for m in members):
                self._delete(configuration, (Group.KIND, group))

    def _targets(self, configuration: Configuration, schedule: Key) -> bool:
        """Whether the schedule, trimmed so far, still sends to someone."""
        lists = self.trimmed.get(schedule, {})
        return any(
            lists.get(name, _list(configuration, schedule, name))
            for name in ("for groups", "for performers")
        )


def _list(
    configuration: Configuration, key: Key, field_name: str
) -> List[str]:
    kind, name = key
    if kind == Performer.KIND:
        performer = configuration.performer(name)
        return list(performer.in_groups) if performer else []
    schedule = configuration.schedule(name)
    if schedule is None:
        return []
    if field_name == "for groups":
        return list(schedule.for_groups)
    return list(schedule.for_performers)
