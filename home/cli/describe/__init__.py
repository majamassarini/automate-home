# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl describe KIND NAME``: one thing and everything that works with
it, with the file and the line of each piece.

- ``appliance``: what it does with the events the configuration sends
  it, state by state, and who sends them;
- ``performer``: its triggers and commands, the events schedules send it,
  and the schedules it starts;
- ``group``: its performers, and the events schedules send them;
- ``schedule``: what it sends, to which appliances, and who starts it;
- ``type``: an appliance type's states, the events each reacts to, its
  properties and its changes of state;
- ``event``: its values, and what every appliance type does with it.

``type`` and ``event`` come from automate-home and need no
configuration.
"""

import argparse
from typing import Any, Dict, TextIO, Tuple, Type

from home.cli import kinds, live, output, target
from home.cli.describe.appliance import Appliances
from home.cli.describe.automate_home import Events, Types
from home.cli.describe.common import (
    AutomateHomeDescriber,
    ConfigurationDescriber,
    Describer,
)
from home.cli.describe.resources import Groups, Performers, Schedules

FORMATS = ("text", "yaml", "json")
DESCRIBERS: Tuple[Type[Describer], ...] = (
    Appliances,
    Performers,
    Groups,
    Schedules,
    Types,
    Events,
)


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "describe",
        parents=[options],
        help="one thing and everything that works with it",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument(
        "kind",
        metavar="KIND",
        help=", ".join(describer.KIND for describer in DESCRIBERS),
    )
    parser.add_argument("name", metavar="NAME")
    parser.add_argument("-o", "--output", choices=FORMATS, default="text")
    live.add_options(parser)
    parser.set_defaults(run=run)


def describer_for(word: str) -> Any:
    """
    The describer of a kind, by its singular or plural name.

    >>> describer_for("performers") is describer_for("performer") is Performers
    True
    >>> print(describer_for("lights"))
    None
    """
    kind = kinds.kind_named(word)
    for describer in DESCRIBERS:
        if kind is not None and describer.KIND == kind.NAME:
            return describer
    return None


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    describer_class = describer_for(arguments.kind)
    if describer_class is None:
        stderr.write(
            "error: can't describe {!r}, choose one of: {}\n".format(
                arguments.kind,
                ", ".join(describer.KIND for describer in DESCRIBERS),
            )
        )
        return 1
    describer: Describer
    if issubclass(describer_class, ConfigurationDescriber):
        read = live.resources(arguments, stderr)
        if read is None:
            return 1
        header, configuration = read
        describer = describer_class(configuration)
    elif arguments.live:
        stderr.write(live.not_live(describer_class.KIND + "s"))
        return 1
    else:
        assert issubclass(describer_class, AutomateHomeDescriber)
        header = target.automate_home_header()
        describer = describer_class()
    description = describer.describe(arguments.name)
    if description is None:
        stderr.write(
            "error: {} {!r} not found\n".format(describer.KIND, arguments.name)
        )
        return 1
    stdout.write(
        _render(arguments.output, header, describer, description, stderr)
    )
    return 0


def _render(
    form: str,
    header: str,
    describer: Describer,
    description: Dict[str, Any],
    stderr: TextIO,
) -> str:
    if form == "yaml":
        return "# {}\n{}".format(
            header,
            output.yaml_documents([(description.get("source"), description)]),
        )
    if form == "json":
        stderr.write(header + "\n")
        return output.json_documents([description]) + "\n"
    return "{}\n{}".format(header, describer.text(description))
