# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What ``homectl get`` lists: the configuration's resources (appliances,
performers, groups, schedules), and the appliance types and events
automate-home defines.

>>> from home.configuration import Configuration
>>> from home.configuration.resource import Appliance, Source
>>> configuration = Configuration({})
>>> configuration.add(Appliance(
...     "luce 34", "light", "terrazzo", [], [], Source("appliances.yaml", 3)
... ))
>>> appliances = Appliances(configuration)
>>> [appliances.row(a) for a in appliances.items(Filters())]
[['luce 34', 'light', 'terrazzo', 'appliances.yaml:3']]
>>> appliances.items(Filters(type="sound"))
[]
"""

import enum
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import (
    Any,
    ClassVar,
    Dict,
    FrozenSet,
    List,
    Optional,
    Set,
    Tuple,
    Type,
)

import home
from home.appliance import contract
from home.configuration import Configuration
from home.configuration.build import _attribute
from home.configuration.resource import (
    Appliance,
    Group,
    Performer,
    Schedule,
)


@dataclass(frozen=True)
class Filters:
    """
    The ``get`` filters.

    - ``appliance``: the resources around one appliance: its performers,
      the groups they join, the schedules sending to them;
    - ``collection``: the same, for every appliance of a collection;
    - ``type``: a type and the types under it (``light`` matches
      ``light.zone``), of an appliance, a schedule or an appliance type.
    """

    appliance: Optional[str] = None
    collection: Optional[str] = None
    type: Optional[str] = None

    def given(self) -> Set[str]:
        """
        >>> sorted(Filters(type="light", collection="terrazzo").given())
        ['collection', 'type']
        """
        return {name for name, value in vars(self).items() if value}

    def text(self) -> str:
        """
        The filters given, as they were written.

        >>> Filters(type="light", collection="terrazzo").text()
        "--collection 'terrazzo' --type 'light'"
        """
        return " ".join(
            "--{} {!r}".format(name, getattr(self, name))
            for name in sorted(self.given())
        )


def is_type(value: str, prefix: str) -> bool:
    """
    >>> is_type("light.zone", "light"), is_type("lighting", "light")
    (True, False)
    """
    return value == prefix or value.startswith(prefix + ".")


class Kind(ABC):
    """A kind of thing ``get`` lists."""

    NAME: ClassVar[str]  # singular, as resources' "kind" field
    PLURAL: ClassVar[str]
    COLUMNS: ClassVar[Tuple[str, ...]]
    FILTERS: ClassVar[FrozenSet[str]]

    @abstractmethod
    def items(self, filters: Filters) -> List[Any]: ...

    @abstractmethod
    def name(self, item: Any) -> str: ...

    @abstractmethod
    def row(self, item: Any) -> List[str]: ...

    @abstractmethod
    def document(self, item: Any) -> Dict[str, Any]: ...

    def source(self, item: Any) -> Optional[str]:
        return None


class _Resources(Kind):
    """A kind of resource of the configuration."""

    FILTERS = frozenset({"appliance", "collection"})

    def __init__(self, configuration: Configuration):
        self._configuration = configuration

    def name(self, item: Any) -> str:
        return item.name

    def document(self, item: Any) -> Dict[str, Any]:
        return dict(kind=item.KIND, name=item.name, **item.spec())

    def source(self, item: Any) -> Optional[str]:
        return str(item.source)

    def _appliances(self, filters: Filters) -> Optional[Set[str]]:
        """The names of the appliances the filters select, or None when
        they select none in particular."""
        if not (filters.appliance or filters.collection):
            return None
        return {
            appliance.name
            for appliance in self._configuration.appliances
            if filters.appliance in (None, appliance.name)
            and filters.collection in (None, appliance.collection)
        }

    def _performers(self, filters: Filters) -> List[Performer]:
        names = self._appliances(filters)
        return [
            performer
            for performer in self._configuration.performers
            if names is None or performer.for_appliance in names
        ]


class Appliances(_Resources):
    NAME = "appliance"
    PLURAL = "appliances"
    COLUMNS = ("NAME", "TYPE", "COLLECTION", "SOURCE")
    FILTERS = frozenset({"appliance", "collection", "type"})

    def items(self, filters: Filters) -> List[Appliance]:
        names = self._appliances(filters)
        return [
            appliance
            for appliance in self._configuration.appliances
            if (names is None or appliance.name in names)
            and (not filters.type or is_type(appliance.type, filters.type))
        ]

    def row(self, item: Appliance) -> List[str]:
        return [item.name, item.type, item.collection, str(item.source)]


class Performers(_Resources):
    NAME = "performer"
    PLURAL = "performers"
    COLUMNS = (
        "NAME",
        "ROLE",
        "APPLIANCE",
        "GROUPS",
        "TRIGGERS",
        "COMMANDS",
        "SOURCE",
    )

    def items(self, filters: Filters) -> List[Performer]:
        return self._performers(filters)

    def row(self, item: Performer) -> List[str]:
        return [
            item.name,
            item.role.value if item.role else "",
            item.for_appliance,
            ", ".join(sorted(item.in_groups)),
            str(len(item.triggers)),
            str(len(item.commands)),
            str(item.source),
        ]


class Groups(_Resources):
    NAME = "group"
    PLURAL = "groups"
    COLUMNS = ("NAME", "PERFORMERS", "DESCRIPTION", "SOURCE")

    def items(self, filters: Filters) -> List[Group]:
        groups = self._configuration.groups
        if self._appliances(filters) is None:
            return groups
        joined = {
            group
            for performer in self._performers(filters)
            for group in performer.in_groups
        }
        return [group for group in groups if group.name in joined]

    def row(self, item: Group) -> List[str]:
        return [
            item.name,
            str(len(self._configuration.performers_in(item.name))),
            item.description or "",
            str(item.source),
        ]


class Schedules(_Resources):
    NAME = "schedule"
    PLURAL = "schedules"
    COLUMNS = ("NAME", "TYPE", "TO", "SOURCE")
    FILTERS = frozenset({"appliance", "collection", "type"})

    def items(self, filters: Filters) -> List[Schedule]:
        schedules = self._configuration.schedules
        if self._appliances(filters) is not None:
            sending = {
                schedule.name
                for performer in self._performers(filters)
                for schedule in self._configuration.schedules_for(
                    performer.name
                )
            }
            schedules = [s for s in schedules if s.name in sending]
        return [
            schedule
            for schedule in schedules
            if not filters.type or is_type(schedule.type, filters.type)
        ]

    def row(self, item: Schedule) -> List[str]:
        return [
            item.name,
            item.type,
            ", ".join(sorted(item.for_groups) + sorted(item.for_performers)),
            str(item.source),
        ]


class Types(Kind):
    """
    The appliance types, named as a configuration writes them.

    >>> types = Types()
    >>> [types.name(t) for t in types.items(Filters(type="sound"))]
    ['sound.player']
    >>> types.row(types.items(Filters(type="light.presence"))[0])
    ['light.presence', 'A light that only the user turns on, and that turns itself off when everybody leaves.']
    """

    NAME = "type"
    PLURAL = "types"
    COLUMNS = ("NAME", "DESCRIPTION")
    FILTERS = frozenset({"type"})

    def items(self, filters: Filters) -> List[Tuple[str, type]]:
        found = []
        for tag in sorted(set(home.appliance.registry)):
            if tag.startswith("home.") or not tag.endswith(".Appliance"):
                continue
            name = tag[: -len(".Appliance")]
            if not filters.type or is_type(name, filters.type):
                found.append((name, _attribute(home.appliance, tag)))
        return found

    def name(self, item: Tuple[str, type]) -> str:
        return item[0]

    def row(self, item: Tuple[str, type]) -> List[str]:
        return [item[0], _summary(item[1])]

    def document(self, item: Tuple[str, type]) -> Dict[str, Any]:
        """The type and its contract: states, events and transitions."""
        data = contract.of(item[1]).to_dict()
        del data["type"]
        return dict(
            kind=self.NAME,
            name=item[0],
            description=_summary(item[1]),
            **data,
        )


class Events(Kind):
    """
    The events: an enum event and its values, or a valued event and the
    kind of its value.

    >>> events = Events()
    >>> rows = {events.name(e): events.row(e) for e in events.items(Filters())}
    >>> rows["home.event.presence.Event"]
    ['home.event.presence.Event', 'On, Off']
    >>> rows["sound.player.event.volume.Event"]
    ['sound.player.event.volume.Event', 'int']
    """

    NAME = "event"
    PLURAL = "events"
    COLUMNS = ("NAME", "VALUES")
    FILTERS = frozenset()

    def items(self, filters: Filters) -> List[Tuple[str, type]]:
        found: Dict[str, type] = {}
        for name, klass in home.event.registry.items():
            if (
                isinstance(klass, enum.EnumMeta)
                and name.endswith("." + klass.__name__)
                and klass is not home.event.enumeration.Enum
            ):
                found[name] = klass
        for name in home.appliance.data.registry:
            klass = _attribute(home.appliance, name)
            if klass not in _VALUES:
                found[name] = klass
        return sorted(found.items())

    def name(self, item: Tuple[str, type]) -> str:
        return item[0]

    def row(self, item: Tuple[str, type]) -> List[str]:
        values = _values(item[1])
        return [
            item[0],
            values if isinstance(values, str) else ", ".join(values),
        ]

    def document(self, item: Tuple[str, type]) -> Dict[str, Any]:
        values = _values(item[1])
        if isinstance(values, str):
            return dict(kind=self.NAME, name=item[0], value=values)
        return dict(kind=self.NAME, name=item[0], values=values)


# The value of each valued event base, from the most specific.
_VALUES: Dict[type, str] = {
    home.appliance.event.Str: "str",
    home.appliance.event.Float: "float",
    home.appliance.event.Int: "int",
}


def _values(klass: type) -> Any:
    """The members of an enum event, or the kind of a valued event's
    value."""
    if isinstance(klass, enum.EnumMeta):
        return [member.name for member in klass]  # type: ignore[var-annotated]
    return next(v for base, v in _VALUES.items() if issubclass(klass, base))


def _summary(klass: type) -> str:
    """The first sentence of a class's docstring, unless it starts with an
    example.

    >>> _summary(home.appliance.sensor.motion.Appliance)
    'Follows a motion detector: Spotted or Missed.'
    >>> _summary(home.appliance.light.Appliance)
    'A courtesy light that follows the sun.'
    >>> _summary(type("Undocumented", (), {}))
    ''
    >>> _summary(type("Example", (), {"__doc__": ">>> 1 + 1"}))
    ''
    """
    paragraph = (klass.__doc__ or "").strip().split("\n\n")[0]
    words = " ".join(line.strip() for line in paragraph.splitlines())
    if words.startswith(">>>"):
        return ""
    end = words.find(". ")
    return words if end < 0 else words[: end + 1]


KINDS: Tuple[Type[Kind], ...] = (
    Appliances,
    Performers,
    Groups,
    Schedules,
    Types,
    Events,
)


def kind_named(word: str) -> Optional[Type[Kind]]:
    """
    A kind by its singular or plural name.

    >>> kind_named("appliance") is kind_named("appliances") is Appliances
    True
    >>> print(kind_named("lights"))
    None
    """
    for kind in KINDS:
        if word in (kind.NAME, kind.PLURAL):
            return kind
    return None
