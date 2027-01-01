# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl``: read an automate-home configuration and the appliance types
and events it uses.

One module per command, each with an ``add_parser`` adding its
sub-command, with the options every command takes, and the function
running it.
"""

import argparse
import sys
from typing import List, Optional, TextIO

from home.cli import (
    add,
    apply,
    contract,
    create,
    delete,
    describe,
    diff,
    edit,
    events,
    explain,
    get,
    graph,
    lint,
    lists,
    roles,
    status,
    validate,
)

COMMANDS = (
    get,
    describe,
    events,
    graph,
    validate,
    lint,
    contract,
    apply,
    delete,
    edit,
    create,
    add,
    lists,
    roles,
    explain,
    status,
    diff,
)


def options(default: Optional[str]) -> argparse.ArgumentParser:
    """
    The options every command takes, before or after its name.

    A command gets them with ``argparse.SUPPRESS`` as default, so an option
    given before the command isn't reset when it's missing after it.

    >>> parser().parse_args(["--config", "a", "get", "types"]).config
    'a'
    >>> parser().parse_args(["get", "types", "--config", "b"]).config
    'b'
    >>> parser().parse_args(["get", "types"]).config is None
    True
    """
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument(
        "--config",
        metavar="DIR",
        default=default,
        help="the configuration directory (default: $HOMECTL_CONFIG, the"
        " project_dir of configuration.ini, the current directory)",
    )
    options.add_argument(
        "--ini",
        metavar="FILE",
        default=default,
        help="the configuration.ini whose project_dir to read"
        " (default: ./configuration.ini)",
    )
    return options


def parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="homectl",
        description=__doc__.strip().split("\n\n")[0],
        parents=[options(None)],
    )
    subparsers = parser.add_subparsers(
        dest="command", metavar="COMMAND", required=True
    )
    for command in COMMANDS:
        command.add_parser(subparsers, options(argparse.SUPPRESS))
    return parser


def main(
    argv: Optional[List[str]] = None,
    stdout: Optional[TextIO] = None,
    stderr: Optional[TextIO] = None,
) -> int:
    """
    Run a command.

    :param argv: the arguments, default the command line's
    :param stdout: where the output goes, default the standard output
    :param stderr: where errors and warnings go, default the standard error
    :return: the exit status
    """
    arguments = parser().parse_args(argv)
    return arguments.run(arguments, stdout or sys.stdout, stderr or sys.stderr)
