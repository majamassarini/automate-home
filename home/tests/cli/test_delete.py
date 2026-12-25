# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl delete, on the resources example of
:mod:`home.tests.configuration.test_configuration`."""

import io
from unittest import mock

from home import configuration
from home.tests.cli.test_apply import COMMENTED
from home.tests.cli.test_get import Command


class Terminal(io.StringIO):
    """A standard input a person types into."""

    def isatty(self):
        return True


class Delete(Command):
    FILES = COMMENTED

    def read(self, name):
        return (self.directory.root / name).read_text(encoding="utf-8")

    def exists(self, name):
        return (self.directory.root / name).exists()

    def loaded(self):
        return configuration.load(self.directory.root)


class TestDelete(Delete):
    def test_a_resource_goes_with_its_comments(self):
        status, out, err = self.homectl("delete", "appliance", "luce bagno")
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            "# every appliance\n"
            "- kind: appliance\n"
            "  name: Sonos Bagno\n"
            "  type: sound.player\n"
            "  collection: Sound Players  # as in the web UI\n",
            self.read("appliances.yaml"),
        )
        self.assertRegex(
            out,
            r"^source: wrote appliances.yaml \(1 deleted\)\n"
            r"source: revision [0-9a-f]{12} -> [0-9a-f]{12}\n$",
        )

    def test_the_file_goes_with_its_last_resource(self):
        self.homectl("delete", "schedule", "wake up")
        status, out, _ = self.homectl(
            "delete", "schedule", "turn sonos off after 1 hours"
        )
        self.assertEqual(0, status)
        self.assertTrue(
            out.startswith("source: removed sonos/wakeup.yaml (1 deleted)\n")
        )
        self.assertFalse(self.exists("sonos/wakeup.yaml"))

    def test_dry_run_writes_nothing(self):
        before = self.read("appliances.yaml")
        status, out, _ = self.homectl(
            "delete", "appliance", "luce bagno", "--dry-run"
        )
        self.assertEqual(0, status)
        self.assertIn("-# the bathroom light\n-- kind: appliance\n", out)
        self.assertTrue(
            out.endswith("source: would write appliances.yaml (1 deleted)\n")
        )
        self.assertEqual(before, self.read("appliances.yaml"))

    def test_a_resource_that_doesnt_exist(self):
        status, _, err = self.homectl("delete", "group", "luci")
        self.assertEqual((1, "error: group 'luci' not found\n"), (status, err))


class TestReferred(Delete):
    def test_a_resource_referred_to_is_kept(self):
        before = self.read("sonos/bagno.yaml")
        status, out, err = self.homectl(
            "delete", "performer", "sonos triggers bath"
        )
        self.assertEqual((1, ""), (status, out))
        self.assertEqual(
            "error: performer 'sonos triggers bath' is referred to, nothing"
            " was deleted:\n"
            "  schedule 'turn sonos off after 1 hours' needs it in 'when"
            " triggered performers'\n"
            "--cascade deletes what needs it and takes it out of the lists\n",
            err,
        )
        self.assertEqual(before, self.read("sonos/bagno.yaml"))

    def test_cascade_deletes_what_needs_it(self):
        status, out, err = self.homectl(
            "delete", "appliance", "Sonos Bagno", "--cascade", "--yes"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertTrue(
            out.startswith(
                "deleting appliance 'Sonos Bagno' also does:\n"
                "  delete performer 'sonos commands bath'\n"
                "  delete group 'sound players commands for wakeup bath'\n"
                "  delete schedule 'wake up'\n"
                "  delete schedule 'turn sonos off after 1 hours'\n"
                "  delete performer 'sonos triggers bath'\n"
            )
        )
        self.assertFalse(self.exists("sonos/bagno.yaml"))
        self.assertFalse(self.exists("sonos/wakeup.yaml"))
        loaded = self.loaded()
        self.assertEqual([], loaded.problems)
        self.assertEqual(["luce bagno"], [a.name for a in loaded.appliances])

    def test_cascade_empties_a_document(self):
        # the group is the first document, without a "---": the one left
        # opens the performers' list
        status, _, err = self.homectl(
            "delete",
            "group",
            "sound players commands for wakeup bath",
            "--cascade",
            "--yes",
        )
        self.assertEqual((0, ""), (status, err))
        text = self.read("sonos/bagno.yaml")
        self.assertTrue(text.startswith("---\n- kind: performer\n"), text)
        self.assertNotIn("in groups", text)
        self.assertEqual([], self.loaded().problems)
        self.assertIsNone(self.loaded().schedule("wake up"))

    def test_cascade_asks_first(self):
        before = self.read("sonos/bagno.yaml")
        with mock.patch("sys.stdin", Terminal("n\n")):
            status, out, err = self.homectl(
                "delete", "performer", "sonos triggers bath", "--cascade"
            )
        self.assertEqual((1, "nothing was deleted\n"), (status, err))
        self.assertTrue(out.endswith("Delete them? [y/N] "))
        self.assertEqual(before, self.read("sonos/bagno.yaml"))
        with mock.patch("sys.stdin", Terminal("y\n")):
            status, _, _ = self.homectl(
                "delete", "performer", "sonos triggers bath", "--cascade"
            )
        self.assertEqual(0, status)
        self.assertIsNone(self.loaded().performer("sonos triggers bath"))

    def test_cascade_without_a_terminal_needs_yes(self):
        with mock.patch("sys.stdin", io.StringIO("y\n")):
            status, _, err = self.homectl(
                "delete", "performer", "sonos triggers bath", "--cascade"
            )
        self.assertEqual(1, status)
        self.assertIn(
            "error: confirm with --yes, or run it in a terminal\n", err
        )


TWO_PERFORMERS = dict(
    COMMENTED,
    **{
        "sonos/bagno.yaml": """\
            - kind: group
              name: players
            - kind: performer
              name: a
              for appliance: Sonos Bagno
              in groups: [players]
              triggers: []
              commands: []
            - kind: performer
              name: b
              for appliance: Sonos Bagno
              in groups: [players]
              triggers: []
              commands: []
            """,
        "sonos/wakeup.yaml": """\
            - kind: schedule
              name: block
              type: cron
              for performers:
                - a   # the first
                - b
              hour: 7
            - kind: schedule
              name: flow
              type: cron
              for performers: [a, b]
              hour: 8
            """,
    },
)


class TestTrim(Delete):
    FILES = TWO_PERFORMERS

    def test_a_name_goes_from_its_lists_in_their_style(self):
        status, _, err = self.homectl(
            "delete", "performer", "a", "--cascade", "--yes"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            "- kind: schedule\n"
            "  name: block\n"
            "  type: cron\n"
            "  for performers:\n"
            "    - b\n"
            "  hour: 7\n"
            "- kind: schedule\n"
            "  name: flow\n"
            "  type: cron\n"
            "  for performers: [b]\n"
            "  hour: 8\n",
            self.read("sonos/wakeup.yaml"),
        )
        # b is still in the group: it stays
        self.assertIsNotNone(self.loaded().group("players"))


class TestDocuments(Delete):
    FILES = dict(
        COMMENTED,
        **{
            "groups.yaml": """\
                kind: group
                name: x
                ---
                # y
                kind: group
                name: y
                ---
                - kind: group
                  name: z
                """
        },
    )

    def test_a_document_in_the_middle_goes_with_its_separator(self):
        status, _, err = self.homectl("delete", "group", "y")
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            "kind: group\nname: x\n---\n- kind: group\n  name: z\n",
            self.read("groups.yaml"),
        )
        self.assertEqual([], self.loaded().problems)
