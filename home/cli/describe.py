# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
``homectl describe appliance NAME``: what an appliance does with the
events the configuration sends it, state by state.

For each state of the appliance's type, it shows the changes of state the
configuration can cause (an event, the states it leads to, and who sends
it) and, for each property (a volume, a brightness…), the event that sets
it in that state and who sends it. Then the events sent to the appliance
that its type doesn't use, and its performers, groups and schedules.

It reads the events as the configuration writes them: which events a
scheduler trigger really delivers, and in which order, comes with
homino#154.

>>> from home.tests.configuration.test_wiring import EXAMPLE
>>> description = appliance(EXAMPLE, "Sonos Bagno")
>>> off = description["states"]["Off"]
>>> [(c["event"], c["to"]) for c in off["changes"] if c["sent by"]]
[('home.event.sleepiness.Event.Awake', ['Fade In']), ('home.appliance.sound.player.event.forced.Event.On', ['Sleepy Forced On', 'Forced On'])]
>>> off["properties"]["volume"]["event"]
'sound.player.event.volume.Event'
>>> [s["source"] for s in off["properties"]["volume"]["sent by"]]
['sonos/wakeup.yaml:16']
>>> description["states"]["Sleepy Forced On"]["properties"]["volume"]
{'event': 'sound.player.event.sleepy_volume.Event', 'sent by': []}
>>> [e["event"] for e in description["not used by its type"]]
['home.appliance.light.event.forced.Event.On']
"""

import argparse
import enum
from typing import Any, Dict, List, Optional, Set, TextIO

import home
from home.appliance import contract
from home.cli import output, target
from home.configuration import Configuration
from home.configuration.build import _attribute
from home.configuration.resource import Performer
from home.configuration.wiring import Around, Sending, event_name

FORMATS = ("text", "yaml", "json")
KINDS = ("appliance",)


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "describe",
        parents=[options],
        help="what an appliance does with the events it is sent",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument("kind", metavar="KIND", help=", ".join(KINDS))
    parser.add_argument("name", metavar="NAME")
    parser.add_argument("-o", "--output", choices=FORMATS, default="text")
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    if arguments.kind not in KINDS:
        stderr.write(
            "error: can't describe {!r}, choose one of: {}\n".format(
                arguments.kind, ", ".join(KINDS)
            )
        )
        return 1
    read = target.read(arguments, stderr)
    if read is None:
        return 1
    header, configuration = read
    if configuration.appliance(arguments.name) is None:
        stderr.write(
            "error: appliance {!r} not found\n".format(arguments.name)
        )
        return 1
    description = appliance(configuration, arguments.name)
    if arguments.output == "yaml":
        stdout.write(
            "# {}\n{}".format(
                header,
                output.yaml_documents([(description["source"], description)]),
            )
        )
    elif arguments.output == "json":
        stderr.write(header + "\n")
        stdout.write(output.json_documents([description]) + "\n")
    else:
        stdout.write("{}\n{}".format(header, text(description)))
    return 0


def appliance(configuration: Configuration, name: str) -> Dict[str, Any]:
    """
    The description of an appliance, as data.

    :raises KeyError: when the configuration has no such appliance
    """
    around = Around.of(configuration, name)
    sendings = around.sendings()
    found = around.appliance
    description: Dict[str, Any] = {
        "kind": found.KIND,
        "name": found.name,
        "type": found.type,
        "collection": found.collection,
        "source": str(found.source),
        "events": found.events,
        "events disabled": found.events_disabled,
    }
    klass = appliance_type(found.type)
    if klass is None:
        description["states"] = None
        description["not used by its type"] = []
    else:
        found_contract = contract.of(klass)
        description["initial"] = found_contract.initial
        description["states"] = {
            state.name: _state(found_contract, state, sendings)
            for state in found_contract.states.values()
        }
        description["not used by its type"] = _not_used(
            found_contract, around, sendings
        )
    description["performers"] = [
        {
            "name": performer.name,
            "groups": sorted(performer.in_groups),
            "triggers": [_tag(trigger) for trigger in performer.triggers],
            "commands": [_tag(command) for command in performer.commands],
            "source": str(performer.source),
        }
        for performer in around.performers
    ]
    description["groups"] = [
        {"name": group.name, "source": str(group.source)}
        for group in around.groups
    ]
    description["schedules"] = [
        {
            "name": schedule.name,
            "type": schedule.type,
            "source": str(schedule.source),
        }
        for schedule in around.resources()
        if schedule.KIND == "schedule"
    ]
    return description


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


def _state(
    found_contract: contract.Contract,
    state: contract.StateContract,
    sendings: List[Sending],
) -> Dict[str, Any]:
    changes: Dict[str, List[str]] = {}
    for transition in found_contract.transitions_from(state.name):
        changes.setdefault(transition.event, []).append(transition.target)
    return {
        "changes": [
            {"event": event, "to": to, "sent by": _senders(event, sendings)}
            for event, to in changes.items()
        ],
        "properties": {
            attribute: {"event": event, "sent by": _senders(event, sendings)}
            for attribute, event in state.attributes.items()
            if isinstance(event, str)
        },
        "flags": {
            attribute: value
            for attribute, value in state.attributes.items()
            if isinstance(value, bool)
        },
    }


def _not_used(
    found_contract: contract.Contract, around: Around, sendings: List[Sending]
) -> List[Dict[str, Any]]:
    """The events sent that no state of the type reacts to or keeps,
    except a performer's events that its schedules pass on (a sensor's
    events, sent to the appliances they are for)."""
    used: Set[str] = set()
    for state in found_contract.states.values():
        used.update(state.reacts_to)
        used.update(state.stores)
    found: List[str] = []
    for sending in sendings:
        if isinstance(sending.by, Performer) and around.passed_on(sending.by):
            continue
        for name in sending.names():
            if event_type(name) not in used and name not in found:
                found.append(name)
    return [
        {"event": name, "sent by": _senders(name, sendings)} for name in found
    ]


def _senders(event: str, sendings: List[Sending]) -> List[Dict[str, str]]:
    return [
        {"sender": sending.sender(), "source": str(sending.by.source)}
        for sending in sendings
        if event in sending.names()
    ]


def _tag(value: Any) -> str:
    name = event_name(value)
    return name if name is not None else str(value)


def text(description: Dict[str, Any]) -> str:
    """
    The description, to read.

    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> print(text(appliance(EXAMPLE, "luce bagno")), end="")
    Name:        luce bagno
    Type:        light.presence
    Collection:  Lights
    Source:      appliances.yaml:5
    Events:      -
    Disabled:    -
    <BLANKLINE>
    States (initial Off):
      Off  is_on: false
        home.appliance.light.event.forced.Event.On -> Forced On
          scenes.yaml:1  schedule 'scene' (protocol.timer, through 'luce bagno commands')
      Forced On  is_on: true
        home.appliance.light.event.forced.Event.Off -> Off
          luci/bagno.yaml:8  schedule 'light off' (cron, through 'luce bagno commands')
        and 2 changes nothing here sends
    <BLANKLINE>
    Performers:
      NAME                 GROUPS  TRIGGERS  COMMANDS                              SOURCE
      luce bagno commands                    knx_plugin.command.dpt_switch.Switch  luci/bagno.yaml:1
    <BLANKLINE>
    Groups: -
    <BLANKLINE>
    Schedules:
      NAME       TYPE            SOURCE
      light off  cron            luci/bagno.yaml:8
      scene      protocol.timer  scenes.yaml:1
    """
    lines = [
        "Name:        " + description["name"],
        "Type:        " + description["type"],
        "Collection:  " + description["collection"],
        "Source:      " + description["source"],
        "Events:      " + _names(description["events"]),
        "Disabled:    " + _names(description["events disabled"]),
        "",
    ]
    if description["states"] is None:
        lines.append(
            "States: unknown, automate-home has no type {!r}".format(
                description["type"]
            )
        )
    else:
        lines.append("States (initial {}):".format(description["initial"]))
        for name, state in description["states"].items():
            lines.extend(_state_text(name, state))
    if description["not used by its type"]:
        lines.extend(["", "Sent, but its type uses none of them:"])
        for event in description["not used by its type"]:
            lines.append("  " + event["event"])
            lines.extend(_senders_text(event["sent by"], "    "))
    lines.append("")
    lines.extend(
        _table(
            "Performers",
            ["NAME", "GROUPS", "TRIGGERS", "COMMANDS", "SOURCE"],
            [
                [
                    p["name"],
                    ", ".join(p["groups"]),
                    ", ".join(p["triggers"]),
                    ", ".join(p["commands"]),
                    p["source"],
                ]
                for p in description["performers"]
            ],
        )
    )
    lines.append("")
    lines.extend(
        _table(
            "Groups",
            ["NAME", "SOURCE"],
            [[g["name"], g["source"]] for g in description["groups"]],
        )
    )
    lines.append("")
    lines.extend(
        _table(
            "Schedules",
            ["NAME", "TYPE", "SOURCE"],
            [
                [s["name"], s["type"], s["source"]]
                for s in description["schedules"]
            ],
        )
    )
    return "\n".join(lines) + "\n"


def _state_text(name: str, state: Dict[str, Any]) -> List[str]:
    flags = "  ".join(
        "{}: {}".format(flag, "true" if value else "false")
        for flag, value in state["flags"].items()
    )
    lines = ["  {}  {}".format(name, flags).rstrip()]
    sent = [change for change in state["changes"] if change["sent by"]]
    for change in sent:
        lines.append(
            "    {} -> {}".format(change["event"], ", ".join(change["to"]))
        )
        lines.extend(_senders_text(change["sent by"], "      "))
    for attribute, value in state["properties"].items():
        lines.append("    {}: {}".format(attribute, value["event"]))
        if value["sent by"]:
            lines.extend(_senders_text(value["sent by"], "      "))
        else:
            lines.append("      nothing here sets it: its default")
    others = len(state["changes"]) - len(sent)
    if not sent and not state["properties"]:
        lines.append(
            "    nothing here changes its state ({} possible)".format(
                target.count(others, "change")
                + (" is" if others == 1 else " are")
            )
            if others
            else "    no change of state is possible"
        )
    elif others:
        lines.append(
            "    and {} nothing here sends".format(
                target.count(others, "change")
            )
        )
    return lines


def _senders_text(senders: List[Dict[str, str]], indent: str) -> List[str]:
    return [
        "{}{}  {}".format(indent, sender["source"], sender["sender"])
        for sender in senders
    ]


def _table(title: str, columns: List[str], rows: List[List[str]]) -> List[str]:
    if not rows:
        return [title + ": -"]
    return [title + ":"] + [
        "  " + line for line in output.table(columns, rows).splitlines()
    ]


def _names(events: List[Any]) -> str:
    return ", ".join(_tag(event) for event in events) or "-"
