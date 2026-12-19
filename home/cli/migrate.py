# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
``homectl migrate --to DIR``: write a configuration in the legacy layout as
resources (:mod:`home.configuration.migration`), in a new directory.

It copies ``addresses.yaml``, ``secrets.yaml`` and ``contracts.lock.yaml``,
then reads the new directory back: the migration succeeded when it has the
configuration's revision and no new problem. It lists the files of the old
directory it left behind, for you to move.
"""

import argparse
import shutil
from pathlib import Path
from typing import Any, List, TextIO

from home.cli import target
from home.configuration import load
from home.configuration.loader import NOT_RESOURCES, LegacyLayout
from home.configuration.migration import (
    LEGACY_DIRECTORIES,
    SCHEDULES_DIRECTORY,
    Migration,
    MigrationError,
)

#: what the migration rewrites
LEGACY = (LegacyLayout.APPLIANCES_FILE_NAME, SCHEDULES_DIRECTORY) + tuple(
    LEGACY_DIRECTORIES.values()
)


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "migrate",
        parents=[options],
        help="write a legacy configuration as resources",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument(
        "--to",
        metavar="DIR",
        required=True,
        type=Path,
        help="the new directory: missing or empty",
    )
    parser.set_defaults(run=run)


def _migrated(path: Path) -> bool:
    """Whether the migration rewrites or copies a file (relative to root)."""
    if path.parts[0] in NOT_RESOURCES + (LegacyLayout.APPLIANCES_FILE_NAME,):
        return True
    return path.parts[0] in LEGACY and path.suffix == ".yaml"


def left_behind(root: Path) -> List[str]:
    """The files of root that aren't migrated or copied."""
    return sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and not _migrated(path.relative_to(root))
    )


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    _, configuration, root = found
    new: Path = arguments.to
    if not LegacyLayout.is_used_by(root):
        stderr.write("error: {} isn't in the legacy layout\n".format(root))
        return 1
    if new.exists() and any(new.iterdir()):
        stderr.write("error: {} isn't empty\n".format(new))
        return 1
    try:
        files = Migration(configuration, root).files()
    except MigrationError as error:
        stderr.write("error: {}\n".format(error))
        return 1
    for name, text in files.items():
        path = new / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for name in NOT_RESOURCES:
        if (root / name).exists():
            shutil.copy2(root / name, new / name)

    migrated = load(new)
    problems = [
        p for p in migrated.problems if p not in configuration.problems
    ]
    shared = [f for f in files if f.startswith("shared/")]
    stdout.write(
        "{}: {} for the appliances, {} shared\n".format(
            new,
            target.count(len(files) - len(shared), "file"),
            target.count(len(shared), "file"),
        )
    )
    for problem in problems:
        stdout.write("problem: {}\n".format(problem))
    same = migrated.revision == configuration.revision
    stdout.write(
        "revision {} {}\n".format(
            configuration.revision[:12],
            "unchanged" if same else "changed to " + migrated.revision[:12],
        )
    )
    others = left_behind(root)
    if others:
        stdout.write("not migrated, move them yourself:\n")
        stdout.writelines("  {}\n".format(o) for o in others)
    return 0 if same and not problems else 1
