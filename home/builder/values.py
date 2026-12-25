# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Values a configuration refers to by key instead of writing them inline.

``!address knx.luce_cucina`` and ``!secret latitude`` are replaced, when
the home is built, by the value at that dotted key in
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


class Given(Values):
    """
    Values already read, e.g. the addresses a node published in Redis
    (:mod:`home.configuration.published`), looked up as :class:`Values`
    looks up a file's.

    >>> addresses = Given("!address", {"knx": {"luce": 3641}}, "config:brain")
    >>> addresses.get("knx.luce")
    3641
    >>> addresses.get("knx.sala")
    Traceback (most recent call last):
    ...
    LookupError: !address knx.sala: no such key in config:brain
    """

    def __init__(self, tag, values, where):
        """
        :param tag: the YAML tag looking values up, e.g. "!address"
        :param values: the values, as a file would hold them
        :param where: where they come from, for messages
        """
        super(Given, self).__init__(tag, where)
        self._values = values
