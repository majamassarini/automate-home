# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl diff``: what differs between what a node runs (live) and the
configuration (source), resource by resource.

It reads from live to source: what the node would change if it loaded
the source. A resource
only in the source is ``added``, one only live ``removed``, one in both
but different ``changed``; each comes with a unified diff of its YAML.
The addresses are compared too. ``--names`` lists only what differs, a
letter before each: ``A``, ``D``, ``M``.

Like diff(1), it exits with 0 when they are the same, 1 when they
differ, 2 when it can't compare them.

.. code-block:: text

    $ homectl diff --names
    --- live: brain (revision 252b0dd20037, loaded 2026-12-23 08:00:00+00:00)
    +++ source: my-home (revision 9c41e0f7a2b3)
    M performer/sonos commands bath
    A schedule/turn sonos off after 1 hours
"""

import argparse
import difflib
from typing import Any, Dict, List, Optional, TextIO, Tuple

from home.cli import live, target
from home.configuration import Configuration
from home.configuration.configuration import KINDS
from home.configuration.dumper import dump

SAME, DIFFERENT, TROUBLE = 0, 1, 2


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "diff",
        parents=[options],
        help="what differs between what a node runs and the configuration",
        description=__doc__.split("\n\n")[0].strip(),
    )
    live.add_node_option(parser)
    parser.add_argument(
        "--names",
        action="store_true",
        help="only the resources that differ, each after A (added),"
        " D (removed) or M (changed)",
    )
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    source = target.read(arguments, stderr)
    if source is None:
        return TROUBLE
    running = live.read(arguments, stderr)
    if running is None:
        return TROUBLE
    source_header, source_configuration = source
    live_header, live_configuration = running
    changes = differences(live_configuration, source_configuration)
    if not changes:
        stderr.write(
            "no differences: {} runs {}\n".format(live_header, source_header)
        )
        return SAME
    stdout.write("--- {}\n+++ {}\n".format(live_header, source_header))
    for change in changes:
        stdout.write(change.names() if arguments.names else change.text())
    return DIFFERENT


class Change:
    """A resource, or the addresses, that differ."""

    LETTERS = {"added": "A", "removed": "D", "changed": "M"}

    def __init__(
        self,
        what: str,
        before: Optional[Tuple[str, Any]],
        after: Optional[Tuple[str, Any]],
    ):
        """
        :param what: ``kind/name``, or ``addresses``
        :param before: where it is live, and its data, or None
        :param after: where it is in the source, and its data, or None
        """
        self.what = what
        self.before = before
        self.after = after

    @property
    def verb(self) -> str:
        if self.before is None:
            return "added"
        if self.after is None:
            return "removed"
        return "changed"

    def names(self) -> str:
        return "{} {}\n".format(self.LETTERS[self.verb], self.what)

    def text(self) -> str:
        lines = difflib.unified_diff(
            self._lines(self.before),
            self._lines(self.after),
            fromfile=self._label("live", self.before),
            tofile=self._label("source", self.after),
        )
        return "{} {}\n{}".format(self.verb, self.what, "".join(lines))

    def _label(self, side: str, found: Optional[Tuple[str, Any]]) -> str:
        if found is None:
            return "{}: (none)".format(side)
        return "{}: {}".format(side, found[0]) if found[0] else side

    @staticmethod
    def _lines(found: Optional[Tuple[str, Any]]) -> List[str]:
        return [] if found is None else dump(found[1]).splitlines(True)


def differences(running: Configuration, source: Configuration) -> List[Change]:
    """
    What differs from running to source, resources in their canonical
    order (by kind, then by name), then the addresses.

    >>> from home.configuration.resource import Appliance, Group, Source
    >>> running, source = Configuration({}), Configuration({})
    >>> running.add(Group("sonos", None, Source("a.yaml", 1)))
    >>> source.add(Group("sonos", "the players", Source("b.yaml", 3)))
    >>> source.add(Appliance("luce", "light", "Lights", [], [],
    ...                      Source("b.yaml", 5)))
    >>> for change in differences(running, source):
    ...     print(change.names(), end="")
    A appliance/luce
    M group/sonos
    >>> print(differences(running, source)[1].text(), end="")
    changed group/sonos
    --- live: a.yaml:1
    +++ source: b.yaml:3
    @@ -1,3 +1,3 @@
     kind: group
     name: sonos
    -description: null
    +description: the players
    """
    before, after = _documents(running), _documents(source)
    changes = []
    for kind in KINDS:
        names = sorted(
            {name for k, name in before if k == kind.KIND}
            | {name for k, name in after if k == kind.KIND}
        )
        for name in names:
            old, new = before.get((kind.KIND, name)), after.get(
                (kind.KIND, name)
            )
            if old is None or new is None or old[1] != new[1]:
                what = "{}/{}".format(kind.KIND, name)
                changes.append(Change(what, old, new))
    if running.addresses != source.addresses:
        changes.append(
            Change(
                "addresses",
                ("", running.addresses),
                ("", source.addresses),
            )
        )
    return changes


def _documents(
    configuration: Configuration,
) -> Dict[Tuple[str, str], Tuple[str, Dict[str, Any]]]:
    """Each resource as written, by kind and name, with where it is."""
    resources = (
        configuration.appliances
        + configuration.performers
        + configuration.groups
        + configuration.schedules
    )
    return {
        (r.KIND, r.name): (
            str(r.source),
            dict(kind=r.KIND, name=r.name, **r.spec()),
        )
        for r in resources
    }
