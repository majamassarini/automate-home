# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Events by name: their full names as the configuration's tags and the
appliance contracts write them, shortened for the appliance type
receiving them, and found by what a query names.
"""

import enum
from typing import Any, Optional

import home  # noqa: F401 (for the doctests)
from home.appliance import contract
from home.explain.contracts import event_type as type_of_name
from home.explain.contracts import used_by


def event_name(event: Any) -> str:
    """
    An event's full name, as a configuration's tags and an appliance
    contract write it.

    >>> event_name(home.event.presence.Event.On)
    'home.event.presence.Event.On'
    >>> event_name(home.appliance.sound.player.event.volume.Event(15))
    'sound.player.event.volume.Event'
    """
    if isinstance(event, enum.Enum):
        return "{}.{}".format(contract.name_of(type(event)), event.name)
    return contract.name_of(type(event))


def event_type(event: Any) -> str:
    """
    The name of an event's type: an enum event without its member.

    >>> event_type(home.event.presence.Event.On)
    'home.event.presence.Event'
    """
    return contract.name_of(type(event))


def short(name: str, appliance_type: Optional[str]) -> str:
    """
    An event's name, without what the appliance type receiving it makes
    obvious: ``home.event.``, ``Event``, and the ``event`` package of an
    appliance type when the receiving type uses that event type. An event
    the type doesn't use keeps its package, so it stands out (a plain
    light's ``forced`` sent to a dimmerable light). For a type
    automate-home doesn't have, the package of the type or of a parent
    type is dropped.

    >>> short("home.appliance.light.event.forced.Event.On", "light.zone")
    'forced.On'
    >>> short("home.appliance.light.indoor.dimmerable.event.forced.Event.On",
    ...     "light.zone.hue")
    'forced.On'
    >>> short("home.appliance.light.event.forced.Event.Off",
    ...     "light.indoor.dimmerable")
    'light.forced.Off'
    >>> short("home.event.presence.Event.On", "light.zone.hue")
    'presence.On'
    >>> short("sound.player.event.sleepy_volume.Event", "sound.player")
    'sleepy_volume'
    >>> short("home.appliance.light.event.forced.Event.On", "light.lamp")
    'forced.On'
    """
    parts = name.split(".")
    if parts[:2] == ["home", "event"]:
        parts = parts[2:]
    elif parts[:2] == ["home", "appliance"]:
        parts = parts[2:]
    if "event" in parts:
        at = parts.index("event")
        if _obvious(name, ".".join(parts[:at]), appliance_type):
            parts = parts[at + 1 :]
        else:
            parts = parts[:at] + parts[at + 1 :]
    return ".".join(part for part in parts if part != "Event")


def _obvious(name: str, owner: str, appliance_type: Optional[str]) -> bool:
    """Whether the appliance type receiving the event makes the event's
    package, owner, obvious."""
    if appliance_type is None:
        return False
    used = used_by(appliance_type)
    if used is None:
        return appliance_type == owner or appliance_type.startswith(
            owner + "."
        )
    return type_of_name(name) in used


def text(event: Any, appliance_type: Optional[str]) -> str:
    """
    An event to read, with its value when it carries one.

    >>> text(home.appliance.sound.player.event.volume.Event(15), "sound.player")
    'volume = 15'
    """
    name = short(event_name(event), appliance_type)
    if not isinstance(event, enum.Enum) and hasattr(event, "value"):
        return "{} = {}".format(name, event.value)
    return name


def matches(event: Any, query: str) -> bool:
    """
    Whether an event is the one a query names: by its full name, or by its
    last parts, with or without ``Event``.

    >>> on = home.appliance.sound.player.event.forced.Event.On
    >>> matches(on, "forced.On"), matches(on, "forced.Event.On")
    (True, True)
    >>> matches(on, "On"), matches(on, "presence.On")
    (True, False)
    >>> volume = home.appliance.sound.player.event.volume.Event(15)
    >>> matches(volume, "volume"), matches(volume, "sleepy_volume")
    (True, False)
    """
    name = event_name(event)
    for candidate in (
        name,
        ".".join(p for p in name.split(".") if p != "Event"),
    ):
        if candidate == query or candidate.endswith("." + query):
            return True
    return False
