# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The configuration the nodes run (live), as each publishes it in Redis
(:mod:`home.configuration.published`).

Redis's address and the nodes' names come from the ``[project]`` section
of a ``configuration.ini``, the one the nodes start with: the one
``--ini`` names, or the one in the current directory. Redis's password
comes from the ``REDIS_PASSWORD`` environment variable, as for the nodes:
never from the file.

>>> import tempfile
>>> with tempfile.TemporaryDirectory() as cwd:
...     _ = Path(cwd, "configuration.ini").write_text(
...         "[project]\\nredis_host = 172.31.10.219\\nredis_port = 6379\\n"
...         "my_node_name = brain\\nother_nodes_names = ws, prometheus\\n"
...     )
...     print(settings(None, Path(cwd)))
Settings(server=Server(host='172.31.10.219', port=6379), nodes=['brain', 'ws', 'prometheus'], ini='configuration.ini')
"""

import argparse
import configparser
import datetime
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, TextIO, Tuple

import redis

from home.cli import target
from home.configuration import Configuration
from home.configuration.published import Published, key
from home.redis.server import Server

#: seconds to wait for Redis
TIMEOUT = 3


class LiveError(Exception):
    """What the nodes run can't be read."""


@dataclass
class Settings:
    """Where the nodes publish what they run."""

    server: Server
    nodes: List[str]  # my_node_name first, then other_nodes_names
    ini: str  # the file they come from, for messages

    @property
    def node(self) -> str:
        """The node a command reads by default: the brain."""
        return self.nodes[0]


def settings(ini: Optional[str], cwd: Path) -> Settings:
    """
    Redis's address and the nodes' names.

    :param ini: the ``--ini`` option
    :param cwd: the current directory
    :raises LiveError: when there's no configuration.ini, or it lacks them
    """
    path = Path(ini) if ini else cwd / target.INI
    if not ini and not path.is_file():
        raise LiveError(
            "Redis's address comes from a configuration.ini: there's none"
            " in {}, give --ini FILE".format(cwd)
        )
    parser = configparser.ConfigParser()
    try:
        with open(path) as fd:
            parser.read_file(fd)
        project = parser["project"]
        host, port = project["redis_host"], int(project["redis_port"])
        node = project["my_node_name"]
    except OSError as error:
        raise LiveError("can't read {}: {}".format(path, error))
    except (KeyError, ValueError, configparser.Error):
        raise LiveError(
            "{} needs redis_host, redis_port and my_node_name in its"
            " [project] section".format(path)
        )
    others = [
        name.strip()
        for name in project.get("other_nodes_names", "").split(",")
        if name.strip()
    ]
    return Settings(
        Server(host, port, os.environ.get("REDIS_PASSWORD", "")),
        [node] + others,
        ini or target.INI,
    )


def connect(found: Settings) -> "redis.Redis":
    """A client of the nodes' Redis. It connects at the first command."""
    return found.server.blocking_client(TIMEOUT)


def unreachable(found: Settings, error: Exception) -> str:
    """The message for a Redis that doesn't answer."""
    return (
        "can't reach Redis at {} (from {}): {}. It answers only on the"
        " home network. If it asks for a password, set REDIS_PASSWORD.".format(
            found.server, found.ini, str(error).rstrip(".")
        )
    )


def fetch(client: "redis.Redis", node: str) -> Optional[Published]:
    """
    What a node published, or None when it published nothing.

    :raises redis.RedisError: when Redis doesn't answer
    :raises LiveError: when what it published can't be read
    """
    text = client.get(key(node))
    if text is None:
        return None
    try:
        return Published.from_json(text)
    except (ValueError, TypeError, KeyError) as error:
        raise LiveError("can't read {}: {}".format(key(node), error))


def loaded(published: Published) -> str:
    """
    When the node loaded its configuration, to the second.

    >>> from types import SimpleNamespace
    >>> loaded(SimpleNamespace(loaded_at="2026-12-23T08:00:00.123+00:00"))
    '2026-12-23 08:00:00+00:00'
    """
    moment = datetime.datetime.fromisoformat(published.loaded_at)
    return moment.isoformat(sep=" ", timespec="seconds")


def header(published: Published) -> str:
    """The line naming what a command read: a node's configuration."""
    return "live: {} (revision {}, loaded {})".format(
        published.node, published.revision[:12], loaded(published)
    )


def read(
    arguments: argparse.Namespace, stderr: TextIO
) -> Optional[Tuple[str, Configuration]]:
    """
    For ``--live``: the configuration the ``--node`` runs (by default
    the brain, ``my_node_name``), and its header line. Returns None after
    writing an error when it can't be read.
    """
    try:
        found = settings(arguments.ini, Path.cwd())
        node = arguments.node or found.node
        published = fetch(connect(found), node)
    except LiveError as error:
        stderr.write("error: {}\n".format(error))
        return None
    except redis.RedisError as error:
        stderr.write("error: {}\n".format(unreachable(found, error)))
        return None
    if published is None:
        stderr.write(
            "error: {} published no configuration in Redis at {}: is it"
            " running an automate-home that publishes it?\n".format(
                node, found.server
            )
        )
        return None
    configuration = rebuild(published, stderr)
    return header(published), configuration


def rebuild(published: Published, stderr: TextIO) -> Configuration:
    """The configuration a node runs, warning when it doesn't rebuild to
    the revision the node published."""
    configuration = published.configuration()
    if configuration.revision != published.revision:
        stderr.write(
            "warning: {} rebuilds to revision {}, not to the {} it"
            " published\n".format(
                published.key,
                configuration.revision[:12],
                published.revision[:12],
            )
        )
    return configuration


def resources(
    arguments: argparse.Namespace, stderr: TextIO
) -> Optional[Tuple[str, Configuration]]:
    """The resources a command reads, and its header line: the
    configuration's files, or with ``--live`` what a node runs."""
    if arguments.live:
        return read(arguments, stderr)
    return target.read(arguments, stderr)


def not_live(plural: str) -> str:
    """
    The error for ``--live`` with what doesn't come from a node.

    >>> print(not_live("types"), end="")
    error: --live reads the resources a node runs; types come from automate-home
    """
    return (
        "error: --live reads the resources a node runs; {} come from"
        " automate-home\n".format(plural)
    )


def add_options(parser: argparse.ArgumentParser) -> None:
    """``--live`` and ``--node``, for a command that reads resources."""
    parser.add_argument(
        "--live",
        action="store_true",
        help="read what a node runs, from Redis (configuration.ini gives its"
        " address), instead of the configuration's files",
    )
    add_node_option(parser)


def add_node_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--node",
        help="the node whose configuration to read (default: my_node_name"
        " of configuration.ini, the brain)",
    )
