# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
The resources of a configuration, as data (CONFIGURATION_FORMAT.md).

A resource is read, not built: its tagged values (an event, a protocol
trigger, a command, an ``!address``) stay :class:`Tagged`, so reading a
configuration needs no plugin and creates no device object.
"""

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
    ... )
    >>> spec = commands.spec()
    >>> spec["in groups"]  # in any order, so sorted
    ['bath players', 'wakeup players']
    >>> spec["commands"]
    [!soco_plugin.command.Play {'addresses': ['bagno']}]
    """

    KIND: ClassVar[str] = "performer"

    name: str
    for_appliance: str
    in_groups: List[str]
    triggers: List[Any]
    commands: List[Any]
    source: Source = field(compare=False)

    def spec(self) -> Dict[str, Any]:
        return {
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

    The performers whose protocol triggers start it:

    >>> turn_off.performer_references()
    ['sonos triggers bath']
    """

    KIND: ClassVar[str] = "schedule"

    # The fields of a schedule type naming the performers whose protocol
    # triggers start it. Like a group, each names a group or a performer.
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

    def performer_references(self) -> List[str]:
        """The names in the type's own performer fields."""
        return [
            self.fields[name]
            for name in self.PERFORMER_FIELDS
            if isinstance(self.fields.get(name), str)
        ]


KINDS = (Appliance, Performer, Group, Schedule)
