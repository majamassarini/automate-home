# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
The checks of ``homectl validate``: what is wrong in a configuration,
where it is written.

Each check is a class with an ``ID`` and a ``findings(checked)`` method.
Some read the configuration as written; the others read the home it
builds (:mod:`home.cli.flow`), and run only when it can be built.

Errors are mistakes: the configuration doesn't do what it says. Warnings
are wiring that does nothing, or something worth a look; ``--strict``
makes them fail too.
"""

import enum
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

from home.cli import built, flow
from home.cli.describe.common import contract_of
from home.configuration import Configuration
from home.configuration.build import BuildError, HomeRecordingFailures
from home.configuration.resource import Performer, Schedule, Source


class Level(enum.Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    """
    Something wrong, where it is written.

    >>> print(Finding(Source("a.yaml", 3), Level.ERROR, "duplicate", "x"))
    a.yaml:3: error: x [duplicate]
    """

    source: Source
    level: Level
    check: str
    message: str

    def __str__(self) -> str:
        return "{}: {}: {} [{}]".format(
            self.source, self.level.value, self.message, self.check
        )


class Checked:
    """
    A configuration with what the checks need: its directory, and the home
    it builds, unless it can't be built.
    """

    def __init__(self, configuration: Configuration, root: Path):
        self.configuration = configuration
        self.root = root
        self.unimportable = built.import_plugins(configuration)
        self.home: Optional[HomeRecordingFailures] = None
        self.graph: Optional[flow.Graph] = None
        self.not_built: Optional[BuildError] = None
        try:
            self.home = built.build_to_check(configuration, root)
        except BuildError as error:
            self.not_built = error
        else:
            self.graph = flow.Graph(self.home)

    def reached(self, schedule: Schedule) -> List[Tuple[str, Performer]]:
        """The performers the schedule sends to, each with the group or
        performer field it is reached through."""
        found = []
        for performer in self.configuration.performers:
            for group in schedule.for_groups:
                if group in performer.in_groups:
                    found.append((group, performer))
            if performer.name in schedule.for_performers:
                found.append((performer.name, performer))
        return found


class Check:
    ID = ""
    LEVEL = Level.ERROR

    def findings(self, checked: Checked) -> Iterator[Finding]:
        raise NotImplementedError

    def finding(self, source: Source, message: str) -> Finding:
        return Finding(source, self.LEVEL, self.ID, message)


class ConfigurationProblems(Check):
    """YAML that doesn't parse, a name defined twice, a reference to a
    resource that doesn't exist: the problems found reading it."""

    ID = "configuration"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for problem in checked.configuration.problems:
            yield self.finding(problem.source, problem.message)


class UnknownApplianceType(Check):
    """An appliance of a type automate-home doesn't have."""

    ID = "appliance-type"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for appliance in checked.configuration.appliances:
            if contract_of(appliance.type) is None:
                yield self.finding(
                    appliance.source,
                    "appliance {!r} is of type {!r}, which doesn't"
                    " exist".format(appliance.name, appliance.type),
                )


class UnimportablePlugin(Check):
    """A plugin the configuration's tags name that can't be imported: its
    performers can't be checked, nor built by the brain."""

    ID = "plugin"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for unimportable in checked.unimportable:
            first = checked.configuration.performer(unimportable.performers[0])
            yield self.finding(
                first.source if first else Source("", 0), str(unimportable)
            )


class NotBuilt(Check):
    """What can't be built: a performer whose triggers or commands its
    plugin can't make, a schedule its type rejects, or, stopping the
    build, a schedule type that doesn't exist or a value that can't be
    resolved."""

    ID = "build"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.not_built is not None and not any(
            contract_of(a.type) is None
            for a in checked.configuration.appliances
        ):
            yield self.finding(
                checked.not_built.source,
                "{}: the home can't be built, so what it delivers isn't"
                " checked".format(checked.not_built.message),
            )
        if checked.home is None:
            return
        missing = tuple(
            "nothing builds !{}.".format(u.module)
            for u in checked.unimportable
        )
        for failure in checked.home.failures:
            if missing and failure.message.startswith(missing):
                continue  # the plugin check says it once
            yield self.finding(
                failure.source, "{}; it does nothing".format(failure.message)
            )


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
                _source(sent.sender),
                sent.sender.text(),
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
            and flow.event_name(event).startswith("home.event.")
        )
        for event in sent.events
    )


def _source(sender: flow.Sending) -> Source:
    if isinstance(sender, flow.ProtocolSending):
        return sender.performer.source
    return sender.schedule.source


class AnotherStatesProperty(Check):
    """A property event a state trigger sends while the appliance is in a
    state taking that property from another event (a ``volume`` in Sleepy
    Forced On, which plays at the ``sleepy_volume``)."""

    ID = "another-states-property"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.graph is None:
            return
        seen = set()
        for sent in checked.graph.flows:
            for event in sent.events:
                for found in checked.graph.findings(sent, event):
                    if not isinstance(found, flow.AnotherStatesProperty):
                        continue
                    message = "{} sends {} to {!r}: {}".format(
                        sent.sender.text(),
                        flow.text(event, sent.appliance.type),
                        sent.appliance.name,
                        found.text(),
                    )
                    if message not in seen:
                        seen.add(message)
                        yield self.finding(_source(sent.sender), message)


class UnknownState(Check):
    """A state trigger naming a state that no appliance it reaches has."""

    ID = "unknown-state"

    FIELDS = (
        "when appliance state became",
        "when appliance state became (and appliance state duration elapsed)",
        "when appliance state is no more",
    )

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            names = [
                name
                for field in self.FIELDS
                for name in _names(schedule.fields.get(field))
            ]
            if not names:
                continue
            states = set()
            types = set()
            for _, performer in checked.reached(schedule):
                appliance = checked.configuration.appliance(
                    performer.for_appliance
                )
                found = contract_of(appliance.type) if appliance else None
                if found is not None:
                    states |= set(found.states)
                    types.add(appliance.type)
            if not types:
                continue
            for name in names:
                if name not in states:
                    yield self.finding(
                        schedule.source,
                        "schedule {!r} waits for state {!r}, which {} {}"
                        " doesn't have".format(
                            schedule.name,
                            name,
                            "type" if len(types) == 1 else "types",
                            ", ".join(sorted(types)),
                        ),
                    )


def _names(value: Any) -> List[str]:
    """
    >>> _names("Fade In"), _names(["On", "Off"]), _names(None)
    (['Fade In'], ['On', 'Off'], [])
    """
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value]


class DelayTriggerFields(Check):
    """
    The delayed protocol triggers, written as they should be:

    - a ``protocol.delay`` replays its protocol trigger's events after the
      timeout, which is right only in a few cases: it must say why, with a
      comment saying "the replay is" (wanted); everything else uses
      ``protocol.delay.own_events``;
    - a ``protocol.delay.own_events`` or ``protocol.delay.cancellable``
      sends its ``notify events``, and has no ``notify more events``;
    - a ``protocol.delay.cancellable`` says what cancels it, ``unless
      before triggered performers``.
    """

    ID = "delay-trigger"

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            message = self._wrong(checked, schedule)
            if message:
                yield self.finding(schedule.source, message)

    def _wrong(self, checked: Checked, schedule: Schedule) -> Optional[str]:
        fields = schedule.fields
        if schedule.type == "protocol.delay":
            if "the replay is" not in _written(checked, schedule):
                return (
                    "schedule {!r} replays its protocol trigger's events"
                    " after the timeout: use protocol.delay.own_events, or"
                    " add a comment saying why the replay is"
                    " wanted".format(schedule.name)
                )
        if schedule.type in (
            "protocol.delay.own_events",
            "protocol.delay.cancellable",
        ) and (
            "notify events" not in fields or "notify more events" in fields
        ):
            return "schedule {!r} ({}) sends its 'notify events' only".format(
                schedule.name, schedule.type
            )
        if (
            schedule.type == "protocol.delay.cancellable"
            and "unless before triggered performers" not in fields
        ):
            return (
                "schedule {!r} says nothing cancels it: add 'unless before"
                " triggered performers'".format(schedule.name)
            )
        return None


def _written(checked: Checked, schedule: Schedule) -> str:
    """The text of a schedule as written, comments included: from its line
    to the next resource of its file, with the comment lines just before
    it."""
    path = checked.root / schedule.source.path
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    others = sorted(
        r.source.line
        for r in _resources(checked.configuration)
        if r.source.path == schedule.source.path
        and r.source.line > schedule.source.line
    )
    start = schedule.source.line - 1
    while start > 0 and lines[start - 1].lstrip().startswith("#"):
        start -= 1
    end = (others[0] - 1) if others else len(lines)
    return "\n".join(lines[start:end])


def _resources(configuration: Configuration) -> List[Any]:
    return (
        list(configuration.appliances)
        + list(configuration.performers)
        + list(configuration.groups)
        + list(configuration.schedules)
    )


class EmptyGroup(Check):
    """A group no performer joins: whatever is sent to it reaches
    nobody."""

    ID = "empty-group"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for group in checked.configuration.groups:
            if not checked.configuration.performers_in(group.name):
                yield self.finding(
                    group.source,
                    "group {!r} has no performers".format(group.name),
                )


class UnusedGroup(Check):
    """A group no schedule sends to, or names: it does nothing."""

    ID = "unused-group"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        used = set()
        for schedule in checked.configuration.schedules:
            used |= set(schedule.for_groups)
            used |= set(schedule.performer_references())
        for group in checked.configuration.groups:
            if group.name not in used:
                yield self.finding(
                    group.source,
                    "no schedule sends to group {!r} or names it".format(
                        group.name
                    ),
                )


class EmptySchedule(Check):
    """A schedule with neither ``for groups`` nor ``for performers`` (nor a
    timer's ``to performers``): its events reach nobody."""

    ID = "empty-schedule"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            if (
                not schedule.for_groups
                and not schedule.for_performers
                and not schedule.fields.get("to performers")
            ):
                yield self.finding(
                    schedule.source,
                    "schedule {!r} sends to no group and no"
                    " performer".format(schedule.name),
                )


class ReachedTwice(Check):
    """A performer one schedule reaches through more than one group or
    field: its commands run once per notified event, so they run twice."""

    ID = "reached-twice"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            ways: Dict[str, List[str]] = {}
            for through, performer in checked.reached(schedule):
                ways.setdefault(performer.name, []).append(through)
            for name, links in ways.items():
                if len(links) > 1:
                    yield self.finding(
                        schedule.source,
                        "schedule {!r} reaches performer {!r} {} times,"
                        " through {}".format(
                            schedule.name,
                            name,
                            len(links),
                            ", ".join(repr(link) for link in links),
                        ),
                    )


class AlwaysSendingCommand(Check):
    """A performer without triggers with a command that sends even when
    the state doesn't change: it runs, and sends, on every change of its
    appliance from the web UI (homino#91)."""

    ID = "always-send"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.home is None:
            return
        for performer in checked.home.performers:
            written = checked.configuration.performer(performer.name)
            if written is None or written.triggers:
                continue
            state = performer.appliance.state
            for command, tag in zip(
                performer.commands, _tags(written.commands)
            ):
                if _sends_on_no_change(command, state):
                    yield self.finding(
                        written.source,
                        "performer {!r} has no triggers, and its command {}"
                        " sends even when the state doesn't change: it is"
                        " sent on every web UI change of {!r}".format(
                            performer.name,
                            tag,
                            written.for_appliance,
                        ),
                    )


def _tags(written: List[Any]) -> List[str]:
    """The tags of commands as written, in their order."""
    return [getattr(item, "tag", type(item).__name__) for item in written]


def _sends_on_no_change(command: Any, state: Any) -> bool:
    try:
        return bool(command.make_msgs_from(state, state))
    except Exception:  # a plugin's command can fail in many ways
        return False


CHECKS: Sequence[Check] = (
    ConfigurationProblems(),
    UnknownApplianceType(),
    UnimportablePlugin(),
    NotBuilt(),
    DeadDelivery(),
    UnknownState(),
    DelayTriggerFields(),
    AnotherStatesProperty(),
    IgnoredByPartOfAGroup(),
    EmptyGroup(),
    UnusedGroup(),
    EmptySchedule(),
    ReachedTwice(),
    AlwaysSendingCommand(),
)


def run(checked: Checked) -> List[Finding]:
    """Every finding, by file and line."""
    found = [f for check in CHECKS for f in check.findings(checked)]
    return sorted(found, key=lambda f: (f.source.path, f.source.line, f.check))


def count(found: List[Finding]) -> Dict[str, int]:
    """
    How many of each finding, by check.

    >>> count([Finding(Source("a", 1), Level.ERROR, "x", "m")] * 2)
    {'x': 2}
    """
    counted: Dict[str, int] = {}
    for finding in found:
        counted[finding.check] = counted.get(finding.check, 0) + 1
    return counted
