# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl get KIND [NAME]``: list the resources of a kind, or show one.

``homectl get appliance NAME --related`` shows the appliance and every
resource around it, as one YAML stream (or JSON, or names).

Every output starts with its target: the first line of a table, a comment
before a YAML stream. JSON and names have no room for it, and write it to
the standard error.

An empty list isn't an error: it exits with 0, and says so on the standard
error (``no appliances found with --collection 'Terrazzo'``). A table has
then nothing but its target; YAML, JSON and names are empty.
"""

import argparse
from typing import Any, List, TextIO

from home.cli import kinds, live, output, target
from home.configuration.wiring import Around

FORMATS = ("table", "yaml", "json", "names")


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "get",
        parents=[options],
        help="list the resources of a kind, or show one",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument(
        "kind",
        metavar="KIND",
        help=", ".join(kind.PLURAL for kind in kinds.KINDS),
    )
    parser.add_argument("name", metavar="NAME", nargs="?")
    parser.add_argument("-o", "--output", choices=FORMATS, default="table")
    parser.add_argument(
        "--appliance", help="only what is around this appliance"
    )
    parser.add_argument(
        "--collection",
        help="only what is around the appliances of this collection",
    )
    parser.add_argument("--type", help="only this type and the types under it")
    parser.add_argument(
        "--related",
        action="store_true",
        help="with an appliance's name: the appliance and every resource"
        " around it (its performers, their groups, the schedules sending to"
        " them or that they start), as yaml, json or names",
    )
    live.add_options(parser)
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    kind_class = kinds.kind_named(arguments.kind)
    if kind_class is None:
        stderr.write(
            "error: unknown kind {!r}, choose one of: {}\n".format(
                arguments.kind,
                ", ".join(kind.PLURAL for kind in kinds.KINDS),
            )
        )
        return 1
    filters = kinds.Filters(
        appliance=arguments.appliance,
        collection=arguments.collection,
        type=arguments.type,
    )
    unsupported = filters.given() - kind_class.FILTERS
    if unsupported:
        stderr.write(
            "error: {} can't be filtered by {}\n".format(
                kind_class.PLURAL,
                ", ".join("--" + name for name in sorted(unsupported)),
            )
        )
        return 1

    if arguments.related and (
        kind_class is not kinds.Appliances
        or arguments.name is None
        or arguments.output == "table"
    ):
        stderr.write(
            "error: --related needs one appliance and another output than"
            " table, e.g. homectl get appliance NAME --related -o yaml\n"
        )
        return 1

    if issubclass(kind_class, kinds._Resources):
        read = live.resources(arguments, stderr)
        if read is None:
            return 1
        header, configuration = read
        kind: kinds.Kind = kind_class(configuration)  # type: ignore[call-arg]
    elif arguments.live:
        stderr.write(live.not_live(kind_class.PLURAL))
        return 1
    else:
        header = target.automate_home_header()
        kind = kind_class()

    items = kind.items(filters)
    if arguments.name is not None:
        items = [item for item in items if kind.name(item) == arguments.name]
        if not items:
            stderr.write(
                "error: {} {!r} not found\n".format(kind.NAME, arguments.name)
            )
            return 1
        if arguments.related:
            items = Around.of(configuration, arguments.name).resources()
            if arguments.output == "names":
                stderr.write(header + "\n")
                stdout.write(
                    "".join("{}/{}\n".format(i.KIND, i.name) for i in items)
                )
                return 0
    if not items and arguments.output == "table":
        stdout.write(header + "\n")
    else:
        stdout.write(_render(arguments.output, header, kind, items, stderr))
    if not items:
        stderr.write(_nothing_found(kind, filters))
    return 0


def _nothing_found(kind: kinds.Kind, filters: kinds.Filters) -> str:
    if filters.given():
        return "no {} found with {}\n".format(kind.PLURAL, filters.text())
    return "no {} found\n".format(kind.PLURAL)


def _render(
    form: str,
    header: str,
    kind: kinds.Kind,
    items: List[Any],
    stderr: TextIO,
) -> str:
    if form == "table":
        rows = [kind.row(item) for item in items]
        return "{}\n{}\n".format(header, output.table(kind.COLUMNS, rows))
    if form == "yaml":
        documents = [
            (kind.source(item), kind.document(item)) for item in items
        ]
        return "# {}\n{}".format(header, output.yaml_documents(documents))
    stderr.write(header + "\n")
    if form == "json":
        return (
            output.json_documents([kind.document(item) for item in items])
            + "\n"
        )
    return "".join(kind.name(item) + "\n" for item in items)
