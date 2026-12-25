# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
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


class TestEntries(unittest.TestCase):
    """Appending and removing a list field's entries, such as triggers."""

    TEXT = (
        "- kind: performer\n"
        "  name: p\n"
        "  for appliance: a\n"
        "  triggers: [!t {addresses: [x]}, !u {addresses: [y]}]\n"
    )

    def setUp(self):
        self.directory = ConfigurationDirectory({"p.yaml": self.TEXT})
        self.addCleanup(self.directory.cleanup)
        self.root = self.directory.root

    def test_a_flow_list_with_entries_isnt_appended_to(self):
        changes = Changes.appending(
            self.root, "performer", "p", "triggers", "!v\n"
        )
        with self.assertRaisesRegex(
            WriteError, "its triggers is a flow list, write it as a block list"
        ):
            changes.files()

    def test_a_missing_field_is_added_as_a_block_list(self):
        changes = Changes.appending(
            self.root, "performer", "p", "commands", "!c\naddresses: [x]\n"
        )
        self.assertEqual(
            self.TEXT + "  commands:\n    - !c\n      addresses: [x]\n",
            changes.files()["p.yaml"],
        )

    def test_a_flow_list_loses_one_entry(self):
        changes = Changes.removing(self.root, "performer", "p", "triggers", 0)
        self.assertIn(
            "  triggers: [!u {addresses: [y]}]\n", changes.files()["p.yaml"]
        )

    def test_an_entry_that_isnt_there(self):
        changes = Changes.removing(self.root, "performer", "p", "triggers", 2)
        with self.assertRaisesRegex(
            WriteError, "has no entry 2 in its triggers"
        ):
            changes.files()

    def test_a_null_field_becomes_a_block_list(self):
        (self.root / "p.yaml").write_text(
            self.TEXT.replace(
                "  triggers: [!t {addresses: [x]}, !u {addresses: [y]}]\n",
                "  triggers:\n  commands: []  # none yet\n",
            )
        )
        changes = Changes.appending(
            self.root, "performer", "p", "commands", "!c\n"
        )
        self.assertTrue(
            changes.files()["p.yaml"].endswith(
                "  triggers:\n  commands:  # none yet\n    - !c\n"
            )
        )
        changes = Changes.appending(
            self.root, "performer", "p", "triggers", "!t\n"
        )
        self.assertIn(
            "  triggers:\n    - !t\n  commands: []  # none yet\n",
            changes.files()["p.yaml"],
        )
