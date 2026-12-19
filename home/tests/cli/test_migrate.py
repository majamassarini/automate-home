# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""homectl migrate, on the legacy example of
:mod:`home.tests.configuration.test_configuration`."""

import tempfile
from pathlib import Path

from home import configuration
from home.tests.cli.test_get import Command
from home.tests.configuration.test_configuration import LEGACY, MANIFESTS


class Migrate(Command):
    FILES = dict(
        LEGACY,
        **{
            "README.md": "the home\n",
            "performer/vento.yaml.disabled": "- !Performer\n",
        },
    )

    def setUp(self):
        super().setUp()
        self._new = tempfile.TemporaryDirectory()
        self.addCleanup(self._new.cleanup)
        self.new = Path(self._new.name) / "new"

    def migrate(self):
        return self.homectl("migrate", "--to", str(self.new))


class TestMigrate(Migrate):
    def test_the_same_configuration_as_resources(self):
        status, out, err = self.migrate()
        self.assertEqual((0, ""), (status, err))
        old = configuration.load(self.directory.root)
        new = configuration.load(self.new)
        self.assertEqual([], new.problems)
        self.assertEqual(old.revision, new.revision)
        self.assertEqual(
            [
                "{}: 2 files for the appliances, 0 files shared".format(
                    self.new
                ),
                "revision {} unchanged".format(old.revision[:12]),
                "not migrated, move them yourself:",
                "  README.md",
                "  performer/vento.yaml.disabled",
            ],
            out.splitlines(),
        )

    def test_one_file_for_each_appliance(self):
        self.migrate()
        self.assertEqual(
            [
                "addresses.yaml",
                "appliances/Lights/luce bagno.yaml",
                "appliances/Sound Players/Sonos Bagno.yaml",
                "secrets.yaml",
            ],
            sorted(
                p.relative_to(self.new).as_posix()
                for p in self.new.rglob("*")
                if p.is_file()
            ),
        )
        bagno = (
            self.new / "appliances/Sound Players/Sonos Bagno.yaml"
        ).read_text()
        self.assertIn(
            "- kind: performer\n"
            '  name: "sonos commands bath"\n'
            '  for appliance: "Sonos Bagno"\n'
            "  in groups: [sound players commands for wakeup bath]\n",
            bagno,
        )
        self.assertIn(
            "- kind: schedule\n"
            '  name: "turn sonos off after 1 hours"\n'
            "  type: protocol.delay.own_events\n"
            "  for performers: [sonos commands bath]\n",
            bagno,
        )

    def test_a_directory_that_isnt_empty(self):
        self.new.mkdir()
        (self.new / "here.yaml").write_text("[]\n")
        status, out, err = self.migrate()
        self.assertEqual(
            (1, "", "error: {} isn't empty\n".format(self.new)),
            (status, out, err),
        )


class TestMigrateResources(Migrate):
    FILES = MANIFESTS

    def test_a_configuration_already_in_resources(self):
        status, out, err = self.migrate()
        self.assertEqual(1, status)
        self.assertEqual(
            "error: {} isn't in the legacy layout\n".format(
                self.directory.root
            ),
            err,
        )
        self.assertFalse(self.new.exists())
