# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import os
import tempfile
import unittest

from home.builder import values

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
        self.addCleanup(self._dir.cleanup)
        self.addresses = values.Values(
            "!address", self._write(values.ADDRESSES_FILE_NAME, ADDRESSES)
        )
        self.secrets = values.Values(
            "!secret", self._write(values.SECRETS_FILE_NAME, SECRETS)
        )

    def _write(self, name, text):
        path = os.path.join(self._dir.name, name)
        with open(path, "w") as stream:
            stream.write(text)
        return path

    def test_an_address_keeps_the_type_it_has_in_its_file(self):
        self.assertEqual(0x0E51, self.addresses.get("knx.luce_cucina"))
        self.assertEqual("Bagno", self.addresses.get("sonos.bagno"))
        self.assertEqual("172.31.10.230", self.addresses.get("lifx.studio.ip"))
        self.assertEqual(56700, self.addresses.get("lifx.studio.port"))

    def test_a_secret(self):
        self.assertEqual(45.5, self.secrets.get("latitude"))

    def test_an_unknown_key_names_the_key_and_the_file(self):
        with self.assertRaises(LookupError) as raised:
            self.addresses.get("knx.luce_bagno")
        message = str(raised.exception)
        self.assertIn("!address knx.luce_bagno: no such key", message)
        self.assertIn(values.ADDRESSES_FILE_NAME, message)

    def test_a_key_below_a_value_is_unknown(self):
        with self.assertRaises(LookupError):
            self.addresses.get("sonos.bagno.ip")

    def test_a_missing_file_is_reported_only_when_a_key_is_used(self):
        missing = values.Values(
            "!secret", os.path.join(self._dir.name, "nothing.yaml")
        )
        with self.assertRaises(LookupError) as raised:
            missing.get("latitude")
        self.assertIn("doesn't exist", str(raised.exception))
