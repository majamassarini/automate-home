# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Add a name to a resource's list, or take it out, where the resource is
written and in the list's own style:

- ``homectl join|leave PERFORMER GROUP``: the performer's ``in groups``;
- ``homectl publish|unpublish SCHEDULE GROUP``: the schedule's ``for
  groups``, the groups it sends to;
- ``homectl target|untarget SCHEDULE PERFORMER``: the schedule's ``for
  performers``, the performers it sends to directly.

The name added must exist, as a group or a performer. Like ``homectl
apply``, nothing is written if the result has an error the configuration
didn't have already, and ``--dry-run`` shows the change.
"""

import argparse
from typing import Any, List, Optional, TextIO

from home.cli import landing, target
from home.configuration import Configuration
from home.configuration.writer import Changes, WriteError


class ListCommand(object):
    """Adds a name to one list field of a kind of resource, or takes it
    out."""

    VERB = ""
    HELP = ""
    #: the resource changed, and the kind of the name in its list
    KIND = ""
    MEMBER = ""
    FIELD = ""
    ADDS = True

    def add_parser(
        self, subparsers: Any, options: argparse.ArgumentParser
    ) -> None:
        parser = subparsers.add_parser(
            self.VERB, parents=[options], help=self.HELP, description=self.HELP
        )
        parser.add_argument("name", metavar=self.KIND.upper())
        parser.add_argument("member", metavar=self.MEMBER.upper())
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="show what would change, write nothing",
        )
        parser.set_defaults(run=self.run)

    def names(
        self, configuration: Configuration, name: str
    ) -> Optional[List[str]]:
        """The list, or None when there's no such resource."""
        found = getattr(configuration, self.KIND)(name)
        if found is None:
            return None
        return list(getattr(found, self.FIELD.replace(" ", "_")))

    def run(
        self, arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
    ) -> int:
        found = target.load_root(arguments, stderr)
        if found is None:
            return 1
        _, configuration, root = found
        name, member = arguments.name, arguments.member
        names = self.names(configuration, name)
        if names is None:
            stderr.write("error: {} {!r} not found\n".format(self.KIND, name))
            return 1
        try:
            if self.ADDS:
                if getattr(configuration, self.MEMBER)(member) is None:
                    stderr.write(
                        "error: {} {!r} not found\n".format(
                            self.MEMBER, member
                        )
                    )
                    return 1
                if member in names:
                    stdout.write("source: nothing to change\n")
                    return 0
                changes = Changes.extending(
                    root, self.KIND, name, self.FIELD, member
                )
            else:
                if member not in names:
                    stderr.write(
                        "error: {!r} isn't in the {!r} of {} {!r}\n".format(
                            member, self.FIELD, self.KIND, name
                        )
                    )
                    return 1
                kept = [n for n in names if n != member]
                changes = Changes.deleting(
                    root, [], {(self.KIND, name): {self.FIELD: kept}}
                )
                self.warn(configuration, name, kept, stderr)
        except WriteError as error:
            stderr.write("error: {}\n".format(error))
            return 1
        return landing.land(
            changes, configuration, root, arguments.dry_run, stdout, stderr
        )

    def warn(
        self,
        configuration: Configuration,
        name: str,
        kept: List[str],
        stderr: TextIO,
    ) -> None:
        """Warn about what the list left means, once taken out."""


class _ScheduleTargets(ListCommand):
    KIND = "schedule"

    def warn(
        self,
        configuration: Configuration,
        name: str,
        kept: List[str],
        stderr: TextIO,
    ) -> None:
        schedule = configuration.schedule(name)
        others = (
            schedule.for_performers
            if self.FIELD == "for groups"
            else schedule.for_groups
        )
        if not kept and not others:
            stderr.write(
                "warning: schedule {!r} sends to nobody now\n".format(name)
            )


class Join(ListCommand):
    VERB, HELP = "join", "add a performer to a group"
    KIND, MEMBER, FIELD, ADDS = "performer", "group", "in groups", True


class Leave(ListCommand):
    VERB, HELP = "leave", "take a performer out of a group"
    KIND, MEMBER, FIELD, ADDS = "performer", "group", "in groups", False


class Publish(_ScheduleTargets):
    VERB, HELP = "publish", "make a schedule send to a group"
    MEMBER, FIELD, ADDS = "group", "for groups", True


class Unpublish(_ScheduleTargets):
    VERB, HELP = "unpublish", "stop a schedule sending to a group"
    MEMBER, FIELD, ADDS = "group", "for groups", False


class Target(_ScheduleTargets):
    VERB, HELP = "target", "make a schedule send to a performer directly"
    MEMBER, FIELD, ADDS = "performer", "for performers", True


class Untarget(_ScheduleTargets):
    VERB, HELP = "untarget", "stop a schedule sending to a performer"
    MEMBER, FIELD, ADDS = "performer", "for performers", False


COMMANDS = (Join(), Leave(), Publish(), Unpublish(), Target(), Untarget())


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    for command in COMMANDS:
        command.add_parser(subparsers, options)
