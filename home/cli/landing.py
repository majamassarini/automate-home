# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
How ``homectl apply``, ``delete`` and ``edit`` land their changes in the
configuration's files: all or nothing.

The configuration is checked, as ``homectl validate`` checks it, in a copy
with the files changed. Nothing is written if it has an error it didn't
have already; a warning it didn't have is shown, and the change written. Then each file is written to a temporary file renamed over
it, or removed when no resource is left in it, and the landing report
says which files changed and the revision before and after.
"""

import dataclasses
import difflib
import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, TextIO, Tuple

from home.cli import checks, target
from home.configuration import Configuration, load
from home.configuration.loader import NOT_RESOURCES
from home.configuration.writer import Change, Changes

#: what a change can do to a resource, in the order the report counts it
ACTIONS = ("changed", "added", "deleted")


def _key(finding: checks.Finding) -> Tuple[str, str, str]:
    """
    What a finding says, wherever it is: lines move when files change. The
    home that can't be built is one finding, whatever stops it first, and
    a plugin that can't be imported is one, however many performers it
    leaves unbuilt.

    >>> from home.configuration.resource import Source
    >>> def plugin(count):
    ...     return checks.Finding(Source("a.yaml", 1), checks.Level.ERROR,
    ...         "plugin", "can't import knx_plugin (No module named 'x'): the"
    ...         " triggers and commands of {} performers aren't built".format(count))
    >>> _key(plugin(230)) == _key(plugin(229))
    True
    """
    if finding.check == "build":
        return (finding.level.value, finding.check, "")
    if finding.check == "plugin":
        return (
            finding.level.value,
            finding.check,
            finding.message.split(":")[0],
        )
    return (finding.level.value, finding.check, finding.message)


def new_findings(
    configuration: Configuration, root: Path, files: Dict[str, Optional[str]]
) -> List[checks.Finding]:
    """
    The errors and warnings the configuration in root would have, with
    files written (or removed, for None), that it hasn't today. It is
    checked in a copy of its YAML files.
    """
    before = {_key(f) for f in checks.run(checks.Checked(configuration, root))}
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory)
        for path in root.rglob("*.yaml"):
            relative = path.relative_to(root)
            (copy / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy / relative)
        for name, text in files.items():
            if text is None:
                (copy / name).unlink()
                continue
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / name).write_text(text, encoding="utf-8")
        after = [
            dataclasses.replace(
                f, message=f.message.replace(str(copy), str(root))
            )
            for f in checks.run(checks.Checked(load(copy), copy))
        ]
    return [f for f in after if _key(f) not in before]


def report(
    changed: List[Change], files: Dict[str, Optional[str]], dry_run: bool
) -> str:
    """
    One line per file: written, or removed when no resource is left.

    >>> from home.configuration.writer import Change
    >>> changed = [Change("appliance", "a", "x.yaml", "changed", None),
    ...            Change("performer", "b", "x.yaml", "added", None),
    ...            Change("group", "c", "y.yaml", "deleted", None)]
    >>> print(report(changed, {"x.yaml": "...", "y.yaml": None}, False), end="")
    source: wrote x.yaml (1 changed, 1 added)
    source: removed y.yaml (1 deleted)
    >>> print(report(changed, {"y.yaml": None}, True), end="")
    source: would remove y.yaml (1 deleted)
    """
    lines = []
    for path in sorted(files):
        verb = "wrote" if files[path] is not None else "removed"
        if dry_run:
            verb = "would " + {"wrote": "write", "removed": "remove"}[verb]
        actions = [c.action for c in changed if c.path == path]
        counts = ", ".join(
            "{} {}".format(actions.count(a), a)
            for a in ACTIONS
            if a in actions
        )
        lines.append("source: {} {} ({})\n".format(verb, path, counts))
    return "".join(lines)


def diff(root: Path, files: Dict[str, Optional[str]]) -> str:
    """The changes, as a unified diff, file by file."""
    lines: List[str] = []
    for name, text in sorted(files.items()):
        path = root / name
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        lines += difflib.unified_diff(
            old.splitlines(keepends=True),
            (text or "").splitlines(keepends=True),
            "a/" + name if path.exists() else "/dev/null",
            "b/" + name if text is not None else "/dev/null",
        )
    return "".join(lines)


def into(root: Path, given: Optional[str], stderr: TextIO) -> Optional[str]:
    """--into, relative to root, or "" if not given; None if it's wrong."""
    if not given:
        return ""
    path = Path(given)
    if path.is_absolute():
        try:
            path = path.resolve().relative_to(root.resolve())
        except ValueError:
            stderr.write("error: --into {} isn't in {}\n".format(given, root))
            return None
    if path.suffix != ".yaml" or path.as_posix() in NOT_RESOURCES:
        stderr.write("error: --into needs a resource file: *.yaml\n")
        return None
    return path.as_posix()


def land(
    changes: Changes,
    configuration: Configuration,
    root: Path,
    dry_run: bool,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    """
    Check the changes and write them, or, with dry_run, show them; return
    the exit status: 1 when they add an error, and nothing is written.

    :param changes: the changes, against the files of root
    :param configuration: the configuration in root, as loaded before
    """
    files = changes.files()
    if not files:
        stdout.write("source: nothing to change\n")
        return 0
    found = new_findings(configuration, root, files)
    errors = [f for f in found if f.level is checks.Level.ERROR]
    warnings = [f for f in found if f.level is checks.Level.WARNING]
    if dry_run:
        stdout.write(diff(root, files))
        stdout.write(report(changes.changed, files, True))
    if errors:
        stderr.write(
            "error: the change adds {}, nothing was written:\n".format(
                target.count(len(errors), "error")
            )
        )
        stderr.writelines("  {}\n".format(e) for e in errors)
        return 1
    if warnings:
        stderr.write(
            "warning: the change adds {}:\n".format(
                target.count(len(warnings), "warning")
            )
        )
        stderr.writelines("  {}\n".format(w) for w in warnings)
    if dry_run:
        return 0
    changes.write()
    stdout.write(report(changes.changed, files, False))
    stdout.write(
        "source: revision {} -> {}\n".format(
            configuration.revision[:12], load(root).revision[:12]
        )
    )
    return 0
