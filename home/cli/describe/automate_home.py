# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl describe type|event NAME``: an appliance type's contract, and
what every appliance type does with an event. Both come from
automate-home, without a configuration.

An event can only matter to a type whose initial state keeps it among
its ``DEFAULTS``: ``describe event`` explores those types only.
"""

from typing import Any, Dict, List, Optional

from home.cli import kinds
from home.cli.describe.common import AutomateHomeDescriber, flags
from home.explain.contracts import appliance_type, contract_of, event_type
from home.appliance import contract


class Types(AutomateHomeDescriber):
    """
    >>> describer = Types()
    >>> description = describer.describe("light.presence")
    >>> print(describer.text(description), end="")  # doctest: +ELLIPSIS
    Name:         light.presence
    Description:  A light that only the user turns on, and that turns itself off when everybody leaves.
    Initial:      Off
    Fingerprint:  ...
    <BLANKLINE>
    States:
      Off  is_on: false
        reacts to: home.event.presence.Event, home.appliance.light.event.forced.Event
        home.appliance.light.event.forced.Event.On -> Forced On
      Forced On  is_on: true
        reacts to: home.event.presence.Event, home.appliance.light.event.forced.Event
        home.appliance.light.event.forced.Event.Not -> Off
        home.appliance.light.event.forced.Event.Off -> Off
        home.event.presence.Event.Off -> Off
    """

    KIND = "type"

    def describe(self, name: str) -> Optional[Dict[str, Any]]:
        found = contract_of(name)
        if found is None:
            return None
        states = {}
        for state in found.states.values():
            changes: Dict[str, List[str]] = {}
            for transition in found.transitions_from(state.name):
                changes.setdefault(transition.event, []).append(
                    transition.target
                )
            states[state.name] = {
                "reacts to": state.reacts_to,
                "keeps": state.stores,
                "changes": [
                    {"event": e, "to": to} for e, to in changes.items()
                ],
                "properties": {
                    attribute: event
                    for attribute, event in state.attributes.items()
                    if isinstance(event, str)
                },
                "flags": {
                    attribute: value
                    for attribute, value in state.attributes.items()
                    if isinstance(value, bool)
                },
                "forced by": state.forced,
            }
        klass = appliance_type(name)
        return {
            "kind": self.KIND,
            "name": name,
            "description": kinds._summary(klass) if klass else "",
            "initial": found.initial,
            "complete": found.complete,
            "fingerprint": found.fingerprint,
            "states": states,
        }

    def text(self, description: Dict[str, Any]) -> str:
        fingerprint = description["fingerprint"][:12]
        if not description["complete"]:
            fingerprint += " (incomplete: too many states to explore)"
        lines = [
            "Name:         " + description["name"],
            "Description:  " + (description["description"] or "-"),
            "Initial:      " + description["initial"],
            "Fingerprint:  " + fingerprint,
            "",
            "States:",
        ]
        for name, state in description["states"].items():
            lines.append(
                "  {}  {}".format(name, flags(state["flags"])).rstrip()
            )
            lines.append(
                "    reacts to: " + (", ".join(state["reacts to"]) or "-")
            )
            for change in state["changes"]:
                lines.append(
                    "    {} -> {}".format(
                        change["event"], ", ".join(change["to"])
                    )
                )
            for attribute, event in state["properties"].items():
                lines.append("    {}: {}".format(attribute, event))
        return "\n".join(lines) + "\n"


class Events(AutomateHomeDescriber):
    """
    >>> describer = Events()
    >>> print(describer.text(describer.describe(
    ...     "sound.player.event.sleepy_volume.Event")), end="")
    Name:   sound.player.event.sleepy_volume.Event
    Value:  int
    <BLANKLINE>
    Used by:
      sound.player
        sets volume in: Sleepy Forced On
        kept by every state
    """

    KIND = "event"

    def describe(self, name: str) -> Optional[Dict[str, Any]]:
        events = kinds.Events()
        found = [
            e for e in events.items(kinds.Filters()) if events.name(e) == name
        ]
        if not found:
            return None
        description = events.document(found[0])
        description["used by"] = [
            use
            for type_name, klass in kinds.Types().items(kinds.Filters())
            if name in _defaults(klass)
            for use in [_use(type_name, name)]
            if use is not None
        ]
        return description

    def text(self, description: Dict[str, Any]) -> str:
        if "values" in description:
            values = "Values: " + ", ".join(description["values"])
        else:
            values = "Value:  " + description["value"]
        lines = ["Name:   " + description["name"], values, ""]
        if not description["used by"]:
            lines.append("Used by: -")
            return "\n".join(lines) + "\n"
        lines.append("Used by:")
        for use in description["used by"]:
            lines.append("  " + use["type"])
            for change in use["changes"]:
                lines.append(
                    "    {}: {} -> {}".format(
                        change["from"],
                        change["event"],
                        ", ".join(change["to"]),
                    )
                )
            for attribute, states in use["sets"].items():
                lines.append(
                    "    sets {} in: {}".format(attribute, ", ".join(states))
                )
            if use["kept by every state"]:
                lines.append("    kept by every state")
            else:
                lines.append(
                    "    kept by: " + (", ".join(use["kept by"]) or "-")
                )
        return "\n".join(lines) + "\n"


def _defaults(klass: type) -> List[str]:
    """The event types an appliance type's initial state keeps by default:
    the only ones its states can react to or keep."""
    state = klass("defaults", []).state
    return [contract.name_of(type(event)) for event in type(state).DEFAULTS]


def _use(type_name: str, event: str) -> Optional[Dict[str, Any]]:
    """What an appliance type does with an event type, or None when no
    state reacts to it or keeps it."""
    found = contract_of(type_name)
    assert found is not None
    kept = [s.name for s in found.states.values() if event in s.stores]
    reacting = [s.name for s in found.states.values() if event in s.reacts_to]
    if not kept and not reacting:
        return None
    changes: Dict[tuple, List[str]] = {}
    for transition in found.transitions:
        if event_type(transition.event) == event:
            changes.setdefault(
                (transition.source, transition.event), []
            ).append(transition.target)
    sets: Dict[str, List[str]] = {}
    for state in found.states.values():
        for attribute, value in state.attributes.items():
            if value == event:
                sets.setdefault(attribute, []).append(state.name)
    return {
        "type": type_name,
        "changes": [
            {"from": source, "event": member, "to": to}
            for (source, member), to in changes.items()
        ],
        "sets": sets,
        "reacted to by": reacting,
        "kept by": kept,
        "kept by every state": len(kept) == len(found.states),
    }
