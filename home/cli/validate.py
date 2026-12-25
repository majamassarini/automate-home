# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl validate``: what is wrong in the configuration, one finding a
line, ``file:line: level: message [check]``.

It builds the home as the brain does, without running it: the plugins the
configuration uses must be installed, and ``!secret`` values are
placeholders. The checks are in :mod:`home.cli.checks`.

The exit status is 1 when there's an error, or, with ``--strict``, a
warning too; 0 otherwise.
"""

import argparse
from typing import Any, Dict, List, TextIO

from home.cli import checks, output, target

FORMATS = ("text", "yaml", "json")


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "validate",
        parents=[options],
        help="what is wrong in the configuration",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument(
        "--strict", action="store_true", help="fail on warnings too"
    )
    parser.add_argument("-o", "--output", choices=FORMATS, default="text")
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    found = target.load_root(arguments, stderr)
    if found is None:
        return 1
    header, configuration, root = found
    findings = checks.run(checks.Checked(configuration, root))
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
    return 1 if failed(findings, arguments.strict) else 0


def failed(findings: List[checks.Finding], strict: bool) -> bool:
    """
    >>> from home.configuration.resource import Source
    >>> warning = checks.Finding(Source("a", 1), checks.Level.WARNING, "x", "m")
    >>> failed([warning], strict=False), failed([warning], strict=True)
    (False, True)
    """
    return any(
        strict or finding.level is checks.Level.ERROR for finding in findings
    )


def text(header: str, findings: List[checks.Finding]) -> str:
    """
    >>> from home.configuration.resource import Source
    >>> print(text("source: x", [
    ...     checks.Finding(Source("a.yaml", 1), checks.Level.ERROR, "c", "m"),
    ...     checks.Finding(Source("a.yaml", 9), checks.Level.WARNING, "d", "n"),
    ... ]), end="")
    source: x
    a.yaml:1: error: m [c]
    a.yaml:9: warning: n [d]
    1 error, 1 warning
    >>> print(text("source: x", []), end="")
    source: x
    no errors, no warnings
    """
    lines = [header] + [str(finding) for finding in findings]
    lines.append(summary(findings))
    return "\n".join(lines) + "\n"


def summary(findings: List[checks.Finding]) -> str:
    errors = sum(1 for f in findings if f.level is checks.Level.ERROR)
    warnings = len(findings) - errors
    return "{}, {}".format(
        target.count(errors, "error") if errors else "no errors",
        target.count(warnings, "warning") if warnings else "no warnings",
    )


def data(findings: List[checks.Finding]) -> Dict[str, Any]:
    return {
        "findings": [
            {
                "path": finding.source.path,
                "line": finding.source.line,
                "level": finding.level.value,
                "check": finding.check,
                "message": finding.message,
            }
            for finding in findings
        ],
        "counts": checks.count(findings),
    }
