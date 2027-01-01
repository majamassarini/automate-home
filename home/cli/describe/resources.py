# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl describe performer|group|schedule NAME``.

Every event a schedule sends is checked against the appliance types it
reaches: an event that a type ignores is marked, with the appliances of
that type.

>>> from home.tests.configuration.test_wiring import EXAMPLE
>>> performer = Performers(EXAMPLE).describe("sonos commands bath")
>>> [(r["sender"], r["events"]) for r in performer["receives"]][0]
("schedule 'wake up' (cron, through 'sound players commands for wakeup bath')", [{'event': 'home.event.sleepiness.Event.Awake'}])
>>> schedule = Schedules(EXAMPLE).describe("lights on by mistake")
>>> schedule["reaches"][0]["ignores"]
['home.appliance.light.event.forced.Event.On']
"""

from typing import Any, Dict, List, Optional

from home.cli.describe.common import (
    ConfigurationDescriber,
    entry,
    entry_text,
    names,
    senders_text,
    table,
    tag,
)
from home.explain.contracts import ignores
from home.configuration.resource import Performer, Schedule
from home.configuration.wiring import (
    Sending,
    event_name,
    Wired,
    passes_on,
    performers_named,
    reached_by,
    trigger_events,
)


class Performers(ConfigurationDescriber):
    """
    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> describer = Performers(EXAMPLE)
    >>> print(describer.text(describer.describe("sonos triggers bath")), end="")
    Name:       sonos triggers bath
    Role:       input
    Appliance:  Sonos Bagno (sound.player)
    Groups:     -
    Source:     sonos/bagno.yaml:11
    <BLANKLINE>
    Triggers:
      knx_plugin.trigger.dpt_switch.On
        home.appliance.sound.player.event.forced.Event.On
    Commands: -
    <BLANKLINE>
    Receives: -
    <BLANKLINE>
    Starts:
      NAME                          TYPE                       PASSES ON ITS EVENTS  SOURCE
      turn sonos off after 1 hours  protocol.delay.own_events  no                    sonos/wakeup.yaml:8
      scene                         protocol.timer             yes                   scenes.yaml:1
    """

    KIND = "performer"

    def describe(self, name: str) -> Optional[Dict[str, Any]]:
        found = self.configuration.performer(name)
        if found is None:
            return None
        wired = Wired.to(self.configuration, [found])
        appliance = self.configuration.appliance(found.for_appliance)
        type_name = appliance.type if appliance is not None else None
        return {
            "kind": found.KIND,
            "name": found.name,
            "role": found.role.value if found.role else None,
            "appliance": found.for_appliance,
            "appliance type": type_name,
            "groups": sorted(found.in_groups),
            "source": str(found.source),
            "triggers": [
                {
                    "trigger": (
                        trigger.tag
                        if hasattr(trigger, "tag")
                        else str(trigger)
                    ),
                    "events": [entry(e) for e in trigger_events(trigger)],
                }
                for trigger in found.triggers
            ],
            "commands": [tag(command) for command in found.commands],
            "receives": [
                _received_by(sending, [appliance] if appliance else [])
                for sending in wired.sendings()
                if isinstance(sending.by, Schedule)
            ],
            "starts": [
                {
                    "name": schedule.name,
                    "type": schedule.type,
                    "passes on its events": passes_on(schedule),
                    "source": str(schedule.source),
                }
                for schedule in wired.started
            ],
        }

    def text(self, description: Dict[str, Any]) -> str:
        appliance = description["appliance"]
        if description["appliance type"]:
            appliance += " ({})".format(description["appliance type"])
        lines = [
            "Name:       " + description["name"],
            "Role:       " + (description["role"] or "-"),
            "Appliance:  " + appliance,
            "Groups:     " + (", ".join(description["groups"]) or "-"),
            "Source:     " + description["source"],
            "",
        ]
        if description["triggers"]:
            lines.append("Triggers:")
            for trigger in description["triggers"]:
                lines.append("  " + trigger["trigger"])
                lines.extend(
                    "    " + entry_text(event) for event in trigger["events"]
                )
        else:
            lines.append("Triggers: -")
        if description["commands"]:
            lines.append("Commands:")
            lines.extend("  " + command for command in description["commands"])
        else:
            lines.append("Commands: -")
        lines.append("")
        lines.extend(_receives_text(description["receives"]))
        lines.append("")
        lines.extend(
            table(
                "Starts",
                ["NAME", "TYPE", "PASSES ON ITS EVENTS", "SOURCE"],
                [
                    [
                        s["name"],
                        s["type"],
                        "yes" if s["passes on its events"] else "no",
                        s["source"],
                    ]
                    for s in description["starts"]
                ],
            )
        )
        return "\n".join(lines) + "\n"


class Groups(ConfigurationDescriber):
    """
    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> describer = Groups(EXAMPLE)
    >>> print(describer.text(describer.describe(
    ...     "sound players commands for wakeup bath")), end="")
    Name:         sound players commands for wakeup bath
    Description:  -
    Source:       sonos/bagno.yaml:1
    <BLANKLINE>
    Performers:
      NAME                 APPLIANCE    TYPE          SOURCE
      sonos commands bath  Sonos Bagno  sound.player  sonos/bagno.yaml:4
    <BLANKLINE>
    Receives:
      sonos/wakeup.yaml:1  schedule 'wake up' (cron, through 'sound players commands for wakeup bath')
        home.event.sleepiness.Event.Awake
      sonos/wakeup.yaml:22  schedule 'lights on by mistake' (cron, through 'sound players commands for wakeup bath')
        home.appliance.light.event.forced.Event.On  ignored by sound.player: Sonos Bagno
    <BLANKLINE>
    Starts: -
    """

    KIND = "group"

    def describe(self, name: str) -> Optional[Dict[str, Any]]:
        found = self.configuration.group(name)
        if found is None:
            return None
        performers = self.configuration.performers_in(name)
        appliances = [
            self.configuration.appliance(p.for_appliance) for p in performers
        ]
        receives = []
        for schedule in self.configuration.schedules:
            if name not in schedule.for_groups:
                continue
            for field in Wired.SENT_AT_ONCE:
                if schedule.fields.get(field):
                    sending = Sending(
                        schedule, name, field, schedule.fields[field]
                    )
                    receives.append(
                        _received_by(sending, [a for a in appliances if a])
                    )
        return {
            "kind": found.KIND,
            "name": found.name,
            "description": found.description,
            "source": str(found.source),
            "performers": [
                {
                    "name": performer.name,
                    "appliance": performer.for_appliance,
                    "type": appliance.type if appliance is not None else None,
                    "source": str(performer.source),
                }
                for performer, appliance in zip(performers, appliances)
            ],
            "receives": receives,
            "starts": [
                {
                    "name": schedule.name,
                    "type": schedule.type,
                    "source": str(schedule.source),
                }
                for schedule in self.configuration.schedules
                if name in schedule.starter_references()
            ],
        }

    def text(self, description: Dict[str, Any]) -> str:
        lines = [
            "Name:         " + description["name"],
            "Description:  " + (description["description"] or "-"),
            "Source:       " + description["source"],
            "",
        ]
        lines.extend(
            table(
                "Performers",
                ["NAME", "APPLIANCE", "TYPE", "SOURCE"],
                [
                    [p["name"], p["appliance"], p["type"] or "?", p["source"]]
                    for p in description["performers"]
                ],
            )
        )
        lines.append("")
        lines.extend(_receives_text(description["receives"]))
        lines.append("")
        lines.extend(
            table(
                "Starts",
                ["NAME", "TYPE", "SOURCE"],
                [
                    [s["name"], s["type"], s["source"]]
                    for s in description["starts"]
                ],
            )
        )
        return "\n".join(lines) + "\n"


class Schedules(ConfigurationDescriber):
    """
    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> describer = Schedules(EXAMPLE)
    >>> print(describer.text(describer.describe("scene")), end="")
    Name:    scene
    Type:    protocol.timer
    Source:  scenes.yaml:1
    Fields:  when triggered performers: sonos triggers bath, wait for seconds: 3, to performers: sonos commands bath
    <BLANKLINE>
    Sends:
      notify more events: home.appliance.light.event.forced.Event.On
      and notify new events: home.appliance.sound.player.event.forced.Event.Not
    Passes on the events of: sonos triggers bath
      home.appliance.sound.player.event.forced.Event.On
    <BLANKLINE>
    Reaches:
      APPLIANCE    TYPE            PERFORMER            THROUGH              IGNORES
      luce bagno   light.presence  luce bagno commands  luce bagno commands  -
      Sonos Bagno  sound.player    sonos commands bath  sonos commands bath  -
    <BLANKLINE>
    Started by:
      PERFORMER            APPLIANCE    SOURCE
      sonos triggers bath  Sonos Bagno  sonos/bagno.yaml:11
    """

    KIND = "schedule"

    # The fields describe shows apart, not with the type's own fields.
    SHOWN_APART = Wired.SENT_AT_ONCE + tuple(
        name for name, _ in Wired.SENT_LATER
    )

    def describe(self, name: str) -> Optional[Dict[str, Any]]:
        found = self.configuration.schedule(name)
        if found is None:
            return None
        sends = [
            {"field": field, "events": [entry(e) for e in found.fields[field]]}
            for field in self.SHOWN_APART
            if found.fields.get(field)
        ]
        reaches = []
        # A state.entering.to only watches its groups and performers: its
        # events go to "to performers", below.
        if found.type not in Wired.WATCHING_ONLY:
            for through, performer in reached_by(self.configuration, found):
                reaches.append(
                    self._reach(found, performer, through, Wired.SENT_AT_ONCE)
                )
        for field, to in Wired.SENT_LATER:
            if found.fields.get(field) and found.fields.get(to):
                for performer in performers_named(
                    self.configuration, found.fields[to]
                ):
                    reaches.append(
                        self._reach(
                            found, performer, found.fields[to], (field,)
                        )
                    )
        started_by = [
            performer
            for reference in found.starter_references()
            for performer in performers_named(self.configuration, reference)
        ]
        passed = []
        if passes_on(found) and found.fields.get("when triggered performers"):
            for performer in performers_named(
                self.configuration, found.fields["when triggered performers"]
            ):
                passed.append(
                    {
                        "performer": performer.name,
                        "events": [
                            entry(e)
                            for trigger in performer.triggers
                            for e in trigger_events(trigger)
                        ],
                    }
                )
        return {
            "kind": found.KIND,
            "name": found.name,
            "type": found.type,
            "source": str(found.source),
            "fields": {
                key: value
                for key, value in found.fields.items()
                if key not in self.SHOWN_APART
            },
            "sends": sends,
            "passes on": passed,
            "reaches": reaches,
            "started by": [
                {
                    "performer": performer.name,
                    "appliance": performer.for_appliance,
                    "source": str(performer.source),
                }
                for performer in started_by
            ],
        }

    def _reach(
        self,
        schedule: Schedule,
        performer: Performer,
        through: str,
        fields: tuple,
    ) -> Dict[str, Any]:
        appliance = self.configuration.appliance(performer.for_appliance)
        type_name = appliance.type if appliance is not None else None
        events = [
            name
            for field in fields
            for name in map(event_name, schedule.fields.get(field) or [])
            if name is not None
        ]
        return {
            "appliance": performer.for_appliance,
            "type": type_name,
            "performer": performer.name,
            "through": through,
            "ignores": [
                e for e in events if type_name and ignores(type_name, e)
            ],
        }

    def text(self, description: Dict[str, Any]) -> str:
        fields = ", ".join(
            "{}: {}".format(
                key, names(value) if isinstance(value, list) else value
            )
            for key, value in description["fields"].items()
        )
        lines = [
            "Name:    " + description["name"],
            "Type:    " + description["type"],
            "Source:  " + description["source"],
            "Fields:  " + (fields or "-"),
            "",
        ]
        if description["sends"]:
            lines.append("Sends:")
            lines.extend(
                "  {}: {}".format(
                    s["field"], ", ".join(map(entry_text, s["events"])) or "-"
                )
                for s in description["sends"]
            )
        else:
            lines.append("Sends: -")
        for passed in description["passes on"]:
            lines.append("Passes on the events of: " + passed["performer"])
            lines.extend(
                "  " + entry_text(event) for event in passed["events"]
            )
        lines.append("")
        lines.extend(
            table(
                "Reaches",
                ["APPLIANCE", "TYPE", "PERFORMER", "THROUGH", "IGNORES"],
                [
                    [
                        r["appliance"],
                        r["type"] or "?",
                        r["performer"],
                        r["through"],
                        ", ".join(r["ignores"]) or "-",
                    ]
                    for r in description["reaches"]
                ],
            )
        )
        lines.append("")
        lines.extend(
            table(
                "Started by",
                ["PERFORMER", "APPLIANCE", "SOURCE"],
                [
                    [s["performer"], s["appliance"], s["source"]]
                    for s in description["started by"]
                ],
            )
        )
        return "\n".join(lines) + "\n"


def _received_by(sending: Sending, appliances: List[Any]) -> Dict[str, Any]:
    """What a schedule sends some appliances' performers, and, for each
    event, the appliances whose type ignores it, by type."""
    ignored: Dict[str, Dict[str, List[str]]] = {}
    for event in sending.names():
        for appliance in appliances:
            if ignores(appliance.type, event):
                found = ignored.setdefault(event, {}).setdefault(
                    appliance.type, []
                )
                if appliance.name not in found:
                    found.append(appliance.name)
    return {
        "sender": sending.sender(),
        "source": str(sending.by.source),
        "events": [entry(e) for e in sending.events],
        "ignored": ignored,
    }


def _receives_text(receives: List[Dict[str, Any]]) -> List[str]:
    if not receives:
        return ["Receives: -"]
    lines = ["Receives:"]
    for received in receives:
        lines.extend(senders_text([received], "  "))
        for event in received["events"]:
            note = "; ".join(
                "ignored by {}: {}".format(type_name, ", ".join(found))
                for type_name, found in received["ignored"]
                .get(event.get("event"), {})
                .items()
            )
            lines.append("    {}  {}".format(entry_text(event), note).rstrip())
    return lines
