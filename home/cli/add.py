# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl add performer APPLIANCE PERFORMER --role ROLE``: give an
appliance a new performer, with its role and without triggers or commands
yet, in the appliance's file.

``homectl remove performer APPLIANCE PERFORMER`` deletes one of the
appliance's performers, as ``homectl delete performer`` does: refused
while something refers to it, unless ``--cascade``.
"""

import argparse
from typing import Any, TextIO

from home.cli import delete, landing, messages, target
from home.configuration.dumper import dump
from home.configuration.resource import Role
from home.configuration.writer import Changes, WriteError


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    add = subparsers.add_parser(
        "add",
        parents=[options],
        help="add a performer, protocol trigger or command",
        description=__doc__.split("\n\n")[0].strip(),
    )
    adding = add.add_subparsers(dest="what", metavar="WHAT", required=True)
    performer = adding.add_parser(
        "performer", parents=[options], help="a new performer"
    )
    performer.add_argument("appliance", metavar="APPLIANCE")
    performer.add_argument("performer", metavar="PERFORMER")
    performer.add_argument(
        "--role",
        required=True,
        choices=[role.value for role in Role],
        help="what the performer is for (homino#91)",
    )
    performer.add_argument(
        "--dry-run", action="store_true", help="show it, write nothing"
    )
    performer.set_defaults(run=run_add_performer)

    remove = subparsers.add_parser(
        "remove",
        parents=[options],
        help="remove a performer, protocol trigger or command",
        description=__doc__.split("\n\n")[1].strip(),
    )
    removing = remove.add_subparsers(
        dest="what", metavar="WHAT", required=True
    )
    performer = removing.add_parser(
        "performer", parents=[options], help="one of its performers"
    )
    performer.add_argument("appliance", metavar="APPLIANCE")
    performer.add_argument("performer", metavar="PERFORMER")
    delete.deletion_options(performer)
    performer.set_defaults(run=run_remove_performer)

    for kind in messages.MESSAGES:
        kind.add_parsers(adding, removing, options)


def run_add_performer(
    arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    _, configuration, root = found
    if configuration.appliance(arguments.appliance) is None:
        stderr.write(
            "error: appliance {!r} not found\n".format(arguments.appliance)
        )
        return 1
    if configuration.performer(arguments.performer) is not None:
        stderr.write(
            "error: performer {!r} exists\n".format(arguments.performer)
        )
        return 1
    document = {
        "kind": "performer",
        "name": arguments.performer,
        "role": arguments.role,
        "for appliance": arguments.appliance,
        "triggers": [],
        "commands": [],
    }
    try:
        changes = Changes.of(root, dump(document), None)
    except WriteError as error:
        stderr.write("error: {}\n".format(error))
        return 1
    return landing.land(
        changes, configuration, root, arguments.dry_run, stdout, stderr
    )


def run_remove_performer(
    arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    _, configuration, root = found
    performer = configuration.performer(arguments.performer)
    if performer is None or performer.for_appliance != arguments.appliance:
        stderr.write(
            "error: appliance {!r} has no performer {!r}\n".format(
                arguments.appliance, arguments.performer
            )
        )
        return 1
    return delete.delete(
        configuration,
        root,
        "performer",
        arguments.performer,
        arguments,
        stdout,
        stderr,
    )
