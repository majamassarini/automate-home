# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl describe appliance NAME``: what an appliance does with the
events the configuration sends it, state by state.

For each state of the appliance's type, it shows the event types the
state reacts to, and those of them nothing in the configuration sends; the
changes of state the configuration can cause (an event, the states it
leads to, and who sends it); and, for each property (a volume, a
brightness…), the event that sets it in that state and who sends it. The
data (``-o yaml|json``) also has the event types each state keeps. Then the events sent to the appliance
that its type doesn't use, and its performers, groups and schedules.

It reads the events as the configuration writes them: which events a
scheduler trigger really delivers, and in which order, is ``homectl
events``.

>>> from home.tests.configuration.test_wiring import EXAMPLE
>>> description = appliance(EXAMPLE, "Sonos Bagno")
>>> off = description["states"]["Off"]
>>> [(c["event"], c["to"]) for c in off["changes"] if c["sent by"]]
[('home.event.sleepiness.Event.Awake', ['Fade In']), ('home.appliance.sound.player.event.forced.Event.On', ['Sleepy Forced On', 'Forced On'])]
>>> off["properties"]["volume"]["event"]
'sound.player.event.volume.Event'
>>> [s["source"] for s in off["properties"]["volume"]["sent by"]]
['sonos/wakeup.yaml:16']
>>> off["never sent"]
['home.event.presence.Event', 'home.appliance.sound.player.event.greeting.Event', 'home.event.elapsed.Event']
>>> description["states"]["Sleepy Forced On"]["properties"]["volume"]
{'event': 'sound.player.event.sleepy_volume.Event', 'sent by': []}
>>> [e["event"] for e in description["not used by its type"]]
['home.appliance.light.event.forced.Event.On']
"""

from typing import Any, Dict, List, Optional

from home.cli import target
from home.cli.describe.common import (
    ConfigurationDescriber,
    entry,
    flags,
    names,
    senders_text,
    table,
    tag,
)
from home.configuration import Configuration
from home.configuration.wiring import Sending, event_name
from home.explain.appliance import Description, State


class Appliances(ConfigurationDescriber):
    KIND = "appliance"

    def describe(self, name: str) -> Optional[Dict[str, Any]]:
        if self.configuration.appliance(name) is None:
            return None
        return appliance(self.configuration, name)

    def text(self, description: Dict[str, Any]) -> str:
        return text(description)


def appliance(configuration: Configuration, name: str) -> Dict[str, Any]:
    """
    The description of an appliance (:mod:`home.explain.appliance`), as
    data, with each sender in words.

    :raises KeyError: when the configuration has no such appliance
    """
    explained = Description.of(configuration, name)
    around = explained.around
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
    if not explained.known:
        description["states"] = None
        description["not used by its type"] = []
    else:
        description["initial"] = explained.initial
        description["states"] = {
            state.name: _state(state, found) for state in explained.states
        }
        description["not used by its type"] = [
            {"event": n.event, "sent by": _senders(n.sent_by)}
            for n in explained.not_used
        ]
    description["performers"] = [
        {
            "name": performer.name,
            "role": performer.role.value if performer.role else None,
            "groups": sorted(performer.in_groups),
            "triggers": [tag(trigger) for trigger in performer.triggers],
            "commands": [tag(command) for command in performer.commands],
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


def _state(state: State, found: Any) -> Dict[str, Any]:
    return {
        "reacts to": state.reacts_to,
        "never sent": state.never_sent,
        "keeps": state.keeps,
        "changes": [
            {
                "event": change.event,
                "to": change.to,
                "sent by": _senders(change.sent_by),
            }
            for change in state.changes
        ],
        "properties": {
            written.attribute: {
                "event": written.event,
                "sent by": _set_by_the_appliance(found, written.event)
                + _senders(written.sent_by),
            }
            for written in state.properties
        },
        "flags": state.flags,
    }


def _set_by_the_appliance(found: Any, event: str) -> List[Dict[str, str]]:
    """
    The appliance's own ``events`` writing an event, as senders, with the
    value they configure: a value event's value, or an enum's member.

    >>> from home.configuration.resource import Source, Tagged
    >>> class Appliance:
    ...     source = Source("appliances/Prese/presa.yaml", 1)
    ...     events = [Tagged("socket.effect.event.clear.Event",
    ...                      {"value": "3 Sereno entrata"}),
    ...               Tagged("sound.player.event.shuffle.Event.On", ""), 30]
    >>> _set_by_the_appliance(Appliance(), "socket.effect.event.clear.Event")
    [{'sender': "the appliance's events: '3 Sereno entrata'", 'source': 'appliances/Prese/presa.yaml:1'}]
    >>> _set_by_the_appliance(Appliance(), "sound.player.event.shuffle.Event")
    [{'sender': "the appliance's events: On", 'source': 'appliances/Prese/presa.yaml:1'}]
    >>> _set_by_the_appliance(Appliance(), "sound.player.event.volume.Event")
    []
    """
    found_events = []
    for written in found.events or []:
        name = event_name(written)
        if name is None:
            continue
        if name == event:
            found_events.append(repr(entry(written).get("value")))
        elif name.startswith(event + "."):
            found_events.append(name[len(event) + 1 :])
    return [
        {
            "sender": "the appliance's events: {}".format(value),
            "source": str(found.source),
        }
        for value in found_events
    ]


def _senders(sendings: List[Sending]) -> List[Dict[str, str]]:
    return [
        {"sender": sending.sender(), "source": str(sending.by.source)}
        for sending in sendings
    ]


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
        reacts to: home.event.presence.Event, home.appliance.light.event.forced.Event
        nothing here sends: home.event.presence.Event
        home.appliance.light.event.forced.Event.On -> Forced On
          scenes.yaml:1  schedule 'scene' (protocol.timer, through 'luce bagno commands')
      Forced On  is_on: true
        reacts to: home.event.presence.Event, home.appliance.light.event.forced.Event
        nothing here sends: home.event.presence.Event
        home.appliance.light.event.forced.Event.Off -> Off
          luci/bagno.yaml:8  schedule 'light off' (cron, through 'luce bagno commands')
        and 2 changes nothing here sends
    <BLANKLINE>
    Performers:
      NAME                 ROLE  GROUPS  TRIGGERS  COMMANDS                              SOURCE
      luce bagno commands  main                    knx_plugin.command.dpt_switch.Switch  luci/bagno.yaml:1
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
        "Events:      " + names(description["events"]),
        "Disabled:    " + names(description["events disabled"]),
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
            lines.extend(senders_text(event["sent by"], "    "))
    lines.append("")
    lines.extend(
        table(
            "Performers",
            ["NAME", "ROLE", "GROUPS", "TRIGGERS", "COMMANDS", "SOURCE"],
            [
                [
                    p["name"],
                    p["role"] or "",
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
        table(
            "Groups",
            ["NAME", "SOURCE"],
            [[g["name"], g["source"]] for g in description["groups"]],
        )
    )
    lines.append("")
    lines.extend(
        table(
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
    lines = ["  {}  {}".format(name, flags(state["flags"])).rstrip()]
    lines.append("    reacts to: " + (", ".join(state["reacts to"]) or "-"))
    if state["never sent"]:
        lines.append(
            "    nothing here sends: " + ", ".join(state["never sent"])
        )
    sent = [change for change in state["changes"] if change["sent by"]]
    for change in sent:
        lines.append(
            "    {} -> {}".format(change["event"], ", ".join(change["to"]))
        )
        lines.extend(senders_text(change["sent by"], "      "))
    for attribute, value in state["properties"].items():
        lines.append("    {}: {}".format(attribute, value["event"]))
        if value["sent by"]:
            lines.extend(senders_text(value["sent by"], "      "))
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
