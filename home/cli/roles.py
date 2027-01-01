# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl propose roles``: a role for each performer written without one
(homino#91), whether it is sure, and why. With ``--write`` the sure ones
are written; answer the others with ``homectl set role``.

``homectl set role PERFORMER ROLE``: write a performer's role.

The proposal reads what a performer has:

* no commands: an ``input``, turning device messages (or its schedules'
  events) into events of its appliance;
* triggers and commands: an ``action``, run by its own trigger. If the
  main performer already has all its commands, it is probably a button
  forcing a state: an ``input``, once its commands are taken out;
* commands only: the ``main`` performer when it is the only one of its
  appliance. When there are several, the one with the most commands is
  proposed as main, the others as actions run by their schedules: to
  check.

Both write through ``homectl apply``'s landing: the configuration is
checked in a copy first, and nothing is written when the change adds an
error.
"""

import argparse
import dataclasses
from typing import Any, Dict, List, Optional, TextIO

from home.cli import landing, output, target
from home.configuration import Configuration
from home.configuration.resource import Performer, Role, Schedule
from home.configuration.writer import Changes, WriteError

#: the fields of a state schedule naming its state
STATE_FIELDS = (
    "when appliance state became",
    "when appliance state is no more",
)


@dataclasses.dataclass(frozen=True)
class Proposal:
    """A role for a performer, whether it is sure, and why."""

    performer: Performer
    role: Role
    sure: bool
    why: str

    def row(self) -> List[str]:
        """
        The proposal as a row of the table.

        >>> from home.configuration.resource import Source
        >>> p = Performer("b", "luce", [], ["t"], [], Source("a.yaml", 3), None)
        >>> Proposal(p, Role.INPUT, True, "triggers only").row()
        ['b', 'luce', 'input', 'yes', 'triggers only', 'a.yaml:3']
        """
        return [
            self.performer.name,
            self.performer.for_appliance,
            self.role.value,
            "yes" if self.sure else "check",
            self.why,
            str(self.performer.source),
        ]


COLUMNS = ["PERFORMER", "APPLIANCE", "ROLE", "SURE", "WHY", "SOURCE"]


def propose(configuration: Configuration) -> List[Proposal]:
    """
    A proposal for each performer without a role, in the order they are
    written.

    >>> from home.configuration.resource import Source
    >>> c = Configuration({})
    >>> def add(name, appliance, triggers, commands, role):
    ...     c.add(Performer(name, appliance, [], triggers, commands,
    ...                     Source("a.yaml", 1), role))
    >>> add("light", "luce", [], ["relay", "dim"], None)
    >>> add("switch", "luce", ["1/1/1"], [], None)
    >>> add("force on", "luce", ["1/1/9"], ["relay"], None)
    >>> add("dimmer", "luce", ["1/1/8"], ["step"], None)
    >>> add("player", "sonos", [], ["play", "volume"], None)
    >>> add("join", "sonos", [], ["join"], None)
    >>> add("written", "tenda", [], ["up"], Role.MAIN)
    >>> add("tenda again", "tenda", [], ["up"], None)
    >>> add("tenda schedules", "tenda", [], [], None)
    >>> for p in propose(c):
    ...     print(p.performer.name, p.role.value, p.sure, "-", p.why)
    light main True - the only performer of 'luce' without triggers: it runs on every change
    switch input True - triggers only
    force on input False - main 'light' already sends all its commands: take them out
    dimmer action True - its triggers run its own commands
    player main False - the most commands of the 2 performers of 'sonos' without triggers
    join action False - besides main 'player', run by no schedule
    tenda again action True - 'tenda' already has main 'written'
    tenda schedules input True - no commands: it delivers its schedules' events
    """
    mains = _mains(configuration)
    return [
        _proposal(configuration, performer, mains.get(performer.for_appliance))
        for performer in configuration.performers
        if performer.role is None
    ]


def _mains(configuration: Configuration) -> Dict[str, Performer]:
    """
    The main performer of each appliance: the one written main, or else
    the performer without triggers with the most commands, the first
    written when they have as many.

    >>> from home.configuration.resource import Source
    >>> c = Configuration({})
    >>> for name, commands in (("a", ["x"]), ("b", ["x", "y"]), ("c", ["z", "w"])):
    ...     c.add(Performer(name, "luce", [], [], commands, Source("a.yaml", 1), None))
    >>> _mains(c)["luce"].name
    'b'
    """
    mains: Dict[str, Performer] = {}
    for performer in configuration.performers:
        if performer.role is Role.MAIN:
            mains[performer.for_appliance] = performer
    for performer in configuration.performers:
        appliance = performer.for_appliance
        if performer.role is not None or performer.triggers:
            continue
        if not performer.commands:
            continue
        found = mains.get(appliance)
        if found is None or (
            found.role is None
            and len(performer.commands) > len(found.commands)
        ):
            mains[appliance] = performer
    return mains


def _proposal(
    configuration: Configuration,
    performer: Performer,
    main: Optional[Performer],
) -> Proposal:
    """The proposal for one performer, given its appliance's main."""
    if not performer.commands:
        if performer.triggers:
            return Proposal(performer, Role.INPUT, True, "triggers only")
        return Proposal(
            performer,
            Role.INPUT,
            True,
            "no commands: it delivers its schedules' events",
        )
    if performer.triggers:
        if main is not None and all(
            command in main.commands for command in performer.commands
        ):
            return Proposal(
                performer,
                Role.INPUT,
                False,
                "main {!r} already sends all its commands: take them"
                " out".format(main.name),
            )
        return Proposal(
            performer, Role.ACTION, True, "its triggers run its own commands"
        )
    appliance = performer.for_appliance
    assert main is not None
    if main.role is Role.MAIN:
        return Proposal(
            performer,
            Role.ACTION,
            True,
            "{!r} already has main {!r}".format(appliance, main.name),
        )
    bare = [
        p
        for p in configuration.performers_of(appliance)
        if p.role is None and not p.triggers and p.commands
    ]
    if len(bare) == 1:
        return Proposal(
            performer,
            Role.MAIN,
            True,
            "the only performer of {!r} without triggers: it runs on every"
            " change".format(appliance),
        )
    if performer is main:
        return Proposal(
            performer,
            Role.MAIN,
            False,
            "the most commands of the {} performers of {!r} without"
            " triggers".format(len(bare), appliance),
        )
    return Proposal(
        performer,
        Role.ACTION,
        False,
        "besides main {!r}, run by {}".format(
            main.name, _schedules(configuration.schedules_for(performer.name))
        ),
    )


def _schedules(schedules: List[Schedule]) -> str:
    """
    The schedules running a performer, with the state of the state
    schedules.

    >>> from home.configuration.resource import Source
    >>> s = Schedule("join", "state.entering.delay", [], ["p"],
    ...              {"when appliance state became": "Fade In"}, Source("a.yaml", 1))
    >>> _schedules([s])
    "'join' (state.entering.delay, Fade In)"
    >>> _schedules([])
    'no schedule'
    """
    if not schedules:
        return "no schedule"
    described = []
    for schedule in schedules:
        details = [schedule.type] + [
            str(schedule.fields[f])
            for f in STATE_FIELDS
            if f in schedule.fields
        ]
        described.append("{!r} ({})".format(schedule.name, ", ".join(details)))
    return ", ".join(described)


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    propose_parser = subparsers.add_parser(
        "propose",
        parents=[options],
        help="propose a role for each performer without one",
        description=__doc__.strip().split("\n\n")[0],
    )
    propose_parser.add_argument("kind", metavar="KIND", choices=("roles",))
    propose_parser.add_argument(
        "--appliance",
        metavar="NAME",
        help="only the performers of this appliance",
    )
    propose_parser.add_argument(
        "--write", action="store_true", help="write the sure ones"
    )
    propose_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="with --write, show what would change, write nothing",
    )
    propose_parser.set_defaults(run=run_propose)

    set_parser = subparsers.add_parser(
        "set",
        parents=[options],
        help="write a performer's role",
        description="Write a performer's role: input, main or action.",
    )
    set_parser.add_argument("kind", metavar="KIND", choices=("role",))
    set_parser.add_argument("performer", metavar="PERFORMER")
    set_parser.add_argument(
        "role", metavar="ROLE", choices=[role.value for role in Role]
    )
    set_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what would change, write nothing",
    )
    set_parser.set_defaults(run=run_set)


def run_propose(
    arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    header, configuration, root = found
    if (
        arguments.appliance is not None
        and configuration.appliance(arguments.appliance) is None
    ):
        stderr.write(
            "error: appliance {!r} not found\n".format(arguments.appliance)
        )
        return 1
    proposals = [
        p
        for p in propose(configuration)
        if arguments.appliance in (None, p.performer.for_appliance)
    ]
    if not arguments.write:
        stdout.write(header + "\n")
        if proposals:
            stdout.write(
                output.table(COLUMNS, [p.row() for p in proposals]) + "\n"
            )
        stdout.write(_summary(proposals))
        return 0
    sure = {p.performer.name: p.role.value for p in proposals if p.sure}
    return _land(configuration, root, sure, arguments.dry_run, stdout, stderr)


def _summary(proposals: List[Proposal]) -> str:
    """
    How many proposals there are, and how many to check.

    >>> _summary([])
    'source: every performer has a role\\n'
    >>> from home.configuration.resource import Source
    >>> p = Performer("b", "luce", [], ["t"], [], Source("a.yaml", 3), None)
    >>> _summary([Proposal(p, Role.INPUT, True, ""), Proposal(p, Role.INPUT, False, "")])
    'source: 2 performers without a role, 1 to check\\n'
    """
    if not proposals:
        return "source: every performer has a role\n"
    checked = len([p for p in proposals if not p.sure])
    return "source: {} without a role, {} to check\n".format(
        target.count(len(proposals), "performer"), checked
    )


def run_set(
    arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    _, configuration, root = found
    if configuration.performer(arguments.performer) is None:
        stderr.write(
            "error: performer {!r} not found\n".format(arguments.performer)
        )
        return 1
    return _land(
        configuration,
        root,
        {arguments.performer: arguments.role},
        arguments.dry_run,
        stdout,
        stderr,
    )


def _land(
    configuration: Configuration,
    root: Any,
    roles: Dict[str, str],
    dry_run: bool,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    """Write the roles, by performer name, through the landing."""
    try:
        changes = Changes.setting(root, "performer", "role", roles)
    except WriteError as error:
        stderr.write("error: {}\n".format(error))
        return 1
    return landing.land(changes, configuration, root, dry_run, stdout, stderr)
