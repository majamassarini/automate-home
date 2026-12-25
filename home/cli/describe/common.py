# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What every kind ``homectl describe`` shows has in common: how a kind is
described and the pieces of text. The appliance types and events by
name are :mod:`home.explain.contracts`.
"""

from abc import ABC, abstractmethod
from typing import Any, ClassVar, Dict, List, Optional

from home.cli import output
from home.configuration import Configuration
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
