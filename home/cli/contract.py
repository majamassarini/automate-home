# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl contract check|accept``: does the wiring still fit the appliance
types of the automate-home installed?

``check`` compares each appliance's contract with the one in the lock file
(:mod:`home.configuration.lock`): states, event types and transitions added
or removed, the wiring a removed state or event type leaves behind, and the
properties of the new states. It exits with 1 when an appliance changed,
isn't locked, or is locked and gone.

``accept`` writes today's contracts into the lock file, after review: for
some appliances, every appliance of a type, or all of them. It touches the
lock file only.
"""

import argparse
import importlib.metadata
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, TextIO, Tuple

from home.appliance.contract_changes import Changes, compare
from home.cli import output, target
from home.cli.describe.common import contract_of, event_type
from home.configuration import Configuration
from home.configuration import lock as lock_file
from home.configuration.resource import Appliance, Source, Tagged

FORMATS = ("text", "yaml", "json")

#: the fields of a schedule holding the events it sends
EVENT_FIELDS = ("notify events", "notify more events", "and notify new events")

#: the fields of a state trigger naming a state
STATE_FIELDS = (
    "when appliance state became",
    "when appliance state became (and appliance state duration elapsed)",
    "when appliance state is no more",
)


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "contract",
        parents=[options],
        help="does the wiring still fit the appliance types",
        description=__doc__.split("\n\n")[0].strip(),
    )
    actions = parser.add_subparsers(
        dest="action", metavar="ACTION", required=True
    )
    check = actions.add_parser(
        "check",
        parents=[options],
        help="compare the contracts with the lock file",
    )
    check.add_argument("-o", "--output", choices=FORMATS, default="text")
    check.set_defaults(run=run_check)
    accept = actions.add_parser(
        "accept",
        parents=[options],
        help="write today's contracts into the lock file",
    )
    accept.add_argument("appliances", metavar="APPLIANCE", nargs="*")
    accept.add_argument("--type", metavar="TYPE", dest="type_name")
    accept.add_argument("--all", action="store_true", dest="every")
    accept.set_defaults(run=run_accept)


def version() -> str:
    try:
        return importlib.metadata.version("automate-home")
    except importlib.metadata.PackageNotFoundError:
        return "(not installed)"


@dataclass
class Report:
    """One appliance's comparison."""

    name: str
    #: unchanged, changed, not locked, gone, unknown type
    status: str
    type_name: str = ""
    accepted_with: str = ""
    changes: Optional[Changes] = None
    #: the wiring a removed state or event type leaves behind
    affected: List[Tuple[Source, str]] = field(default_factory=list)
    #: new states nothing waits for yet
    unwired: List[str] = field(default_factory=list)

    @property
    def fails(self) -> bool:
        return self.status in ("changed", "not locked", "gone")


def check(configuration: Configuration, lock: lock_file.Lock) -> List[Report]:
    reports = []
    for appliance in configuration.appliances:
        current = contract_of(appliance.type)
        entry = lock.entries.get(appliance.name)
        if current is None:
            reports.append(
                Report(appliance.name, "unknown type", appliance.type)
            )
        elif entry is None:
            reports.append(
                Report(appliance.name, "not locked", appliance.type)
            )
        elif entry.fingerprint == current.fingerprint:
            reports.append(Report(appliance.name, "unchanged", appliance.type))
        else:
            old = lock.contract(appliance.name)
            changes = compare(old or _empty(), current.to_dict())
            reports.append(
                Report(
                    appliance.name,
                    "changed",
                    appliance.type,
                    entry.automate_home,
                    changes,
                    affected(configuration, appliance, changes),
                    unwired(configuration, appliance, changes),
                )
            )
    names = {a.name for a in configuration.appliances}
    for name, entry in sorted(lock.entries.items()):
        if name not in names:
            reports.append(
                Report(name, "gone", entry.type, entry.automate_home)
            )
    return reports


def _empty() -> Dict[str, Any]:
    return {"states": {}, "transitions": []}


def affected(
    configuration: Configuration, appliance: Appliance, changes: Changes
) -> List[Tuple[Source, str]]:
    """
    The wiring of an appliance using a state or an event type its contract
    no longer has: schedules waiting for the state, schedules and its own
    protocol triggers sending the event.
    """
    found: List[Tuple[Source, str]] = []
    removed_states = set(changes.states_removed)
    removed_events = set(changes.events_removed)
    for performer in configuration.performers_of(appliance.name):
        for trigger in performer.triggers:
            for event in _events(trigger):
                if event_type(_tag(event)) in removed_events:
                    found.append(
                        (
                            performer.source,
                            "performer {!r} sends {}".format(
                                performer.name, _tag(event)
                            ),
                        )
                    )
        for schedule in configuration.schedules_for(performer.name):
            for name in _states(schedule.fields):
                if name in removed_states:
                    found.append(
                        (
                            schedule.source,
                            "schedule {!r} waits for state {!r}".format(
                                schedule.name, name
                            ),
                        )
                    )
            for event in _sent(schedule.fields):
                if event_type(_tag(event)) in removed_events:
                    found.append(
                        (
                            schedule.source,
                            "schedule {!r} sends {}".format(
                                schedule.name, _tag(event)
                            ),
                        )
                    )
    return sorted(set(found), key=lambda f: (f[0].path, f[0].line, f[1]))


def unwired(
    configuration: Configuration, appliance: Appliance, changes: Changes
) -> List[str]:
    """The new states no state trigger of the appliance waits for."""
    waited = {
        name
        for performer in configuration.performers_of(appliance.name)
        for schedule in configuration.schedules_for(performer.name)
        for name in _states(schedule.fields)
    }
    return [s for s in changes.states_added if s not in waited]


def _tag(event: Any) -> str:
    return event.tag if isinstance(event, Tagged) else str(event)


def _events(trigger: Any) -> List[Any]:
    if isinstance(trigger, Tagged) and isinstance(trigger.value, dict):
        return list(trigger.value.get("events") or [])
    return []


def _sent(fields: Dict[str, Any]) -> List[Any]:
    return [e for f in EVENT_FIELDS for e in (fields.get(f) or [])]


def _states(fields: Dict[str, Any]) -> List[str]:
    found: List[str] = []
    for name in STATE_FIELDS:
        value = fields.get(name)
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, list):
            found += [str(v) for v in value]
    return found


def run_check(
    arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    header, configuration, root = found
    reports = check(configuration, lock_file.read(root))
    if arguments.output == "yaml":
        stdout.write(
            "# {}\n{}".format(
                header, output.yaml_documents([(None, data(reports))])
            )
        )
    elif arguments.output == "json":
        stderr.write(header + "\n")
        stdout.write(output.json_documents([data(reports)]) + "\n")
    else:
        stdout.write(text(header, reports))
    return 1 if any(r.fails for r in reports) else 0


def text(header: str, reports: List[Report]) -> str:
    lines = [header]
    for report in reports:
        lines += _report_text(report)
    counted: Dict[str, int] = {}
    for report in reports:
        counted[report.status] = counted.get(report.status, 0) + 1
    lines.append(
        "{} appliances: {}".format(
            len(reports),
            ", ".join(
                "{} {}".format(n, s) for s, n in sorted(counted.items())
            ),
        )
    )
    return "\n".join(lines) + "\n"


def _report_text(report: Report) -> List[str]:
    title = "{} ({})".format(report.name, report.type_name)
    if report.status == "unchanged":
        return []
    if report.status == "unknown type":
        return [title + ": a type automate-home doesn't have (see validate)"]
    if report.status == "not locked":
        return [
            "{}: not locked: homectl contract accept {!r}".format(
                title, report.name
            )
        ]
    if report.status == "gone":
        return [
            title + ": locked, but no longer in the configuration:"
            " homectl contract accept --all"
        ]
    changes = report.changes
    assert changes is not None
    lines = [
        "{}: the contract changed since automate-home {}".format(
            title, report.accepted_with
        )
    ]
    for state in changes.states_added:
        lines.append(
            "  state added: {}{}".format(
                state,
                ", nothing waits for it" if state in report.unwired else "",
            )
        )
    for state in changes.states_removed:
        lines.append("  state removed: {}".format(state))
    for event in changes.events_removed:
        lines.append("  event type no state uses any more: {}".format(event))
    for state, events in changes.reacts_added.items():
        lines.append("  {} now reacts to: {}".format(state, ", ".join(events)))
    for state, events in changes.reacts_removed.items():
        lines.append(
            "  {} no longer reacts to: {}".format(state, ", ".join(events))
        )
    for transition in changes.transitions_added:
        lines.append("  transition added: {}".format(transition))
    for transition in changes.transitions_removed:
        lines.append("  transition removed: {}".format(transition))
    for found in changes.properties:
        lines.append(
            "  property {}: does this state need its own value?".format(found)
        )
    for source, what in report.affected:
        lines.append("  affected: {}: {}".format(source, what))
    return lines


def data(reports: List[Report]) -> Dict[str, Any]:
    return {
        "appliances": [
            {
                "name": r.name,
                "type": r.type_name,
                "status": r.status,
                "accepted with": r.accepted_with or None,
                "changes": _changes_data(r.changes) if r.changes else None,
                "affected": [
                    {"path": s.path, "line": s.line, "what": what}
                    for s, what in r.affected
                ],
                "nothing waits for": r.unwired,
            }
            for r in reports
            if r.status != "unchanged"
        ],
        "unchanged": sum(1 for r in reports if r.status == "unchanged"),
    }


def _changes_data(changes: Changes) -> Dict[str, Any]:
    return {
        "states added": changes.states_added,
        "states removed": changes.states_removed,
        "event types removed": changes.events_removed,
        "reacts to, added": changes.reacts_added,
        "reacts to, removed": changes.reacts_removed,
        "transitions added": [str(t) for t in changes.transitions_added],
        "transitions removed": [str(t) for t in changes.transitions_removed],
        "properties": [str(p) for p in changes.properties],
    }


def run_accept(
    arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
) -> int:
    forms = sum(
        [
            bool(arguments.appliances),
            bool(arguments.type_name),
            arguments.every,
        ]
    )
    if forms != 1:
        stderr.write("error: give APPLIANCE..., --type TYPE or --all\n")
        return 1
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    _, configuration, root = found
    chosen = _chosen(configuration, arguments, stderr)
    if chosen is None:
        return 1
    lock = lock_file.read(root)
    installed = version()
    for appliance in chosen:
        lock.accept(
            appliance.name,
            appliance.type,
            contract_of(appliance.type),
            installed,
        )
    forgotten = []
    if arguments.every:
        names = {a.name for a in configuration.appliances}
        forgotten = [n for n in lock.entries if n not in names]
        for name in forgotten:
            lock.forget(name)
    lock_file.write(root, lock)
    stdout.write(
        "{}: accepted {} with automate-home {}{}; nothing else was"
        " written\n".format(
            lock_file.LOCK_FILE_NAME,
            target.count(len(chosen), "appliance"),
            installed,
            (
                ", forgot {}".format(target.count(len(forgotten), "appliance"))
                if forgotten
                else ""
            ),
        )
    )
    return 0


def _chosen(
    configuration: Configuration, arguments: argparse.Namespace, stderr: TextIO
) -> Optional[List[Appliance]]:
    """The appliances to accept, or None (with an error)."""
    if arguments.every:
        chosen = list(configuration.appliances)
    elif arguments.type_name:
        chosen = [
            a
            for a in configuration.appliances
            if a.type == arguments.type_name
        ]
        if not chosen:
            stderr.write(
                "error: no appliance of type {!r}\n".format(
                    arguments.type_name
                )
            )
            return None
    else:
        chosen = []
        for name in arguments.appliances:
            appliance = configuration.appliance(name)
            if appliance is None:
                stderr.write("error: appliance {!r} not found\n".format(name))
                return None
            chosen.append(appliance)
    unknown = [a for a in chosen if contract_of(a.type) is None]
    if unknown:
        stderr.write(
            "error: {!r} is of type {!r}, which doesn't exist\n".format(
                unknown[0].name, unknown[0].type
            )
        )
        return None
    return chosen
