# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import importlib.metadata
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from home.cli import main, target
from home.configuration.loader import _Loader
from home.tests.configuration.test_configuration import (
    MANIFESTS,
    ConfigurationDirectory,
)

PROBLEM = {"broken.yaml": """\
        - kind: performer
          name: orphan
          for appliance: nobody
          triggers: []
          commands: []
        """}


class Command(unittest.TestCase):
    """Runs homectl on a configuration directory."""

    FILES = MANIFESTS

    def setUp(self):
        self.directory = ConfigurationDirectory(self.FILES)
        self.addCleanup(self.directory.cleanup)

    def homectl(self, *argv, config=True):
        stdout, stderr = io.StringIO(), io.StringIO()
        if config:
            argv = ("--config", str(self.directory.root)) + argv
        status = main(list(argv), stdout, stderr)
        return status, stdout.getvalue(), stderr.getvalue()


class TestGetResources(Command):
    def test_a_table_starts_with_its_source(self):
        status, out, err = self.homectl("get", "appliances")
        self.assertEqual(status, 0)
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^source: .+ \(revision [0-9a-f]{12}\)$")
        self.assertEqual(
            lines[1].split(), ["NAME", "TYPE", "COLLECTION", "SOURCE"]
        )
        self.assertEqual(
            lines[2].split(),
            [
                "Sonos",
                "Bagno",
                "sound.player",
                "Sound",
                "Players",
                "appliances.yaml:1",
            ],
        )
        self.assertEqual(err, "")

    def test_singular_and_plural(self):
        self.assertEqual(
            self.homectl("get", "appliance")[1],
            self.homectl("get", "appliances")[1],
        )

    def test_names(self):
        status, out, err = self.homectl("get", "performers", "-o", "names")
        self.assertEqual(out, "sonos commands bath\nsonos triggers bath\n")
        self.assertTrue(err.startswith("source: "))

    def test_one_resource_as_yaml_reads_back(self):
        status, out, _ = self.homectl(
            "get", "performer", "sonos triggers bath", "-o", "yaml"
        )
        self.assertEqual(status, 0)
        self.assertTrue(out.startswith("# source: "))
        self.assertIn("# sonos/bagno.yaml:", out)
        self.assertIn("- !knx_plugin.trigger.dpt_switch.On", out)
        (document,) = yaml.load_all(out, Loader=_Loader)
        self.assertEqual(document["kind"], "performer")
        self.assertEqual(
            document["triggers"][0].value["addresses"][0].tag, "address"
        )

    def test_many_resources_as_yaml(self):
        out = self.homectl("get", "schedules", "-o", "yaml")[1]
        names = [d["name"] for d in yaml.load_all(out, Loader=_Loader)]
        self.assertEqual(names, ["wake up", "turn sonos off after 1 hours"])

    def test_json(self):
        status, out, err = self.homectl("get", "groups", "-o", "json")
        self.assertEqual(
            json.loads(out),
            [
                {
                    "kind": "group",
                    "name": "sound players commands for wakeup bath",
                    "description": None,
                }
            ],
        )
        self.assertTrue(err.startswith("source: "))

    def test_performer_table(self):
        out = self.homectl("get", "performers")[1].splitlines()
        self.assertEqual(
            out[1].split(),
            [
                "NAME",
                "ROLE",
                "APPLIANCE",
                "GROUPS",
                "TRIGGERS",
                "COMMANDS",
                "SOURCE",
            ],
        )
        self.assertRegex(
            out[3],
            r"^sonos triggers bath +Sonos Bagno +1 +0 +sonos/bagno.yaml:",
        )

    def test_group_table(self):
        out = self.homectl("get", "groups")[1]
        self.assertIn("sound players commands for wakeup bath  1", out)

    def test_schedule_table(self):
        out = self.homectl("get", "schedules")[1].splitlines()
        self.assertEqual(
            out[2].split("  ")[0:1] + out[2].split()[2:3],
            ["wake up", "cron"],
        )
        self.assertIn("sonos commands bath", out[3])


class TestFilters(Command):
    def names(self, *argv):
        status, out, err = self.homectl(*argv, "-o", "names")
        self.assertEqual(status, 0, err)
        return out.splitlines()

    def test_by_type(self):
        self.assertEqual(
            self.names("get", "appliances", "--type", "sound"),
            ["Sonos Bagno"],
        )
        self.assertEqual(
            self.names("get", "schedules", "--type", "protocol.delay"),
            ["turn sonos off after 1 hours"],
        )

    def test_by_collection(self):
        self.assertEqual(
            self.names("get", "appliances", "--collection", "Lights"),
            ["luce bagno"],
        )
        self.assertEqual(
            self.names("get", "performers", "--collection", "Lights"), []
        )

    def test_around_an_appliance(self):
        self.assertEqual(
            self.names("get", "performers", "--appliance", "Sonos Bagno"),
            ["sonos commands bath", "sonos triggers bath"],
        )
        self.assertEqual(
            self.names("get", "groups", "--appliance", "Sonos Bagno"),
            ["sound players commands for wakeup bath"],
        )
        self.assertEqual(
            self.names("get", "schedules", "--appliance", "Sonos Bagno"),
            ["wake up", "turn sonos off after 1 hours"],
        )
        self.assertEqual(
            self.names("get", "groups", "--appliance", "luce bagno"), []
        )

    def test_nothing_found(self):
        status, out, err = self.homectl(
            "get", "appliances", "--collection", "Terrazzo"
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(1, len(out.splitlines()), out)
        self.assertTrue(out.startswith("source: "), out)
        self.assertEqual(
            err, "no appliances found with --collection 'Terrazzo'\n"
        )

    def test_nothing_found_in_other_outputs(self):
        for form, expected in (("yaml", 1), ("json", 1), ("names", 0)):
            with self.subTest(form=form):
                status, out, err = self.homectl(
                    "get", "groups", "--appliance", "luce bagno", "-o", form
                )
                self.assertEqual(status, 0, err)
                self.assertEqual(expected, len(out.splitlines()), out)
                self.assertTrue(
                    err.endswith(
                        "no groups found with --appliance 'luce bagno'\n"
                    ),
                    err,
                )

    def test_a_filter_a_kind_has_not(self):
        status, out, err = self.homectl("get", "groups", "--type", "x")
        self.assertEqual(status, 1)
        self.assertEqual(err, "error: groups can't be filtered by --type\n")


class TestErrors(Command):
    def test_unknown_kind(self):
        status, _, err = self.homectl("get", "collections")
        self.assertEqual(status, 1)
        self.assertIn("unknown kind 'collections'", err)

    def test_not_found(self):
        status, out, err = self.homectl("get", "appliance", "nobody")
        self.assertEqual((status, out), (1, ""))
        self.assertEqual(err, "error: appliance 'nobody' not found\n")

    def test_not_a_directory(self):
        stderr = io.StringIO()
        status = main(
            ["--config", "/nonexistent", "get", "groups"],
            io.StringIO(),
            stderr,
        )
        self.assertEqual(status, 1)
        self.assertEqual(
            stderr.getvalue(), "error: /nonexistent is not a directory\n"
        )


class TestProblems(Command):
    FILES = dict(MANIFESTS, **PROBLEM)

    def test_are_warned_about(self):
        status, out, err = self.homectl("get", "performers", "-o", "names")
        self.assertEqual(status, 0)
        self.assertIn("orphan", out)
        self.assertRegex(
            err,
            r"warning: the configuration has 1 problem, the first is"
            r" broken.yaml:1: performer 'orphan' is for appliance 'nobody'",
        )


class TestAutomateHome(Command):
    def test_types(self):
        status, out, err = self.homectl(
            "get", "types", "--type", "sound", config=False
        )
        self.assertEqual(status, 0)
        lines = out.splitlines()
        self.assertTrue(lines[0].startswith("source: automate-home "))
        self.assertEqual(lines[2].split()[0], "sound.player")

    def test_a_type_with_its_contract(self):
        out = self.homectl(
            "get", "type", "sensor.motion", "-o", "json", config=False
        )[1]
        (document,) = json.loads(out)
        self.assertEqual(document["initial"], "Missed")
        self.assertEqual(sorted(document["states"]), ["Missed", "Spotted"])

    def test_events(self):
        out = self.homectl("get", "events", config=False)[1]
        self.assertRegex(out, r"home\.event\.presence\.Event +On, Off\n")
        self.assertRegex(out, r"sound\.player\.event\.volume\.Event +int\n")

    def test_an_enum_event_as_json(self):
        out = self.homectl(
            "get",
            "event",
            "home.event.presence.Event",
            "-o",
            "json",
            config=False,
        )[1]
        self.assertEqual(
            json.loads(out),
            [
                {
                    "kind": "event",
                    "name": "home.event.presence.Event",
                    "values": ["On", "Off"],
                }
            ],
        )

    def test_an_event_as_yaml(self):
        out = self.homectl(
            "get",
            "event",
            "sound.player.event.volume.Event",
            "-o",
            "yaml",
            config=False,
        )[1]
        self.assertIn("value: int", out)


class TestHeader(unittest.TestCase):
    def test_automate_home_not_installed(self):
        with mock.patch(
            "importlib.metadata.version",
            side_effect=importlib.metadata.PackageNotFoundError,
        ):
            self.assertEqual(
                target.automate_home_header(),
                "source: automate-home (not installed)",
            )


class TestDiscovery(unittest.TestCase):
    def setUp(self):
        self.directory = ConfigurationDirectory(MANIFESTS)
        self.addCleanup(self.directory.cleanup)

    def names(self, argv, environ, cwd):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(os.environ, environ, clear=True),
            mock.patch("pathlib.Path.cwd", return_value=Path(cwd)),
        ):
            status = main(
                argv + ["get", "groups", "-o", "names"], stdout, stderr
            )
        return status, stdout.getvalue(), stderr.getvalue()

    def test_the_environment(self):
        status, out, _ = self.names(
            [], {"HOMECTL_CONFIG": str(self.directory.root)}, "/"
        )
        self.assertEqual(out, "sound players commands for wakeup bath\n")

    def test_the_current_directory(self):
        status, out, _ = self.names([], {}, self.directory.root)
        self.assertEqual(out, "sound players commands for wakeup bath\n")

    def test_an_ini_file(self):
        with tempfile.TemporaryDirectory() as cwd:
            ini = Path(cwd, "configuration.ini")
            ini.write_text(
                "[project]\nproject_dir = {}\n".format(self.directory.root)
            )
            status, out, _ = self.names([], {}, cwd)
            self.assertEqual(out, "sound players commands for wakeup bath\n")
            status, out, _ = self.names(["--ini", str(ini)], {}, "/")
            self.assertEqual(out, "sound players commands for wakeup bath\n")

    def test_the_options_after_the_command(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        status = main(
            [
                "get",
                "groups",
                "-o",
                "names",
                "--config",
                str(self.directory.root),
            ],
            stdout,
            stderr,
        )
        self.assertEqual(status, 0)
        self.assertEqual(
            stdout.getvalue(), "sound players commands for wakeup bath\n"
        )

    def test_an_ini_file_without_a_project_dir(self):
        with tempfile.TemporaryDirectory() as cwd:
            ini = Path(cwd, "other.ini")
            ini.write_text("[webserver]\ndir = /tmp\n")
            status, _, err = self.names(["--ini", str(ini)], {}, cwd)
        self.assertEqual(status, 1)
        self.assertIn("has no project_dir in its [project] section", err)

    def test_an_ini_file_that_is_missing(self):
        status, _, err = self.names(["--ini", "/nonexistent.ini"], {}, "/")
        self.assertEqual(status, 1)
        self.assertIn("can't read /nonexistent.ini", err)
