# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl lint --duplication``: where the wiring repeats itself.

It reads the configuration as written; nothing is built. Each finding is
``file:line: message [detector]``, with the repeated items under it. It
is a report: the exit status is 0 whatever it finds. The detectors are in
:mod:`home.cli.duplication`.
"""

import argparse
from typing import Any, Dict, List, TextIO

from home.cli import duplication, output, target

FORMATS = ("text", "yaml", "json")


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "lint",
        parents=[options],
        help="where the wiring repeats itself",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument(
        "--duplication",
        action="store_true",
        help="schedule families, repeated addresses and commands, groups"
        " linking one schedule to one performer, appliances wired the same",
    )
    parser.add_argument(
        "--appliance", metavar="NAME", help="only what is about NAME"
    )
    parser.add_argument("-o", "--output", choices=FORMATS, default="text")
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    if not arguments.duplication:
        stderr.write("error: give --duplication, the only report so far\n")
        return 1
    found = target.read_root(arguments, stderr)
    if found is None:
        return 1
    header, configuration, _ = found
    if (
        arguments.appliance is not None
        and configuration.appliance(arguments.appliance) is None
    ):
        stderr.write(
            "error: appliance {!r} not found\n".format(arguments.appliance)
        )
        return 1
    findings = duplication.run(configuration, arguments.appliance)
    if arguments.output == "yaml":
        stdout.write(
            "# {}\n{}".format(
                header, output.yaml_documents([(None, data(findings))])
            )
        )
    elif arguments.output == "json":
        stderr.write(header + "\n")
        stdout.write(output.json_documents([data(findings)]) + "\n")
    else:
        stdout.write(text(header, findings))
    return 0


def text(header: str, findings: List[duplication.Finding]) -> str:
    counted = duplication.count(findings)
    summary = ", ".join(
        "{} {}".format(n, detector) for detector, n in counted.items()
    )
    return (
        "\n\n".join(
            [header]
            + [str(f) for f in findings]
            + [summary or "no repetition"]
        )
        + "\n"
    )


def data(findings: List[duplication.Finding]) -> Dict[str, Any]:
    return {
        "findings": [
            {
                "path": f.source.path,
                "line": f.source.line,
                "detector": f.detector,
                "message": f.message,
                "items": [dict(zip(f.columns, row)) for row in f.rows],
                "appliances": list(f.appliances),
                "hint": f.hint,
            }
            for f in findings
        ],
        "counts": duplication.count(findings),
    }
