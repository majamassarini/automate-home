# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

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
import logging
from pathlib import Path
from typing import Dict, List, TextIO

import home
from home.cli import target
from home.configuration import Configuration
from home.configuration.build import HomeWithoutSecrets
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


def import_plugins(configuration: Configuration, stderr: TextIO) -> None:
    """Import the plugins the configuration uses, with a warning for each
    one that can't be."""
    for module, performers in plugins(configuration).items():
        try:
            importlib.import_module(module)
        except Exception as error:  # a plugin can fail in many ways
            stderr.write(
                "warning: can't import {} ({}): the triggers and commands of"
                " {} aren't built, and what they send and start is"
                " missing\n".format(
                    module,
                    error,
                    target.count(len(performers), "performer"),
                )
            )


def build(
    configuration: Configuration, root: Path, stderr: TextIO
) -> HomeWithoutSecrets:
    """
    The home the configuration builds. Its problems aren't logged: the
    command already warns about them.
    """
    import_plugins(configuration, stderr)
    logging.disable(logging.CRITICAL)
    try:
        return HomeWithoutSecrets(configuration, root)
    finally:
        logging.disable(logging.NOTSET)
