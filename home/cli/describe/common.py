# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What every kind ``homectl describe`` shows has in common: how a kind is
described, the appliance types and events by name, and the pieces of
text.
"""

import enum
import functools
from abc import ABC, abstractmethod
from typing import Any, ClassVar, Dict, FrozenSet, List, Optional

import home
from home.appliance import contract
from home.cli import output
from home.configuration import Configuration
from home.configuration.build import _attribute
from home.configuration.wiring import event_name


class Describer(ABC):
    """How ``describe`` shows one kind of thing."""

    KIND: ClassVar[str]  # singular, as resources' "kind" field

    @abstractmethod
    def describe(self, name: str) -> Optional[Dict[str, Any]]:
        """The description, as data, or None when there is no such
        thing."""

    @abstractmethod
    def text(self, description: Dict[str, Any]) -> str:
        """The description, to read."""


class ConfigurationDescriber(Describer):
    """Describes a resource of a configuration."""

    def __init__(self, configuration: Configuration):
        self.configuration = configuration


class AutomateHomeDescriber(Describer):
    """Describes an appliance type or an event of automate-home."""


def appliance_type(name: str) -> Optional[type]:
    """
    The class of an appliance type, as a configuration names it.

    >>> appliance_type("light.presence") is home.appliance.light.presence.Appliance
    True
    >>> print(appliance_type("lamp"))
    None
    """
    try:
        return _attribute(home.appliance, name + ".Appliance")
    except (AttributeError, KeyError, TypeError):
        return None


def event_type(name: str) -> Optional[str]:
    """
    The event type of an event's name: itself for an event carrying a
    value, without its value for an enum event. None for a name that is
    not an event.

    >>> event_type("home.event.presence.Event.On")
    'home.event.presence.Event'
    >>> event_type("sound.player.event.volume.Event")
    'sound.player.event.volume.Event'
    >>> print(event_type("switch.Event.Off"))
    None
    """
    if name in home.appliance.data.registry:
        return name
    base = name.rpartition(".")[0]
    if isinstance(home.event.registry.get(base), enum.EnumMeta):
        return base
    return None


@functools.lru_cache(maxsize=None)
def contract_of(type_name: str) -> Optional[contract.Contract]:
    """The contract of an appliance type, by name, explored once."""
    klass = appliance_type(type_name)
    return contract.of(klass) if klass is not None else None


@functools.lru_cache(maxsize=None)
def used_by(type_name: str) -> Optional[FrozenSet[str]]:
    """
    The event types some state of the appliance type reacts to or keeps,
    or None for a type automate-home doesn't have.

    >>> "home.event.presence.Event" in used_by("light.presence")
    True
    >>> print(used_by("lamp"))
    None
    """
    found = contract_of(type_name)
    if found is None:
        return None
    used = set()
    for state in found.states.values():
        used.update(state.reacts_to)
        used.update(state.stores)
    return frozenset(used)


def ignores(type_name: str, event: str) -> bool:
    """
    Whether no state of the appliance type reacts to or keeps the event.
    An unknown type ignores nothing: nothing is known about it.

    >>> ignores("light.presence", "home.appliance.light.event.forced.Event.On")
    False
    >>> ignores("light.presence", "home.event.sleepiness.Event.Awake")
    True
    >>> ignores("lamp", "home.event.sleepiness.Event.Awake")
    False
    """
    used = used_by(type_name)
    return used is not None and event_type(event) not in used


def tag(value: Any) -> str:
    """An event's name, or what else is written."""
    name = event_name(value)
    return name if name is not None else str(value)


def entry(event: Any) -> Dict[str, Any]:
    """
    A written event, as data: its name, and its value when it carries
    one. What isn't an event is kept apart.

    >>> from home.configuration.resource import Tagged
    >>> entry(Tagged("home.event.presence.Event.On", ""))
    {'event': 'home.event.presence.Event.On'}
    >>> entry(Tagged("sound.player.event.playlist.Event", {"value": "Morning"}))
    {'event': 'sound.player.event.playlist.Event', 'value': 'Morning'}
    >>> entry(30)
    {'not an event': 30}
    """
    name = event_name(event)
    if name is None:
        return {"not an event": event}
    found: Dict[str, Any] = {"event": name}
    if isinstance(event.value, dict) and "value" in event.value:
        found["value"] = event.value["value"]
    return found


def entry_text(found: Dict[str, Any]) -> str:
    """
    >>> entry_text({"event": "sound.player.event.volume.Event", "value": 15})
    'sound.player.event.volume.Event = 15'
    >>> entry_text({"not an event": 30})
    '30 (not an event)'
    """
    if "event" not in found:
        return "{} (not an event)".format(found["not an event"])
    if "value" in found:
        return "{} = {}".format(found["event"], found["value"])
    return found["event"]


def names(events: List[Any]) -> str:
    """
    >>> from home.configuration.resource import Tagged
    >>> names([Tagged("home.event.presence.Event.On", ""), 30])
    'home.event.presence.Event.On, 30'
    >>> names([])
    '-'
    """
    return ", ".join(tag(event) for event in events) or "-"


def flags(values: Dict[str, bool]) -> str:
    """
    >>> flags({"is_on": True, "is_fading": False})
    'is_on: true  is_fading: false'
    """
    return "  ".join(
        "{}: {}".format(flag, "true" if value else "false")
        for flag, value in values.items()
    )


def table(title: str, columns: List[str], rows: List[List[str]]) -> List[str]:
    """
    A titled table, or the title and "-" when it has no rows.

    >>> print("\\n".join(table("Groups", ["NAME"], [["wakeup"]])))
    Groups:
      NAME
      wakeup
    >>> table("Groups", ["NAME"], [])
    ['Groups: -']
    """
    if not rows:
        return [title + ": -"]
    return [title + ":"] + [
        "  " + line for line in output.table(columns, rows).splitlines()
    ]


def senders_text(senders: List[Dict[str, str]], indent: str) -> List[str]:
    """Who sends, each after the source of what sends."""
    return [
        "{}{}  {}".format(indent, sender["source"], sender["sender"])
        for sender in senders
    ]
