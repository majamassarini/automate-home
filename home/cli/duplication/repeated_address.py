# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Protocol addresses that several performers listen to: the same button
declared again for each set of events it sends.
"""

from typing import Any, Dict, Iterator, List, Tuple

from home.cli.duplication.base import Detector, Finding, show, short_tag
from home.configuration import Configuration
from home.configuration.resource import Performer, Tagged


class RepeatedAddress(Detector):
    """
    The same protocol trigger address (and scene number) in the triggers
    of more than one performer.

    One button, declared again for each event it sends:

    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import Performer, Role, Source, Tagged
    >>> def button(name, event, number, line):
    ...     return Performer(name, "luce", [], [Tagged(
    ...         "knx_plugin.trigger.dpt_scene_control.Activate",
    ...         {"addresses": [Tagged("address", "knx.scene")],
    ...          "number": number,
    ...          "events": [Tagged("home.appliance.light.event.forced.Event." + event, "")]})],
    ...         [], Source("pulsanti.yaml", line), Role.INPUT)
    >>> home = Configuration({})
    >>> home.add(button("accendi", "On", 1, 1))
    >>> home.add(button("spegni", "Off", 1, 9))
    >>> [found] = RepeatedAddress().findings(home)
    >>> print(found)
    pulsanti.yaml:1: knx.scene number 1 is a protocol trigger of 2 performers [repeated-address]
        PERFORMER  TRIGGER                             EVENTS            SOURCE
        accendi    trigger.dpt_scene_control.Activate  light.forced.On   pulsanti.yaml:1
        spegni     trigger.dpt_scene_control.Activate  light.forced.Off  pulsanti.yaml:9

    Another scene number on the same address is another button:

    >>> home = Configuration({})
    >>> home.add(button("accendi", "On", 1, 1))
    >>> home.add(button("spegni", "Off", 2, 9))
    >>> list(RepeatedAddress().findings(home))
    []
    """

    ID = "repeated-address"

    def findings(self, configuration: Configuration) -> Iterator[Finding]:
        found: Dict[Tuple[str, ...], List[Tuple[Performer, Any]]] = {}
        for performer in configuration.performers:
            for trigger in performer.triggers:
                for key in addresses(trigger):
                    found.setdefault(key, []).append((performer, trigger))
        for key, triggers in found.items():
            performers = {p.name for p, _ in triggers}
            if len(performers) < 2:
                continue
            first = triggers[0][0]
            yield self.finding(
                first.source,
                "{} is a protocol trigger of {} performers".format(
                    " ".join(key[1:]), len(performers)
                ),
                ["PERFORMER", "TRIGGER", "EVENTS", "SOURCE"],
                [
                    [
                        p.name,
                        short_tag(t.tag).split(".", 1)[-1],
                        (
                            show(t.value.get("events"))
                            if isinstance(t.value, dict)
                            else ""
                        ),
                        str(p.source),
                    ]
                    for p, t in triggers
                ],
                [p.for_appliance for p, _ in triggers],
            )


def addresses(trigger: Any) -> List[Tuple[str, ...]]:
    """
    Where a protocol trigger listens: its plugin, each address or entity,
    and its scene number when it has one.

    >>> addresses(Tagged("knx_plugin.trigger.dpt_scene_control.Activate",
    ...     {"addresses": [Tagged("address", "knx.scene")], "number": 14}))
    [('knx_plugin', 'knx.scene', 'number 14')]
    >>> addresses(Tagged("home_assistant_plugin.trigger.Always",
    ...     {"entity_id": "sensor.wind"}))
    [('home_assistant_plugin', 'sensor.wind')]
    """
    if not isinstance(trigger, Tagged) or not isinstance(trigger.value, dict):
        return []
    plugin = trigger.tag.split(".")[0]
    fields = trigger.value
    number = (
        ("number {}".format(fields["number"]),) if "number" in fields else ()
    )
    places = list(_flat(fields.get("addresses") or []))
    if "entity_id" in fields:
        places.append(str(fields["entity_id"]))
    return [(plugin, place) + number for place in places]


def _flat(items: List[Any]) -> Iterator[str]:
    for item in items:
        if isinstance(item, list):
            yield "+".join(_flat(item))
        elif isinstance(item, Tagged):
            yield str(item.value)
        else:
            yield str(item)
