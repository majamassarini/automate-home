# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The writer refuses changes to resources its files don't hold."""

import unittest

from home.configuration.writer import Changes, WriteError
from home.tests.configuration.test_configuration import (
    MANIFESTS,
    ConfigurationDirectory,
)


class TestMissing(unittest.TestCase):
    def setUp(self):
        self.directory = ConfigurationDirectory(MANIFESTS)
        self.addCleanup(self.directory.cleanup)

    def test_deleting_a_resource_that_isnt_written(self):
        with self.assertRaisesRegex(WriteError, "group 'luci' isn't written"):
            Changes.deleting(self.directory.root, [("group", "luci")], {})

    def test_extending_a_resource_that_isnt_written(self):
        with self.assertRaisesRegex(WriteError, "performer 'x' isn't written"):
            Changes.extending(
                self.directory.root, "performer", "x", "in groups", "luci"
            )
