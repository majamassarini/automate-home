# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
``homectl``: read an automate-home configuration and the appliance types
and events it uses.

One module per command, each with an ``add_parser`` adding its
sub-command and the function running it.
"""

import argparse
import sys
from typing import List, Optional, TextIO

from home.cli import get

COMMANDS = (get,)


def parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="homectl",
        description=__doc__.strip().split("\n\n")[0],
    )
    parser.add_argument(
        "--config",
        metavar="DIR",
        help="the configuration directory (default: $HOMECTL_CONFIG, the"
        " project_dir of configuration.ini, the current directory)",
    )
    parser.add_argument(
        "--ini",
        metavar="FILE",
        help="the configuration.ini whose project_dir to read"
        " (default: ./configuration.ini)",
    )
    subparsers = parser.add_subparsers(
        dest="command", metavar="COMMAND", required=True
    )
    for command in COMMANDS:
        command.add_parser(subparsers)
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
