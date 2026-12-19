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
import difflib
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, TextIO, Tuple

from home.cli import checks, target
from home.configuration import Configuration, load
from home.configuration.loader import NOT_RESOURCES, LegacyLayout
from home.configuration.writer import Change, Changes, WriteError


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


def _key(finding: checks.Finding) -> Tuple[str, str, str]:
    """
    What a finding says, wherever it is: lines move when files change. The
    home that can't be built is one finding, whatever stops it first.
    """
    if finding.check == "build":
        return (finding.level.value, finding.check, "")
    return (finding.level.value, finding.check, finding.message)


def new_errors(
    configuration: Configuration, root: Path, files: Dict[str, str]
) -> List[checks.Finding]:
    """
    The errors the configuration in root would have, with files written,
    that it hasn't today. It is checked in a copy of its YAML files.
    """
    before = {
        _key(f)
        for f in checks.run(checks.Checked(configuration, root))
        if f.level is checks.Level.ERROR
    }
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory)
        for path in root.rglob("*.yaml"):
            relative = path.relative_to(root)
            (copy / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy / relative)
        for name, text in files.items():
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / name).write_text(text, encoding="utf-8")
        after = checks.run(checks.Checked(load(copy), copy))
    return [
        f
        for f in after
        if f.level is checks.Level.ERROR and _key(f) not in before
    ]


def report(changed: List[Change], files: List[str], verb: str) -> str:
    """
    >>> from home.configuration.writer import Change
    >>> print(report([Change("appliance", "a", "x.yaml", "changed", None),
    ...               Change("performer", "b", "x.yaml", "added", None)],
    ...              ["x.yaml"], "wrote"), end="")
    source: wrote x.yaml (1 changed, 1 added)
    """
    lines = []
    for path in files:
        actions = [c.action for c in changed if c.path == path]
        lines.append(
            "source: {} {} ({})".format(
                verb,
                path,
                ", ".join(
                    "{} {}".format(actions.count(a), a)
                    for a in ("changed", "added")
                    if a in actions
                ),
            )
        )
    return "".join(line + "\n" for line in lines)


def diff(root: Path, files: Dict[str, str]) -> str:
    """The changes, as a unified diff, file by file."""
    lines: List[str] = []
    for name, text in files.items():
        path = root / name
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        lines += difflib.unified_diff(
            old.splitlines(keepends=True),
            text.splitlines(keepends=True),
            "a/" + name if path.exists() else "/dev/null",
            "b/" + name,
        )
    return "".join(lines)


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
    if LegacyLayout.is_used_by(root):
        stderr.write(
            "error: {} is in the legacy layout: homectl apply writes"
            " resources only\n".format(root)
        )
        return 1
    into = _into(root, arguments.into, stderr)
    if into is None:
        return 1
    try:
        changes = Changes.of(root, _given(arguments.filename), into or None)
        files = changes.files()
    except (OSError, WriteError) as error:
        stderr.write("error: {}\n".format(error))
        return 1
    if not files:
        stdout.write("source: nothing to change\n")
        return 0

    errors = new_errors(configuration, root, files)
    if arguments.dry_run:
        stdout.write(diff(root, files))
        stdout.write(report(changes.changed, sorted(files), "would write"))
    if errors:
        stderr.write(
            "error: the change adds {}, nothing was written:\n".format(
                target.count(len(errors), "error")
            )
        )
        stderr.writelines("  {}\n".format(e) for e in errors)
        return 1
    if arguments.dry_run:
        return 0

    written = changes.write()
    stdout.write(report(changes.changed, written, "wrote"))
    stdout.write(
        "source: revision {} -> {}\n".format(
            configuration.revision[:12], load(root).revision[:12]
        )
    )
    return 0
