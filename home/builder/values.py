# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
Values a configuration refers to by key instead of writing them inline.

``!address knx.luce_cucina`` and ``!secret latitude`` are replaced, while
the configuration is loaded, by the value at that dotted key in
``addresses.yaml`` and ``secrets.yaml`` of the configuration directory::

    # addresses.yaml
    knx:
      luce_cucina: 0x0E51
    sonos:
      bagno: "Bagno"

    # performer/knx/luci.yaml
    - !knx_plugin.trigger.dpt_switch.On
      addresses: [!address knx.luce_cucina]

The value keeps the type it has in its file: ``0x0E51`` unquoted is the
integer 3665, ``"Bagno"`` a string. A file is read the first time one of
its keys is used, so a configuration that uses neither tag needs neither
file.
"""

import os

import yaml

ADDRESSES_FILE_NAME = "addresses.yaml"
SECRETS_FILE_NAME = "secrets.yaml"


class Values(object):
    """The values of one file, looked up by a tag."""

    def __init__(self, tag, path):
        """
        :param tag: the YAML tag looking values up, e.g. "!address"
        :param path: the file holding the values
        """
        self._tag = tag
        self._path = path
        self._values = None

    def get(self, key):
        """
        The value at a dotted key.

        :raises LookupError: when the file or the key doesn't exist
        """
        if self._values is None:
            try:
                with open(self._path, mode="r") as stream:
                    self._values = yaml.safe_load(stream) or {}
            except FileNotFoundError:
                raise LookupError(
                    "{} needs {}, which doesn't exist".format(
                        self._tag, self._path
                    )
                )
        value = self._values
        for name in key.split("."):
            if not isinstance(value, dict) or name not in value:
                raise LookupError(
                    "{} {}: no such key in {}".format(
                        self._tag, key, self._path
                    )
                )
            value = value[name]
        return value

    def construct(self, loader, node):
        try:
            return self.get(loader.construct_scalar(node))
        except LookupError as error:
            raise yaml.constructor.ConstructorError(
                None, None, str(error), node.start_mark
            )


def add_constructors(yaml_dir):
    """Resolve ``!address`` and ``!secret`` from the files in yaml_dir."""
    yaml.add_constructor(
        "!address",
        Values(
            "!address", os.path.join(yaml_dir, ADDRESSES_FILE_NAME)
        ).construct,
    )
    yaml.add_constructor(
        "!secret",
        Values("!secret", os.path.join(yaml_dir, SECRETS_FILE_NAME)).construct,
    )
