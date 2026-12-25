#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Check that every file a change adds starts its SPDX-FileCopyrightText
with the year it was added.

Without an argument it checks the files staged as added, against the
current year (the pre-commit hook). With a base commit it checks the files
added since then, against the year of the commit that added each (CI).
Renamed files aren't added files, and files without the line are left to
``reuse lint``.
"""

import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional

LINE = re.compile(r"SPDX-FileCopyrightText: (\d{4})")


def git(*arguments: str) -> str:
    return subprocess.run(
        ("git",) + arguments, capture_output=True, text=True, check=True
    ).stdout


def added_since(base: str) -> Dict[str, str]:
    """Each file added after base, with the year of the commit adding it."""
    years: Dict[str, str] = {}
    log = git(
        "log",
        "--reverse",
        "--diff-filter=A",
        "--name-only",
        "--format=%x00%ad",
        "--date=format:%Y",
        base + "..HEAD",
    )
    for commit in log.split("\0")[1:]:
        year, *names = commit.split()
        for name in names:
            years.setdefault(name, year)
    return years


def staged() -> Dict[str, str]:
    """Each file staged as added, with this year."""
    year = str(datetime.date.today().year)
    names = git("diff", "--cached", "--diff-filter=A", "--name-only")
    return {name: year for name in names.split()}


def first_year(path: Path) -> Optional[str]:
    try:
        with path.open(encoding="utf-8") as lines:
            head = "".join(line for _, line in zip(range(10), lines))
    except (OSError, UnicodeDecodeError):
        return None
    found = LINE.search(head)
    return found.group(1) if found else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("base", nargs="?", help="check the files added since")
    arguments = parser.parse_args()
    added = added_since(arguments.base) if arguments.base else staged()
    wrong = 0
    for name, year in sorted(added.items()):
        found = first_year(Path(name))
        if found is not None and found != year:
            print(
                "{}: SPDX-FileCopyrightText says {}, the file was added in {}".format(
                    name, found, year
                )
            )
            wrong += 1
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
