# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl events``: who sends which event to whom, as the brain delivers
it.

- ``homectl events EVENT``: every sender and receiver of an event, e.g.
  ``forced.On``, ``presence.On``, ``volume`` or a full name;
- ``homectl events --appliance NAME``: the events an appliance receives,
  what each does, the deliveries its protocol triggers start and its
  commands.

The home is built as the brain builds it, without running it: a schedule
delivers what its scheduler trigger says, in order (a ``protocol.Trigger``
adds its protocol trigger's events). Events are named without what the
receiving appliance's type makes obvious. Two mistakes are shown with a
``!``: an event the appliance's type ignores, and a property event sent
while the appliance is in a state taking the property from another event.
"""

import argparse
import enum
from typing import Any, Dict, List, TextIO, Tuple

from home.cli import built, flow, output, target
from home.cli.describe.common import contract_of

FORMATS = ("text", "yaml", "json")


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "events",
        parents=[options],
        help="who sends which event to whom",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument("event", metavar="EVENT", nargs="?")
    parser.add_argument("--appliance", metavar="NAME")
    parser.add_argument("-o", "--output", choices=FORMATS, default="text")
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    if (arguments.event is None) == (arguments.appliance is None):
        stderr.write("error: give either an EVENT or --appliance NAME\n")
        return 1
    found = target.read_root(arguments, stderr)
    if found is None:
        return 1
    header, configuration, root = found
    graph = flow.Graph(built.build(configuration, root, stderr))
    if arguments.appliance is not None:
        appliance = configuration.appliance(arguments.appliance)
        if appliance is None:
            stderr.write(
                "error: appliance {!r} not found\n".format(arguments.appliance)
            )
            return 1
        description = of_appliance(graph, appliance)
        words = appliance_text
    else:
        description = of_event(graph, arguments.event)
        if not description["deliveries"]:
            stderr.write(
                "nothing sends an event named {!r}\n".format(arguments.event)
            )
            return 0
        words = event_text
    stdout.write(_render(arguments.output, header, description, words, stderr))
    return 0


def _render(
    form: str,
    header: str,
    description: Dict[str, Any],
    words: Any,
    stderr: TextIO,
) -> str:
    if form == "yaml":
        return "# {}\n{}".format(
            header, output.yaml_documents([(None, description)])
        )
    if form == "json":
        stderr.write(header + "\n")
        return output.json_documents([description]) + "\n"
    return "{}\n{}".format(header, words(description))


def delivery(graph: flow.Graph, sent: flow.Flow, event: Any) -> Dict[str, Any]:
    """One event of one delivery, as data."""
    kind = sent.appliance.type
    found: Dict[str, Any] = {
        "event": flow.event_name(event),
        "short": flow.short(flow.event_name(event), kind),
    }
    if not isinstance(event, enum.Enum) and hasattr(event, "value"):
        found["value"] = event.value
    found.update(
        {
            "appliance": sent.appliance.name,
            "type": kind,
            "performer": sent.performer.name,
            "action": sent.action.name.lower(),
            "sender": sent.sender.data(),
            "text": sent.sender.text(),
            "delivered with": sent.names(kind),
            "changes": [
                [t.source, t.target]
                for t in graph.reaction(sent.appliance, event)
            ],
            "findings": [
                {"kind": finding.KIND, "text": finding.text()}
                for finding in graph.findings(sent, event)
            ],
        }
    )
    return found


def of_event(graph: flow.Graph, query: str) -> Dict[str, Any]:
    """Every delivery of the events a query names, as data."""
    return {
        "event": query,
        "deliveries": [
            delivery(graph, sent, event) for sent, event in graph.of(query)
        ],
    }


def of_appliance(graph: flow.Graph, appliance: Any) -> Dict[str, Any]:
    """What an appliance receives, starts and commands, as data."""
    return {
        "appliance": appliance.name,
        "type": appliance.type,
        "receives": [
            delivery(graph, sent, event)
            for sent in graph.to(appliance.name)
            for event in sent.events
        ],
        "properties": _properties(appliance.type),
        "kept": _kept(appliance.type),
        "starts": [
            {
                "appliance": sent.appliance.name,
                "text": sent.sender.text(),
                "events": sent.names(sent.appliance.type),
                "source": sent.sender.source,
            }
            for sent in graph.started_by(appliance.name)
        ],
        "commands": [
            {"performer": performer.name, "commands": commands}
            for performer, commands in graph.commands(appliance.name)
        ],
    }


def _properties(type_name: str) -> Dict[str, Dict[str, List[str]]]:
    """Each property event of the type, with the properties it backs and,
    for each, the states taking it from that event."""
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


def _kept(type_name: str) -> Dict[str, List[str]]:
    """Each event type the type's states keep, with those states."""
    found_contract = contract_of(type_name)
    found: Dict[str, List[str]] = {}
    if found_contract is not None:
        for state in found_contract.states.values():
            for event_type in state.stores:
                found.setdefault(event_type, []).append(state.name)
    return found


def _grouped(
    deliveries: List[Dict[str, Any]], key: str
) -> List[Tuple[str, List[Dict[str, Any]]]]:
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for found in deliveries:
        groups.setdefault(found[key], []).append(found)
    return list(groups.items())


def _sender_lines(found: Dict[str, Any], indent: str) -> List[str]:
    lines = [
        "{}{}  {}: {}".format(
            indent,
            found["sender"]["source"],
            found["text"],
            ", ".join(found["delivered with"]) or "-",
        )
    ]
    if found["action"] != "notify":
        lines[0] += " ({})".format(
            {"disable": "disabled", "enable": "enabled"}[found["action"]]
        )
    for finding in found["findings"]:
        lines.append("{}  ! {}".format(indent, finding["text"]))
    return lines


def _changes(changes: List[List[str]]) -> str:
    return ", ".join("{} -> {}".format(*change) for change in changes) or "-"


def event_text(description: Dict[str, Any]) -> str:
    """
    Every delivery of an event, to read: by event, then by appliance.

    >>> from home.tests.cli.test_flow import built_example
    >>> graph = flow.Graph(built_example())
    >>> print(event_text(of_event(graph, "forced.Off")), end="")
    home.appliance.light.event.forced.Event.Off
      luce bagno (light)
        bagno.yaml:24  schedule 'sera' (cron, through 'luci'): forced.Off
        bagno.yaml:30  schedule 'spegni dopo' (protocol.delay.own_events, through 'comando luce bagno', 60 s after 'pulsante bagno' fires): forced.Off
        changes: Forced On -> Off, Forced On -> On, On -> Forced Off
    """
    lines: List[str] = []
    for name, deliveries in _grouped(description["deliveries"], "event"):
        lines.append(name)
        for appliance, received in _grouped(deliveries, "appliance"):
            lines.append("  {} ({})".format(appliance, received[0]["type"]))
            for found in received:
                lines.extend(_sender_lines(found, "    "))
            if received[0]["changes"] or "value" not in received[0]:
                lines.append(
                    "    changes: " + _changes(received[0]["changes"])
                )
    return "\n".join(lines) + "\n"


def appliance_text(description: Dict[str, Any]) -> str:
    """
    What an appliance receives, starts and commands, to read.

    >>> from home.tests.cli.test_flow import built_example
    >>> graph = flow.Graph(built_example())
    >>> appliance = graph.to("Sonos Bagno")[0].appliance
    >>> print(appliance_text(of_appliance(graph, appliance)), end="")
    Sonos Bagno (sound.player)
    <BLANKLINE>
    Receives:
      volume
        sonos.yaml:13  schedule 'volume assonnato' (state.entering, through 'comando sonos', on entering 'Sleepy Forced On'): volume = 8
          ! in 'Sleepy Forced On' the volume comes from sleepy_volume, not volume
        the volume of: Off, Forced Circadian Rhythm, Forced On, Forced Off, Greeting
    <BLANKLINE>
    Starts: -
    <BLANKLINE>
    Commands:
      comando sonos: home.tests.configuration.test_build.Command
    """
    lines = [
        "{} ({})".format(description["appliance"], description["type"]),
        "",
    ]
    if description["receives"]:
        lines.append("Receives:")
        for name, deliveries in _grouped(description["receives"], "short"):
            lines.append("  " + name)
            for found in deliveries:
                lines.extend(_sender_lines(found, "    "))
            first = deliveries[0]
            if "value" in first:
                backs = description["properties"].get(first["event"], {})
                for attribute, states in backs.items():
                    lines.append(
                        "    the {} of: {}".format(
                            attribute, ", ".join(states)
                        )
                    )
                if not backs:
                    kept = description["kept"].get(first["event"], [])
                    lines.append(
                        "    kept in: {}".format(", ".join(kept) or "no state")
                    )
            else:
                lines.append("    changes: " + _changes(first["changes"]))
    else:
        lines.append("Receives: -")
    lines.append("")
    if description["starts"]:
        lines.append("Starts:")
        for found in description["starts"]:
            lines.append(
                "  {}  {} -> {}: {}".format(
                    found["source"],
                    found["text"],
                    found["appliance"],
                    ", ".join(found["events"]) or "-",
                )
            )
    else:
        lines.append("Starts: -")
    lines.append("")
    if description["commands"]:
        lines.append("Commands:")
        for found in description["commands"]:
            lines.append(
                "  {}: {}".format(
                    found["performer"], ", ".join(found["commands"])
                )
            )
    else:
        lines.append("Commands: -")
    return "\n".join(lines) + "\n"
