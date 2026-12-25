# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl edit appliance NAME``: change an appliance and the resources
around it in an editor.

The editor (``$VISUAL``, else ``$EDITOR``, else ``vi``) opens what
``homectl get appliance NAME --related -o yaml`` shows. Once it's saved
and closed, what changed is written as ``homectl apply`` writes it: only
the fields that changed, where they are, and new resources next to what
they are for. Nothing is written if the result has an error the
configuration didn't have already; the edited text is then kept in a file,
to fix and give to ``homectl apply -f``. Taking a resource out of the text
doesn't delete it: ``homectl delete`` does.
"""

import argparse
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from typing import Any, List, Set, TextIO, Tuple

from home.cli import kinds, landing, output, target
from home.configuration import Configuration
from home.configuration.wiring import Around
from home.configuration.writer import Changes, WriteError, items

#: the lines opening the text to edit, taken out before it is written
INSTRUCTIONS = (
    "# Change the resources below, then save and close the editor. Only\n"
    "# what changes is written; a new resource goes next to what it is for.\n"
    "# Taking a resource out doesn't delete it: homectl delete does.\n"
    "# Leaving the text as it is changes nothing.\n"
)


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "edit",
        parents=[options],
        help="change an appliance and the resources around it in an editor",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument("kind", metavar="KIND", choices=("appliance",))
    parser.add_argument("name", metavar="NAME")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what would change, write nothing",
    )
    parser.set_defaults(run=run)


def view(configuration: Configuration, header: str, name: str) -> str:
    """The text to edit: the appliance and the resources around it."""
    kind = kinds.Appliances(configuration)
    resources = Around.of(configuration, name).resources()
    documents = [(kind.source(r), kind.document(r)) for r in resources]
    return "{}# {}\n{}".format(
        INSTRUCTIONS, header, output.yaml_documents(documents)
    )


def _keys(text: str) -> Set[Tuple[str, str]]:
    return {(item.kind, item.name) for item in items(text, "edited")}


def _editor() -> List[str]:
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "vi"
    return shlex.split(editor)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    header, configuration, root = found
    if configuration.appliance(arguments.name) is None:
        stderr.write(
            "error: appliance {!r} not found\n".format(arguments.name)
        )
        return 1

    original = view(configuration, header, arguments.name)
    handle, name = tempfile.mkstemp(prefix="homectl-edit-", suffix=".yaml")
    path = Path(name)
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(original)
    try:
        finished = subprocess.run(_editor() + [str(path)])
    except OSError as error:
        path.unlink()
        stderr.write("error: can't start the editor: {}\n".format(error))
        return 1
    if finished.returncode != 0:
        path.unlink()
        stderr.write(
            "error: the editor exited with {}, nothing was written\n".format(
                finished.returncode
            )
        )
        return 1
    edited = path.read_text(encoding="utf-8")
    if edited == original:
        path.unlink()
        stdout.write("source: nothing to change\n")
        return 0

    status = _land(
        configuration, root, original, edited, arguments, stdout, stderr
    )
    if status == 0:
        path.unlink()
    else:
        stderr.write(
            "the edited text is in {}: fix it, then homectl apply -f"
            " {}\n".format(path, shlex.quote(str(path)))
        )
    return status


def _land(
    configuration: Configuration,
    root: Path,
    original: str,
    edited: str,
    arguments: argparse.Namespace,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    given = edited.replace(INSTRUCTIONS, "", 1)
    try:
        for kind, name in sorted(_keys(original) - _keys(given)):
            stderr.write(
                "warning: {} {!r} was taken out of the text, it isn't deleted:"
                " homectl delete {} {} does\n".format(
                    kind, name, kind, shlex.quote(name)
                )
            )
        changes = Changes.of(root, given, None)
    except WriteError as error:
        stderr.write("error: {}\n".format(error))
        return 1
    return landing.land(
        changes, configuration, root, arguments.dry_run, stdout, stderr
    )
