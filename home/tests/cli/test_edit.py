# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl edit, with an editor that is a script changing the text."""

import os
import re
import shlex
import sys
import textwrap
from pathlib import Path
from unittest import mock

from home import configuration
from home.tests.cli.test_apply import COMMENTED
from home.tests.cli.test_get import Command

# The editor: replaces, in the file it's given, the text in the
# environment variable OLD with the one in NEW.
EDITOR = textwrap.dedent("""\
    import os, sys
    path = sys.argv[1]
    with open(path) as stream:
        text = stream.read()
    with open(path, "w") as stream:
        stream.write(text.replace(os.environ["OLD"], os.environ["NEW"]))
    """)


class Edit(Command):
    FILES = COMMENTED

    def setUp(self):
        super().setUp()
        self.editor = self.directory.root.parent / "editor.py"
        self.editor.write_text(EDITOR, encoding="utf-8")
        self.addCleanup(self.editor.unlink)

    def edit(self, old, new, *argv):
        editor = "{} {}".format(
            shlex.quote(sys.executable), shlex.quote(str(self.editor))
        )
        environment = {"VISUAL": editor, "OLD": old, "NEW": new}
        with mock.patch.dict(os.environ, environment):
            return self.homectl("edit", "appliance", "Sonos Bagno", *argv)

    def read(self, name):
        return (self.directory.root / name).read_text(encoding="utf-8")


class TestEdit(Edit):
    def test_only_what_changed_is_written(self):
        before = self.read("sonos/wakeup.yaml")
        status, out, err = self.edit("hour: 7", "hour: 8")
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            before.replace("hour: 7", "hour: 8"),
            self.read("sonos/wakeup.yaml"),
        )
        self.assertTrue(
            out.startswith("source: wrote sonos/wakeup.yaml (1 changed)\n")
        )

    def test_nothing_changed(self):
        status, out, _ = self.edit("not in the text", "")
        self.assertEqual((0, "source: nothing to change\n"), (status, out))

    def test_a_new_resource_goes_next_to_what_it_is_for(self):
        status, _, err = self.edit(
            "kind: appliance\nname: Sonos Bagno\n",
            "kind: performer\nname: pulsante\nrole: input\n"
            "for appliance: Sonos Bagno\n"
            "triggers: []\ncommands: []\n---\n"
            "kind: appliance\nname: Sonos Bagno\n",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertIn(
            "- kind: performer\n  name: pulsante\n",
            self.read("appliances.yaml"),
        )

    def test_taking_a_resource_out_doesnt_delete_it(self):
        status, _, err = self.edit("name: wake up", "name: wake up later")
        self.assertEqual(0, status)
        self.assertIn(
            "warning: schedule 'wake up' was taken out of the text, it isn't"
            " deleted: homectl delete schedule 'wake up' does\n",
            err,
        )
        loaded = configuration.load(self.directory.root)
        self.assertIsNotNone(loaded.schedule("wake up"))
        self.assertIsNotNone(loaded.schedule("wake up later"))

    def test_dry_run_writes_nothing(self):
        before = self.read("sonos/wakeup.yaml")
        status, out, _ = self.edit("hour: 7", "hour: 8", "--dry-run")
        self.assertEqual(0, status)
        self.assertIn("-  hour: 7\n+  hour: 8\n", out)
        self.assertEqual(before, self.read("sonos/wakeup.yaml"))


class TestRefused(Edit):
    def test_an_error_keeps_the_edited_text(self):
        before = self.read("sonos/wakeup.yaml")
        status, out, err = self.edit(
            "for groups:\n  - sound players commands for wakeup bath",
            "for groups:\n  - no such group",
        )
        self.assertEqual((1, ""), (status, out))
        self.assertIn("error: the change adds", err)
        self.assertEqual(before, self.read("sonos/wakeup.yaml"))
        kept = Path(re.search(r"the edited text is in (\S+):", err).group(1))
        self.addCleanup(kept.unlink)
        self.assertIn("- no such group", kept.read_text(encoding="utf-8"))

    def test_a_failing_editor_writes_nothing(self):
        before = self.read("sonos/wakeup.yaml")
        with mock.patch.dict(os.environ, {"VISUAL": "false"}):
            status, _, err = self.homectl("edit", "appliance", "Sonos Bagno")
        self.assertEqual(
            (1, "error: the editor exited with 1, nothing was written\n"),
            (status, err),
        )
        self.assertEqual(before, self.read("sonos/wakeup.yaml"))

    def test_an_appliance_that_doesnt_exist(self):
        status, _, err = self.homectl("edit", "appliance", "radio")
        self.assertEqual(
            (1, "error: appliance 'radio' not found\n"), (status, err)
        )
