# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The resources of a configuration, as data (CONFIGURATION_FORMAT.md).

A resource is read, not built: its tagged values (an event, a protocol
trigger, a command, an ``!address``) stay :class:`Tagged`, so reading a
configuration needs no plugin and creates no device object.
"""

import enum
from dataclasses import dataclass, field
from typing import Any, ClassVar, Dict, List, Optional


@dataclass(frozen=True)
class Source:
    """Where a resource is written: a file of the configuration and a
    line.

    >>> print(Source("sonos/bagno.yaml", 12))
    sonos/bagno.yaml:12
    """

    path: str  # relative to the configuration directory, with "/"
    line: int  # from 1

    def __str__(self) -> str:
        return "{}:{}".format(self.path, self.line)


class Tagged(object):
    """A tagged YAML value, kept as its tag and its value, e.g.
    ``!knx_plugin.trigger.dpt_switch.On {addresses: [...]}``.

    Two tagged values are equal when tag and value are:

    >>> off = Tagged("switch.Event.Off", "")
    >>> off
    !switch.Event.Off ''
    >>> off == Tagged("switch.Event.Off", "")
    True
    >>> off == Tagged("switch.Event.On", "")
    False
    >>> Tagged("address", "knx.sonos_bagno_switch")
    !address 'knx.sonos_bagno_switch'
    """

    __slots__ = ("tag", "value")

    def __init__(self, tag: str, value: Any):
        """
        :param tag: the tag without its "!"
        :param value: the scalar, list or mapping it tags
        """
        self.tag = tag
        self.value = value

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Tagged)
            and self.tag == other.tag
            and self.value == other.value
        )

    def __repr__(self) -> str:
        return "!{} {!r}".format(self.tag, self.value)


@dataclass
class Appliance:
    """
    A device's state machine (``kind: appliance``).

    Where it is written isn't part of it: the same appliance read from
    two files is equal.

    >>> bagno = Appliance(
    ...     "Sonos Bagno", "sound.player", "Sound Players", [], [],
    ...     Source("bagno.yaml", 1),
    ... )
    >>> bagno.spec()["collection"]
    'Sound Players'
    >>> bagno == Appliance(
    ...     "Sonos Bagno", "sound.player", "Sound Players", [], [],
    ...     Source("all.yaml", 40),
    ... )
    True
    """

    KIND: ClassVar[str] = "appliance"

    name: str
    type: str  # e.g. "sound.player"
    collection: str
    events: List[Any]
    events_disabled: List[Any]  # set the state once, never updated
    source: Source = field(compare=False)

    def spec(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "collection": self.collection,
            "events": self.events,
            "events_disabled": self.events_disabled,
        }


class Role(enum.Enum):
    """
    What a performer is for, written as its ``role:`` (homino#91):

    * ``input``: triggers only, turning device messages into events;
    * ``main``: commands only, the appliance's main, wanted behaviour, run
      on every change of its appliance, whatever caused it; one per
      appliance;
    * ``scenario``: triggers and commands, a behaviour designed for a
      special button: its commands, not the main ones, run for the
      changes its own triggers cause;
    * ``action``: commands sent even though nothing changed, run only by
      the performer's own schedules or triggers.

    >>> Role("main")
    <Role.MAIN: 'main'>
    >>> [role.value for role in Role]
    ['input', 'main', 'scenario', 'action']
    """

    INPUT = "input"
    MAIN = "main"
    SCENARIO = "scenario"
    ACTION = "action"

    @classmethod
    def described(cls) -> str:
        """
        The roles, as a sentence lists them.

        >>> Role.described()
        'input, main, scenario or action'
        """
        names = [role.value for role in cls]
        return "{} or {}".format(", ".join(names[:-1]), names[-1])


@dataclass
class Performer:
    """
    The triggers and commands connecting an appliance to a device
    (``kind: performer``). It receives the events of the schedules sent
    to it directly or to one of its groups.

    >>> commands = Performer(
    ...     "sonos commands bath",
    ...     "Sonos Bagno",
    ...     ["wakeup players", "bath players"],
    ...     [],
    ...     [Tagged("soco_plugin.command.Play", {"addresses": ["bagno"]})],
    ...     Source("bagno.yaml", 6),
    ...     Role.MAIN,
    ... )
    >>> spec = commands.spec()
    >>> spec["in groups"]  # in any order, so sorted
    ['bath players', 'wakeup players']
    >>> spec["commands"]
    [!soco_plugin.command.Play {'addresses': ['bagno']}]
    >>> spec["role"]
    'main'

    A performer written without a role (``None``, until the
    configuration is migrated) leaves it out, so the configuration's
    revision stays the same:

    >>> "role" in Performer("p", "luce", [], [], [], Source("a.yaml", 1), None).spec()
    False
    """

    KIND: ClassVar[str] = "performer"

    name: str
    for_appliance: str
    in_groups: List[str]
    triggers: List[Any]
    commands: List[Any]
    source: Source = field(compare=False)
    role: Optional[Role]

    def spec(self) -> Dict[str, Any]:
        role = {"role": self.role.value} if self.role else {}
        return {
            **role,
            "for appliance": self.for_appliance,
            "in groups": sorted(self.in_groups),
            "triggers": self.triggers,
            "commands": self.commands,
        }


@dataclass
class Group:
    """
    A channel that performers join and schedules send to
    (``kind: group``).

    >>> Group("wakeup players", None, Source("bagno.yaml", 1)).spec()
    {'description': None}
    """

    KIND: ClassVar[str] = "group"

    name: str
    description: Optional[str]
    source: Source = field(compare=False)

    def spec(self) -> Dict[str, Any]:
        return {"description": self.description}


@dataclass
class Schedule:
    """
    When to send which events, and to whom (``kind: schedule``). Its
    type's own fields are kept as written.

    >>> turn_off = Schedule(
    ...     "turn sonos off after 1 hours",
    ...     "protocol.delay.own_events",
    ...     [],
    ...     ["sonos commands bath"],
    ...     {
    ...         "when triggered performers": "sonos triggers bath",
    ...         "timeout seconds": 3600,
    ...         "notify events": [Tagged("switch.Event.Off", "")],
    ...     },
    ...     Source("wakeup.yaml", 8),
    ... )
    >>> for field, value in turn_off.spec().items():
    ...     print("{}: {}".format(field, value))
    when triggered performers: sonos triggers bath
    timeout seconds: 3600
    notify events: [!switch.Event.Off '']
    type: protocol.delay.own_events
    for groups: []
    for performers: ['sonos commands bath']

    The performers it names, and those whose protocol triggers start it:

    >>> turn_off.performer_references()
    ['sonos triggers bath']
    >>> turn_off.starter_references()
    ['sonos triggers bath']

    A timer's ``to performers`` receive its later events, and a
    cancellable delay's ``unless before triggered performers`` stop it:
    they are named, but don't start it.

    >>> timer = Schedule("scene", "protocol.timer", [], [], {
    ...     "when triggered performers": "button",
    ...     "to performers": "light",
    ... }, Source("scenes.yaml", 1))
    >>> timer.performer_references(), timer.starter_references()
    (['button', 'light'], ['button'])
    """

    KIND: ClassVar[str] = "schedule"

    # The fields of a schedule type naming performers: whose protocol
    # triggers start it, stop it, or that receive its later events. Like a
    # group, each names a group or a performer.
    PERFORMER_FIELDS: ClassVar[tuple] = (
        "when triggered performers",
        "unless before triggered performers",
        "to performers",
        "when A is triggered by performer",
        "and B is triggered by performer",
        "and A is not reset by performer",
        "and B is not reset by performer",
    )

    name: str
    type: str  # e.g. "state.entering.delay"
    for_groups: List[str]
    for_performers: List[str]
    fields: Dict[str, Any]  # the type's own fields, e.g. "notify events"
    source: Source = field(compare=False)

    def spec(self) -> Dict[str, Any]:
        spec = dict(self.fields)
        spec["type"] = self.type
        spec["for groups"] = sorted(self.for_groups)
        spec["for performers"] = sorted(self.for_performers)
        return spec

    # The performer fields whose protocol triggers start it.
    STARTER_FIELDS: ClassVar[tuple] = (
        "when triggered performers",
        "when A is triggered by performer",
        "and B is triggered by performer",
    )

    def performer_references(self) -> List[str]:
        """The names in the type's own performer fields."""
        return self._references(self.PERFORMER_FIELDS)

    def starter_references(self) -> List[str]:
        """The names in the fields whose protocol triggers start it."""
        return self._references(self.STARTER_FIELDS)

    def _references(self, fields: tuple) -> List[str]:
        return [
            self.fields[name]
            for name in fields
            if isinstance(self.fields.get(name), str)
        ]


KINDS = (Appliance, Performer, Group, Schedule)
