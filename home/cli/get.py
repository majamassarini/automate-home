# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
``homectl get KIND [NAME]``: list the resources of a kind, or show one.

Every output starts with its target: the first line of a table, a comment
before a YAML stream. JSON and names have no room for it, and write it to
the standard error.
"""

import argparse
import os
from pathlib import Path
from typing import Any, List, TextIO

from home.cli import kinds, output, target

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

    if issubclass(kind_class, kinds._Resources):
        try:
            root = target.directory(
                arguments.config, arguments.ini, os.environ, Path.cwd()
            )
            configuration = target.load(root)
        except target.TargetError as error:
            stderr.write("error: {}\n".format(error))
            return 1
        header = target.configuration_header(root, configuration)
        if configuration.problems:
            stderr.write(
                "warning: the configuration has {}, the first is {}\n".format(
                    _count(len(configuration.problems), "problem"),
                    configuration.problems[0],
                )
            )
        kind: kinds.Kind = kind_class(configuration)  # type: ignore[call-arg]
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
    stdout.write(_render(arguments.output, header, kind, items, stderr))
    return 0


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


def _count(number: int, noun: str) -> str:
    """
    >>> _count(1, "problem"), _count(19, "problem")
    ('1 problem', '19 problems')
    """
    return "{} {}{}".format(number, noun, "" if number == 1 else "s")
