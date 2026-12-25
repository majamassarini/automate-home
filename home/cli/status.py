# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl status``: the configuration's revision, and the one each node
runs.

The nodes are those of ``configuration.ini`` (``my_node_name``, then
``other_nodes_names``); each publishes what it loaded in Redis at its
start. A node's status is:

- ``in sync``: it runs the configuration's revision;
- ``source differs``: the node runs another revision. Which is newer,
  revisions don't say; on the host, the files changed since the node
  started;
- ``behind brain``: a listener (ws, the exporter) that runs another
  revision than the brain: it hasn't rebuilt yet, or couldn't (its log
  says why);
- ``not published``: Redis holds nothing from it, e.g. a listener of an
  automate-home that doesn't publish;
- ``unreadable``: what it published can't be read, e.g. by another
  version of automate-home.

It exits with 0 even when a node runs another revision: ``homectl
diff`` says what differs, and exits with 1 then.
"""

import argparse
from pathlib import Path
from typing import Any, List, Optional, TextIO, Tuple

import redis

from home.cli import live, output, target

COLUMNS = ("NODE", "REVISION", "LOADED", "AUTOMATE-HOME", "STATUS")


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "status",
        parents=[options],
        help="the configuration's revision, and the one each node runs",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    read = target.read(arguments, stderr)
    if read is None:
        return 1
    header, configuration = read
    try:
        found = live.settings(arguments.ini, Path.cwd())
    except live.LiveError as error:
        stderr.write("error: {}\n".format(error))
        return 1
    client = live.connect(found)
    rows = []
    brain: Optional[str] = None
    for node in found.nodes:
        try:
            row, revision = _row(node, client, configuration.revision, brain)
        except redis.RedisError as error:
            stderr.write("error: {}\n".format(live.unreachable(found, error)))
            return 1
        if node == found.node:
            brain = revision
        rows.append(row)
    stdout.write("{}\n{}\n".format(header, output.table(COLUMNS, rows)))
    return 0


def _row(
    node: str, client: "redis.Redis", source: str, brain: Optional[str]
) -> Tuple[List[str], Optional[str]]:
    """
    A node's row, and the revision it runs.

    :param source: the source's revision
    :param brain: the revision the brain runs, None for the brain itself
        or when it published nothing
    """
    try:
        published = live.fetch(client, node)
    except live.LiveError as error:
        return [node, "-", "-", "-", "unreadable: {}".format(error)], None
    if published is None:
        return [node, "-", "-", "-", "not published"], None
    if brain is not None and published.revision != brain:
        status = "behind brain"
    elif published.revision == source:
        status = "in sync"
    else:
        status = "source differs"
    return [
        node,
        published.revision[:12],
        live.loaded(published),
        published.versions.get("automate-home", "-"),
        status,
    ], published.revision
