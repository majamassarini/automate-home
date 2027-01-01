# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl propose roles and homectl set role, on the build tests'
configuration: 'comando luce bagno' has commands only, 'pulsante bagno'
triggers only."""

from unittest import mock

from home.configuration.resource import Role
from home.configuration.writer import Changes, WriteError
from home.tests.cli.test_messages import Messages


class TestProposeRoles(Messages):
    def test_the_table_proposes_a_role_for_each_performer(self):
        status, out, err = self.homectl("propose", "roles")
        self.assertEqual((0, ""), (status, err))
        lines = out.splitlines()
        self.assertEqual(
            ["PERFORMER", "APPLIANCE", "ROLE", "SURE", "WHY", "SOURCE"],
            lines[1].split(),
        )
        self.assertRegex(
            lines[2], r"^comando luce bagno +luce bagno +main +yes "
        )
        self.assertRegex(lines[3], r"^pulsante bagno +luce bagno +input +yes ")
        self.assertEqual(
            "source: 2 performers without a role, 0 to check", lines[-1]
        )

    def test_only_one_appliance(self):
        status, out, _ = self.homectl(
            "propose", "roles", "--appliance", "luce bagno"
        )
        self.assertEqual(0, status)
        self.assertIn("comando luce bagno", out)

    def test_an_unknown_appliance(self):
        status, _, err = self.homectl(
            "propose", "roles", "--appliance", "luce cucina"
        )
        self.assertEqual(
            (1, "error: appliance 'luce cucina' not found\n"), (status, err)
        )

    def test_write_writes_the_sure_roles_after_the_name(self):
        status, out, err = self.homectl("propose", "roles", "--write")
        self.assertEqual((0, ""), (status, err))
        self.assertIn("source: wrote bagno.yaml (2 changed)\n", out)
        self.assertIn(
            "  name: comando luce bagno\n  role: main\n  for appliance:",
            self.read(),
        )
        self.assertEqual(Role.MAIN, self.performer("comando luce bagno").role)
        self.assertEqual(Role.INPUT, self.performer("pulsante bagno").role)
        _, out, _ = self.homectl("propose", "roles")
        self.assertTrue(out.endswith("source: every performer has a role\n"))

    def test_dry_run_writes_nothing(self):
        before = self.read()
        status, out, _ = self.homectl(
            "propose", "roles", "--write", "--dry-run"
        )
        self.assertEqual(0, status)
        self.assertIn("+  role: main", out)
        self.assertEqual(before, self.read())


class TestSetRole(Messages):
    def test_it_writes_the_role(self):
        status, _, err = self.homectl(
            "set", "role", "pulsante bagno", "action"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(Role.ACTION, self.performer("pulsante bagno").role)

    def test_it_changes_a_written_role(self):
        self.homectl("set", "role", "pulsante bagno", "action")
        self.homectl("set", "role", "pulsante bagno", "input")
        self.assertEqual(Role.INPUT, self.performer("pulsante bagno").role)
        self.assertEqual(1, self.read().count("role:"))

    def test_a_role_its_contents_forbid_is_not_written(self):
        before = self.read()
        status, _, err = self.homectl("set", "role", "pulsante bagno", "main")
        self.assertEqual(1, status)
        self.assertIn("nothing was written", err)
        self.assertIn("[role]", err)
        self.assertEqual(before, self.read())

    def test_an_unknown_performer(self):
        status, _, err = self.homectl(
            "set", "role", "pulsante cucina", "input"
        )
        self.assertEqual(
            (1, "error: performer 'pulsante cucina' not found\n"),
            (status, err),
        )


class TestNoConfiguration(Messages):
    def test_propose_and_set_need_a_configuration(self):
        missing = str(self.directory.root / "missing")
        for argv in (("propose", "roles"), ("set", "role", "p", "main")):
            status, _, err = self.homectl(
                "--config", missing, *argv, config=False
            )
            self.assertEqual(1, status)
            self.assertTrue(err.startswith("error: "), err)

    def test_a_change_that_cant_be_written(self):
        with mock.patch.object(
            Changes, "setting", side_effect=WriteError("not writable")
        ):
            status, _, err = self.homectl(
                "set", "role", "pulsante bagno", "input"
            )
        self.assertEqual((1, "error: not writable\n"), (status, err))
