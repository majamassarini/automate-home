# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl delete KIND NAME``: delete a resource from the configuration's
files.

The resource goes with the comments right above it, and its file goes
when no resource is left in it. A resource that something else refers to
isn't deleted: ``--cascade`` lists what deleting it would also do (delete
what needs it, take its name out of the lists naming it, delete the
schedules left sending to nobody) and asks before doing it; ``--yes``
doesn't ask. Like ``homectl apply``, nothing is written if the result has
an error the configuration didn't have already, and ``--dry-run`` shows
the changes and writes nothing.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, TextIO

from home.cli import landing, target
from home.configuration import Configuration
from home.configuration.references import Cascade, references_to
from home.configuration.resource import Appliance, Group, Performer, Schedule
from home.configuration.writer import Changes, WriteError

KINDS = (Appliance.KIND, Performer.KIND, Group.KIND, Schedule.KIND)


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "delete",
        parents=[options],
        help="delete a resource from the configuration's files",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument("kind", metavar="KIND", choices=KINDS)
    parser.add_argument("name", metavar="NAME")
    deletion_options(parser)
    parser.set_defaults(run=run)


def deletion_options(parser: argparse.ArgumentParser) -> None:
    """--cascade, --yes and --dry-run."""
    parser.add_argument(
        "--cascade",
        action="store_true",
        help="also delete what needs it and take it out of the lists naming it",
    )
    parser.add_argument(
        "--yes", action="store_true", help="don't ask before a cascade"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what would change, write nothing",
    )


def _confirmed(stdout: TextIO, stderr: TextIO) -> bool:
    if not sys.stdin.isatty():
        stderr.write("error: confirm with --yes, or run it in a terminal\n")
        return False
    stdout.write("Delete them? [y/N] ")
    stdout.flush()
    return sys.stdin.readline().strip().lower() in ("y", "yes")


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    _, configuration, root = found
    kind, name = arguments.kind, arguments.name
    if getattr(configuration, kind)(name) is None:
        stderr.write("error: {} {!r} not found\n".format(kind, name))
        return 1
    return delete(configuration, root, kind, name, arguments, stdout, stderr)


def delete(
    configuration: Configuration,
    root: Path,
    kind: str,
    name: str,
    arguments: argparse.Namespace,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    """
    Delete the resource kind name, which exists.

    :param arguments: the options of :func:`deletion_options`
    """
    references = references_to(configuration, kind, name)
    if references and not arguments.cascade:
        stderr.write(
            "error: {} {!r} is referred to, nothing was deleted:\n".format(
                kind, name
            )
        )
        stderr.writelines("  {}\n".format(r) for r in references)
        stderr.write(
            "--cascade deletes what needs it and takes it out of the lists\n"
        )
        return 1
    cascade = Cascade.of(configuration, kind, name)
    if references:
        stdout.write("deleting {} {!r} also does:\n".format(kind, name))
        stdout.writelines("  {}\n".format(line) for line in cascade.describe())
        if not (arguments.dry_run or arguments.yes):
            if not _confirmed(stdout, stderr):
                stderr.write("nothing was deleted\n")
                return 1

    try:
        changes = Changes.deleting(root, cascade.deleted, cascade.trimmed)
    except (OSError, WriteError) as error:
        stderr.write("error: {}\n".format(error))
        return 1
    return landing.land(
        changes, configuration, root, arguments.dry_run, stdout, stderr
    )
