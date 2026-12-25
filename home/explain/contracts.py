# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What an appliance type does with events, by name, from its contract
(:mod:`home.appliance.contract`): the event types it uses or ignores,
and which events back its properties and which it keeps, state by state.
"""

import enum
import functools
from typing import Dict, FrozenSet, List, Optional

import home
from home.appliance import contract
from home.configuration.build import _attribute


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


def properties(type_name: str) -> Dict[str, Dict[str, List[str]]]:
    """
    Each property event of the type, with the properties it backs and,
    for each, the states taking it from that event.

    >>> properties("sound.player")["sound.player.event.sleepy_volume.Event"]
    {'volume': ['Sleepy Forced On']}
    >>> properties("lamp")
    {}
    """
    found_contract = contract_of(type_name)
    found: Dict[str, Dict[str, List[str]]] = {}
    if found_contract is None:
        return found
    for state in found_contract.states.values():
        for attribute, backing in state.attributes.items():
            if isinstance(backing, str):
                found.setdefault(backing, {}).setdefault(attribute, []).append(
                    state.name
                )
    return found


def kept(type_name: str) -> Dict[str, List[str]]:
    """
    Each event type the type's states keep, with those states.

    >>> "Off" in kept("light")["home.event.sun.brightness.Event"]
    True
    """
    found_contract = contract_of(type_name)
    found: Dict[str, List[str]] = {}
    if found_contract is not None:
        for state in found_contract.states.values():
            for event_type in state.stores:
                found.setdefault(event_type, []).append(state.name)
    return found
