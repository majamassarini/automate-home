# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The home a configuration builds, for the commands that need to know what
it really does (``homectl events``).

It is built as the brain builds it, without running it: nothing connects
to a device, to Redis or to the brain, and every ``!secret`` is a
placeholder (:class:`home.configuration.build.HomeWithoutSecrets`). The
protocol triggers and commands need their plugins: the plugins the
configuration's tags name are imported, and one that can't be is a
warning, because what its protocol triggers send and start is missing.
"""

import importlib
from dataclasses import dataclass
import logging
from pathlib import Path
from typing import Dict, List, TextIO

import home
from home.cli import target
from home.configuration import Configuration
from home.configuration.build import HomeRecordingFailures, HomeWithoutSecrets
from home.configuration.resource import Tagged

# Tags that name a value, not a plugin's class.
VALUES = ("address", "secret")


def plugins(configuration: Configuration) -> Dict[str, List[str]]:
    """
    The modules the tags of the performers' triggers and commands come
    from, each with the performers using it.

    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> sorted(plugins(EXAMPLE))
    ['knx_plugin', 'soco_plugin']
    >>> plugins(EXAMPLE)["soco_plugin"]
    ['sonos commands bath']
    """
    found: Dict[str, List[str]] = {}
    for performer in configuration.performers:
        for written in list(performer.triggers) + list(performer.commands):
            if not isinstance(written, Tagged) or written.tag in VALUES:
                continue
            module = written.tag.split(".")[0]
            if module == "home" or written.tag in home.event.registry:
                continue
            users = found.setdefault(module, [])
            if performer.name not in users:
                users.append(performer.name)
    return found


@dataclass(frozen=True)
class Unimportable:
    """A plugin the configuration uses that can't be imported."""

    module: str
    error: str
    performers: List[str]

    def __str__(self) -> str:
        return (
            "can't import {} ({}): the triggers and commands of {} aren't"
            " built, and what they send and start is missing".format(
                self.module,
                self.error,
                target.count(len(self.performers), "performer"),
            )
        )


def import_plugins(configuration: Configuration) -> List[Unimportable]:
    """
    Import the plugins the configuration uses; those that can't be are
    returned.

    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> import sys
    >>> found = import_plugins(EXAMPLE)
    >>> sorted(u.module for u in found) == sorted(
    ...     m for m in ("knx_plugin", "soco_plugin") if m not in sys.modules)
    True
    """
    found = []
    for module, performers in plugins(configuration).items():
        try:
            importlib.import_module(module)
        except Exception as error:  # a plugin can fail in many ways
            found.append(Unimportable(module, str(error), performers))
    return found


def warn_unimportable(configuration: Configuration, stderr: TextIO) -> None:
    """Import the plugins the configuration uses, with a warning for each
    one that can't be."""
    for unimportable in import_plugins(configuration):
        stderr.write("warning: {}\n".format(unimportable))


def build(
    configuration: Configuration, root: Path, stderr: TextIO
) -> HomeWithoutSecrets:
    """
    The home the configuration builds. Its problems aren't logged: the
    command already warns about them.
    """
    warn_unimportable(configuration, stderr)
    logging.disable(logging.CRITICAL)
    try:
        return HomeWithoutSecrets(configuration, root)
    finally:
        logging.disable(logging.NOTSET)


def build_to_check(
    configuration: Configuration, root: Path
) -> HomeRecordingFailures:
    """
    The home the configuration builds, keeping what can't be built. The
    plugins must have been imported (:func:`import_plugins`).

    :raises BuildError: for an appliance or a schedule type that doesn't
        exist, or a value that can't be resolved
    """
    logging.disable(logging.CRITICAL)
    try:
        return HomeRecordingFailures(configuration, root)
    finally:
        logging.disable(logging.NOTSET)
