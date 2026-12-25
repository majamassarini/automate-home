# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Which configuration a command reads, and the line naming it that every
output starts with.

The configuration directory is the first of:

1. the ``--config`` option;
2. the ``HOMECTL_CONFIG`` environment variable;
3. ``project_dir`` in the ``[project]`` section of a ``configuration.ini``:
   the one ``--ini`` names, or the one in the current directory;
4. the current directory.

>>> import os, tempfile
>>> from pathlib import Path
>>> with tempfile.TemporaryDirectory() as cwd:
...     print(directory(None, None, {}, Path(cwd)) == Path(cwd))
...     print(directory("my-home", None, {"HOMECTL_CONFIG": "x"}, Path(cwd)))
...     print(directory(None, None, {"HOMECTL_CONFIG": "x"}, Path(cwd)))
...     _ = Path(cwd, "configuration.ini").write_text(
...         "[project]\\nproject_dir = /etc/automate-home\\n"
...     )
...     print(directory(None, None, {}, Path(cwd)))
True
my-home
x
/etc/automate-home
"""

import argparse
import configparser
import importlib.metadata
import os
from pathlib import Path
from typing import Mapping, Optional, TextIO, Tuple

import home.configuration
from home.configuration import Configuration

ENVIRONMENT = "HOMECTL_CONFIG"
INI = "configuration.ini"


class TargetError(Exception):
    """The configuration can't be found or read."""


def directory(
    config: Optional[str],
    ini: Optional[str],
    environ: Mapping[str, str],
    cwd: Path,
) -> Path:
    """
    The configuration directory.

    :param config: the ``--config`` option
    :param ini: the ``--ini`` option
    :param environ: the environment
    :param cwd: the current directory
    """
    if config:
        return Path(config)
    if environ.get(ENVIRONMENT):
        return Path(environ[ENVIRONMENT])
    ini_file = Path(ini) if ini else cwd / INI
    if ini or ini_file.is_file():
        return _project_dir(ini_file)
    return cwd


def _project_dir(ini_file: Path) -> Path:
    parser = configparser.ConfigParser()
    try:
        with open(ini_file) as fd:
            parser.read_file(fd)
        return Path(parser["project"]["project_dir"])
    except OSError as error:
        raise TargetError("can't read {}: {}".format(ini_file, error))
    except (KeyError, configparser.Error):
        raise TargetError(
            "{} has no project_dir in its [project] section".format(ini_file)
        )


def load(root: Path) -> Configuration:
    """The configuration in root.

    :raises TargetError: when root isn't a directory
    """
    if not root.is_dir():
        raise TargetError("{} is not a directory".format(root))
    return home.configuration.load(root)


def configuration_header(root: Path, configuration: Configuration) -> str:
    """
    >>> print(configuration_header(Path("my-home"), Configuration({})))
    source: my-home (revision de39a67ab7dc)
    """
    return "source: {} (revision {})".format(root, configuration.revision[:12])


def automate_home_header() -> str:
    """The line naming what the appliance types and events come from.

    >>> automate_home_header().startswith("source: automate-home ")
    True
    """
    try:
        version = importlib.metadata.version("automate-home")
    except importlib.metadata.PackageNotFoundError:
        version = "(not installed)"
    return "source: automate-home {}".format(version)


def read(
    arguments: argparse.Namespace, stderr: TextIO
) -> Optional[Tuple[str, Configuration]]:
    """
    The configuration the command's options name, and its header line.

    Writes a warning when the configuration has problems, and returns None
    after writing an error when it can't be read.
    """
    found = read_root(arguments, stderr)
    if found is None:
        return None
    header, configuration, _ = found
    return header, configuration


def load_root(
    arguments: argparse.Namespace, stderr: TextIO
) -> Optional[Tuple[str, Configuration, Path]]:
    """
    The configuration the arguments name, with its header and directory,
    or None (with an error) when there's none. Its problems are left to
    the command: ``homectl validate`` reports them.
    """
    try:
        root = directory(
            arguments.config, arguments.ini, os.environ, Path.cwd()
        )
        configuration = load(root)
    except TargetError as error:
        stderr.write("error: {}\n".format(error))
        return None
    return configuration_header(root, configuration), configuration, root


def read_root(
    arguments: argparse.Namespace, stderr: TextIO
) -> Optional[Tuple[str, Configuration, Path]]:
    """As :func:`read`, with the configuration directory too, for a command
    building the home."""
    found = load_root(arguments, stderr)
    if found is None:
        return None
    configuration = found[1]
    if configuration.problems:
        stderr.write(
            "warning: the configuration has {}, the first is {}\n".format(
                count(len(configuration.problems), "problem"),
                configuration.problems[0],
            )
        )
    return found


def count(number: int, noun: str) -> str:
    """
    >>> count(1, "problem"), count(19, "problem")
    ('1 problem', '19 problems')
    """
    return "{} {}{}".format(number, noun, "" if number == 1 else "s")
