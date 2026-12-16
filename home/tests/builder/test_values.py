# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

import os
import tempfile
import unittest

import yaml

import home
from home.builder import values
from home.builder.performers import Builder


class Command(home.protocol.Command):
    def __init__(self, addresses):
        self._label = "Command"
        self.addresses = addresses

    @classmethod
    def make_from_yaml(cls, addresses):
        return Command(addresses)

    def execute(self):
        pass

    def make_msgs_from(self, old_state, new_state):
        pass


ADDRESSES = """
knx:
  luce_cucina: 0x0E51
sonos:
  bagno: "Bagno"
lifx:
  studio:
    ip: "172.31.10.230"
    port: 56700
"""

SECRETS = """
latitude: 45.5
"""


class TestValues(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self._write(values.ADDRESSES_FILE_NAME, ADDRESSES)
        self._write(values.SECRETS_FILE_NAME, SECRETS)
        values.add_constructors(self._dir.name)

    def tearDown(self):
        self._dir.cleanup()

    def _write(self, name, text):
        path = os.path.join(self._dir.name, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as stream:
            stream.write(text)
        return path

    def _load(self, text):
        return yaml.load(text, Loader=yaml.Loader)

    def test_an_address_keeps_the_type_it_has_in_its_file(self):
        loaded = self._load(
            """
            knx: [!address knx.luce_cucina]
            sonos: [!address sonos.bagno]
            lifx: [[!address lifx.studio.ip, !address lifx.studio.port]]
            """
        )
        self.assertEqual(loaded["knx"], [0x0E51])
        self.assertEqual(loaded["sonos"], ["Bagno"])
        self.assertEqual(loaded["lifx"], [["172.31.10.230", 56700]])

    def test_a_secret(self):
        self.assertEqual(
            self._load("latitude: !secret latitude")["latitude"], 45.5
        )

    def test_an_unknown_key_names_the_key_the_file_and_the_line(self):
        with self.assertRaises(yaml.constructor.ConstructorError) as raised:
            self._load("\n\naddresses: [!address knx.luce_bagno]")
        message = str(raised.exception)
        self.assertIn("!address knx.luce_bagno: no such key", message)
        self.assertIn(values.ADDRESSES_FILE_NAME, message)
        self.assertIn("line 3", message)

    def test_a_key_below_a_value_is_unknown(self):
        with self.assertRaises(yaml.constructor.ConstructorError):
            self._load("addresses: [!address sonos.bagno.ip]")

    def test_a_missing_file_is_reported_only_when_a_key_is_used(self):
        os.remove(os.path.join(self._dir.name, values.SECRETS_FILE_NAME))
        values.add_constructors(self._dir.name)
        self.assertEqual(self._load("elevation: 280"), {"elevation": 280})
        with self.assertRaises(yaml.constructor.ConstructorError) as raised:
            self._load("latitude: !secret latitude")
        self.assertIn("doesn't exist", str(raised.exception))


class TestPerformersWithAddresses(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        with open(
            os.path.join(self._dir.name, values.ADDRESSES_FILE_NAME), "w"
        ) as stream:
            stream.write(ADDRESSES)
        os.makedirs(os.path.join(self._dir.name, "performer"))
        with open(
            os.path.join(self._dir.name, "performer", "luce.yaml"), "w"
        ) as stream:
            stream.write(
                """
                - !Performer
                  name: "luce"
                  for appliance: "luce"
                  commands:
                  - !home.tests.builder.test_values.Command
                    addresses: [!address knx.luce_cucina]
                  triggers: []
                """
            )
        # other builder tests change these class attributes
        self._subdirs, self._extension = (
            Builder.SUBDIRS,
            Builder.FILE_EXTENSION,
        )
        Builder.SUBDIRS, Builder.FILE_EXTENSION = ["performer"], ".yaml"
        self._appliances = home.appliance.Collection()
        self._appliances["luci"] = set(
            [home.appliance.light.Appliance("luce", [])]
        )

    def tearDown(self):
        Builder.SUBDIRS, Builder.FILE_EXTENSION = (
            self._subdirs,
            self._extension,
        )
        self._dir.cleanup()

    def test_a_command_gets_the_address(self):
        performers = Builder(self._dir.name, self._appliances).run()
        self.assertEqual(performers[0].commands[0].addresses, [0x0E51])
