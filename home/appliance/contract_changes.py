# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What changed between two contracts of an appliance type, both as plain
data (:meth:`home.appliance.contract.Contract.to_dict`): the one the wiring
was accepted with, kept in the lock file, and today's.

A light whose old contract had a Dimmed state, and reacted to sleepiness
in On, and whose new one has a Forced Off state instead:

>>> import home
>>> from home.appliance import contract
>>> new = contract.of(home.appliance.light.Appliance).to_dict()
>>> old = contract.of(home.appliance.light.Appliance).to_dict()
>>> old["states"]["Dimmed"] = old["states"]["On"]
>>> old["states"]["On"] = dict(old["states"]["On"], **{
...     "reacts to": old["states"]["On"]["reacts to"]
...     + ["home.event.sleepiness.Event"]})
>>> del old["states"]["Forced Off"]
>>> old["transitions"] = [
...     t for t in old["transitions"] if "Forced Off" not in (t[0], t[2])
... ] + [["On", "home.event.sleepiness.Event.Asleep", "Dimmed"]]
>>> changes = compare(old, new)
>>> changes.states_added, changes.states_removed
(['Forced Off'], ['Dimmed'])
>>> changes.events_removed
['home.event.sleepiness.Event']
>>> changes.reacts_removed
{'On': ['home.event.sleepiness.Event']}
>>> print(changes.transitions_removed[0])
On --home.event.sleepiness.Event.Asleep--> Dimmed
>>> len(changes.transitions_added) > 0, changes.empty
(True, False)
>>> compare(new, new).empty
True
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from home.appliance.contract import Transition


@dataclass(frozen=True)
class Property:
    """
    A state-specific property of a new state, or a property that changed
    in an existing one: where its value comes from in that state, and the
    other states taking it from the same event (none: it has its own).

    >>> print(Property("Greeting", "volume", "sound.player.event.volume.Event",
    ...     ("Forced On", "Off")))
    Greeting: volume from sound.player.event.volume.Event, shared with Forced On, Off
    >>> print(Property("Greeting", "volume",
    ...     "sound.player.event.greeting.volume.Event", ()))
    Greeting: volume from sound.player.event.greeting.volume.Event, its own
    """

    state: str
    name: str
    event: Optional[str]
    shared_with: tuple

    def __str__(self) -> str:
        return "{}: {} from {}, {}".format(
            self.state,
            self.name,
            self.event,
            (
                "shared with " + ", ".join(self.shared_with)
                if self.shared_with
                else "its own"
            ),
        )


@dataclass
class Changes:
    """The differences, each list sorted."""

    states_added: List[str] = field(default_factory=list)
    states_removed: List[str] = field(default_factory=list)
    #: event types no state reacts to or stores any more
    events_removed: List[str] = field(default_factory=list)
    #: by state still there: event types it reacts to now, or no more
    reacts_added: Dict[str, List[str]] = field(default_factory=dict)
    reacts_removed: Dict[str, List[str]] = field(default_factory=dict)
    transitions_added: List[Transition] = field(default_factory=list)
    transitions_removed: List[Transition] = field(default_factory=list)
    #: the value properties of the new states, and those that changed
    properties: List[Property] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not any(
            (
                self.states_added,
                self.states_removed,
                self.events_removed,
                self.reacts_added,
                self.reacts_removed,
                self.transitions_added,
                self.transitions_removed,
                self.properties,
            )
        )


def compare(old: Dict[str, Any], new: Dict[str, Any]) -> Changes:
    """The changes from the old contract to the new one."""
    old_states, new_states = old["states"], new["states"]
    changes = Changes(
        states_added=sorted(set(new_states) - set(old_states)),
        states_removed=sorted(set(old_states) - set(new_states)),
        events_removed=sorted(_events(old) - _events(new)),
    )
    for state in sorted(set(old_states) & set(new_states)):
        before = set(old_states[state]["reacts to"])
        after = set(new_states[state]["reacts to"])
        if after - before:
            changes.reacts_added[state] = sorted(after - before)
        if before - after:
            changes.reacts_removed[state] = sorted(before - after)
    old_moves = {tuple(t) for t in old["transitions"]}
    new_moves = {tuple(t) for t in new["transitions"]}
    changes.transitions_added = [
        Transition(*t) for t in sorted(new_moves - old_moves)
    ]
    changes.transitions_removed = [
        Transition(*t) for t in sorted(old_moves - new_moves)
    ]
    changes.properties = _properties(old_states, new_states)
    return changes


def _events(data: Dict[str, Any]) -> Set[str]:
    return {
        event
        for state in data["states"].values()
        for event in state["reacts to"] + state["stores"]
    }


def _properties(
    old_states: Dict[str, Any], new_states: Dict[str, Any]
) -> List[Property]:
    """The value properties (an attribute naming the event backing it) of
    the new states, and of the states where it is new or comes from
    another event."""
    found = []
    for state in sorted(new_states):
        before = old_states.get(state, {}).get("attributes", {})
        for name, event in sorted(new_states[state]["attributes"].items()):
            if isinstance(event, bool):
                continue
            if state in old_states and before.get(name) == event:
                continue
            shared = tuple(
                sorted(
                    other
                    for other, data in new_states.items()
                    if other != state
                    and event is not None
                    and data["attributes"].get(name) == event
                )
            )
            found.append(Property(state, name, event, shared))
    return found
