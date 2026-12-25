# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Deliveries the appliance's type ignores entirely."""

import enum
from typing import Dict, Iterator, List, Tuple

from home.explain.events import event_name
from home.cli.flow import sender_text
from home.explain import flow
from home.cli.checks.base import Check, Checked, Finding, Level, source_of
from home.configuration.resource import Source


class DeadDelivery(Check):
    """
    A delivery whose events the appliance's type all ignores: the wiring
    does nothing. It is an error when an event is clearly wrong for the
    type (another appliance type's event, a value that isn't an event) or
    the appliance's own protocol trigger sends it; the other events
    (sun, sleepiness, alarm, …) are general events a group sends to
    appliances of several types: see :class:`IgnoredByPartOfAGroup`.
    """

    ID = "dead-delivery"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for found, appliances in self._dead(checked, wrong=True).items():
            yield self.finding(found[0], self._message(found, appliances))

    @staticmethod
    def _dead(
        checked: Checked, wrong: bool
    ) -> Dict[Tuple[Source, str, str], List[str]]:
        """The dead deliveries, by sender, way and events, with the
        appliances they reach."""
        found: Dict[Tuple[Source, str, str], List[str]] = {}
        if checked.graph is None:
            return found
        graph = checked.graph
        for sent in graph.flows:
            if not sent.events or not any(
                isinstance(f, flow.Ignored)
                for f in graph.findings(sent, sent.events[0])
            ):
                continue
            if _clearly_wrong(sent) != wrong:
                continue
            key = (
                source_of(sent.sender),
                sender_text(sent.sender),
                ", ".join(sent.names(None)),
            )
            appliances = found.setdefault(key, [])
            label = "{!r} ({})".format(
                sent.appliance.name, sent.appliance.type
            )
            if label not in appliances:
                appliances.append(label)
        return found

    @staticmethod
    def _message(found: Tuple[Source, str, str], appliances: List[str]) -> str:
        return "{} sends {} to {}, whose {} all of it".format(
            found[1],
            found[2],
            _appliances(appliances),
            "type ignores" if len(appliances) == 1 else "types ignore",
        )


class IgnoredByPartOfAGroup(DeadDelivery):
    """A general event (sun, sleepiness, alarm, …) sent to appliances
    whose type ignores it, usually through a group of mixed types."""

    ID = "ignored-event"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for found, appliances in self._dead(checked, wrong=False).items():
            yield self.finding(found[0], self._message(found, appliances))


def _appliances(labels: List[str]) -> str:
    """
    The appliances by name, or, when there are more than three, how many
    of each type.

    >>> _appliances(["'a' (light)", "'b' (light.zone)"])
    "'a' (light), 'b' (light.zone)"
    >>> _appliances(["'a' (light)", "'b' (light)", "'c' (light.zone)",
    ...     "'d' (light)"])
    '4 appliances: light ×3, light.zone ×1'
    """
    if len(labels) <= 3:
        return ", ".join(labels)
    types: Dict[str, int] = {}
    for label in labels:
        kind = label.rsplit(" (", 1)[1].rstrip(")")
        types[kind] = types.get(kind, 0) + 1
    return "{} appliances: {}".format(
        len(labels),
        ", ".join("{} ×{}".format(kind, n) for kind, n in types.items()),
    )


def _clearly_wrong(sent: flow.Flow) -> bool:
    """Whether a dead delivery is a mistake, not a general event a group
    sends to appliances of several types."""
    if isinstance(sent.sender, flow.ProtocolSending):
        return True
    return any(
        not (
            isinstance(event, enum.Enum)
            and event_name(event).startswith("home.event.")
        )
        for event in sent.events
    )
