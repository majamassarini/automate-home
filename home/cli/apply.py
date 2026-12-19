# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
``homectl apply -f FILE``: create or update resources in the configuration's
files, by kind and name (:mod:`home.configuration.writer`).

A resource that exists is rewritten where it is, only in the fields that
changed; a new one goes to ``--into FILE``, or next to what it is for.
Nothing is written unless the result has no error that the configuration
didn't have already: the whole configuration is checked, as ``homectl
validate`` checks it, before any file changes. ``--dry-run`` shows the
changes, file by file, and writes nothing.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Optional, TextIO

from home.cli import landing, target
from home.configuration.loader import NOT_RESOURCES
from home.configuration.writer import Changes, WriteError


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "apply",
        parents=[options],
        help="create or update resources in the configuration's files",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument(
        "-f",
        "--filename",
        metavar="FILE",
        required=True,
        help="the resources, as YAML; - reads the standard input",
    )
    parser.add_argument(
        "--into",
        metavar="FILE",
        help="the file, in the configuration, new resources go to",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what would change, write nothing",
    )
    parser.set_defaults(run=run)


def _given(filename: str) -> str:
    if filename == "-":
        return sys.stdin.read()
    return Path(filename).read_text(encoding="utf-8")


def _into(root: Path, into: Optional[str], stderr: TextIO) -> Optional[str]:
    """--into, relative to root, or "" if not given; None if it's wrong."""
    if not into:
        return ""
    path = Path(into)
    if path.is_absolute():
        try:
            path = path.resolve().relative_to(root.resolve())
        except ValueError:
            stderr.write("error: --into {} isn't in {}\n".format(into, root))
            return None
    if path.suffix != ".yaml" or path.as_posix() in NOT_RESOURCES:
        stderr.write("error: --into needs a resource file: *.yaml\n")
        return None
    return path.as_posix()


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    _, configuration, root = found
    into = _into(root, arguments.into, stderr)
    if into is None:
        return 1
    try:
        changes = Changes.of(root, _given(arguments.filename), into or None)
    except (OSError, WriteError) as error:
        stderr.write("error: {}\n".format(error))
        return 1
    return landing.land(
        changes, configuration, root, arguments.dry_run, stdout, stderr
    )
