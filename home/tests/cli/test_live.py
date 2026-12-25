# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl status, diff and get|describe --live, on a fake Redis."""

import datetime
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import redis

from home.cli import live, main
from home.configuration import load
from home.configuration.published import Published
from home.tests.configuration.test_configuration import (
    MANIFESTS,
    ConfigurationDirectory,
)

NOW = datetime.datetime(2026, 12, 23, 8, 0, tzinfo=datetime.timezone.utc)

INI = """\
[project]
project_dir = {root}
redis_host = 172.31.10.219
redis_port = 6379
my_node_name = brain
other_nodes_names = ws
"""


class FakeRedis:
    """The few commands homectl sends, on a dictionary."""

    def __init__(self, values=None, failing=False):
        self.values = dict(values or {})
        self.failing = failing

    def get(self, key):
        if self.failing:
            raise redis.ConnectionError(
                "Error 113 connecting to 172.31.10.219:6379. No route to host."
            )
        return self.values.get(key)


class Live(unittest.TestCase):
    """A configuration directory, its configuration.ini, and a Redis
    where the brain published it."""

    def setUp(self):
        self.directory = ConfigurationDirectory(MANIFESTS)
        self.addCleanup(self.directory.cleanup)
        self.root = self.directory.root
        self.ini = self.root / "configuration.ini"
        self.ini.write_text(INI.format(root=self.root))
        self.published = Published.of(load(self.root), self.root, "brain", NOW)
        self.redis = FakeRedis({"config:brain": self.published.to_json()})
        patcher = mock.patch(
            "home.cli.live.redis.Redis", side_effect=self._connect
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def _connect(self, host, port, **options):
        self.connected_to = (host, port)
        return self.redis

    def homectl(self, *argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        status = main(["--ini", str(self.ini)] + list(argv), stdout, stderr)
        return status, stdout.getvalue(), stderr.getvalue()

    def change_source(self):
        """Describe a group in the source, after the brain loaded it."""
        path = self.root / "sonos/bagno.yaml"
        path.write_text(
            path.read_text().replace(
                "name: sound players commands for wakeup bath\n",
                "name: sound players commands for wakeup bath\n"
                "description: the bathroom's\n",
                1,
            )
        )


class TestSettings(unittest.TestCase):
    def test_from_the_ini_the_options_name(self):
        with tempfile.TemporaryDirectory() as directory:
            ini = Path(directory, "brain.ini")
            ini.write_text(INI.format(root=directory))
            found = live.settings(str(ini), Path(directory))
        self.assertEqual(
            ("172.31.10.219", 6379), (found.server.host, found.server.port)
        )
        self.assertEqual(["brain", "ws"], found.nodes)
        self.assertEqual("brain", found.node)
        self.assertEqual(str(ini), found.ini)

    def test_the_password_comes_from_the_environment_only(self):
        with tempfile.TemporaryDirectory() as directory:
            ini = Path(directory, "brain.ini")
            ini.write_text(
                INI.format(root=directory) + "redis_password = in-the-file\n"
            )
            with mock.patch.dict("os.environ", {"REDIS_PASSWORD": "s3cret"}):
                found = live.settings(str(ini), Path(directory))
        self.assertEqual("s3cret", found.server.password)

    def test_without_a_configuration_ini(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(live.LiveError, "give --ini FILE"):
                live.settings(None, Path(directory))

    def test_without_redis_in_it(self):
        with tempfile.TemporaryDirectory() as directory:
            ini = Path(directory, "configuration.ini")
            ini.write_text("[project]\nproject_dir = /srv\n")
            with self.assertRaisesRegex(live.LiveError, "needs redis_host"):
                live.settings(str(ini), Path(directory))

    def test_an_ini_that_cant_be_read(self):
        with self.assertRaisesRegex(live.LiveError, "can't read"):
            live.settings("/nonexistent/brain.ini", Path("/"))


class TestStatus(Live):
    def test_a_node_in_sync_and_one_that_doesnt_publish(self):
        status, out, err = self.homectl("status")
        self.assertEqual((0, ""), (status, err))
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^source: .+ \(revision [0-9a-f]{12}\)$")
        self.assertEqual(
            ["NODE", "REVISION", "LOADED", "AUTOMATE-HOME", "STATUS"],
            lines[1].split(),
        )
        self.assertIn(self.published.revision[:12], lines[2])
        self.assertIn("2026-12-23 08:00:00+00:00", lines[2])
        self.assertTrue(lines[2].endswith("in sync"), lines[2])
        self.assertEqual(
            ["ws", "-", "-", "-", "not", "published"], lines[3].split()
        )
        self.assertEqual(("172.31.10.219", 6379), self.connected_to)

    def test_the_source_changed_since(self):
        self.change_source()
        status, out, err = self.homectl("status")
        self.assertEqual(0, status)
        self.assertTrue(out.splitlines()[2].endswith("source differs"))

    def test_a_listener_behind_the_brain(self):
        self.redis.values["config:ws"] = self.redis.values["config:brain"]
        self.change_source()
        newer = Published.of(load(self.root), self.root, "brain", NOW)
        self.redis.values["config:brain"] = newer.to_json()
        status, out, err = self.homectl("status")
        self.assertEqual(0, status)
        lines = out.splitlines()
        self.assertTrue(lines[2].endswith("in sync"), lines[2])
        self.assertTrue(lines[3].endswith("behind brain"), lines[3])

    def test_a_listener_in_sync_with_the_brain(self):
        self.redis.values["config:ws"] = self.redis.values["config:brain"]
        status, out, err = self.homectl("status")
        self.assertTrue(out.splitlines()[3].endswith("in sync"))

    def test_a_node_of_another_format(self):
        self.redis.values["config:ws"] = json.dumps({"format": 1})
        status, out, err = self.homectl("status")
        self.assertEqual(0, status)
        self.assertIn(
            "unreadable: can't read config:ws: published configuration of"
            " format 1",
            out.splitlines()[3],
        )

    def test_redis_not_answering(self):
        self.redis.failing = True
        status, out, err = self.homectl("status")
        self.assertEqual((1, ""), (status, out))
        self.assertEqual(
            "error: can't reach Redis at 172.31.10.219:6379 (from {}):"
            " Error 113 connecting to 172.31.10.219:6379. No route to host."
            " It answers only on the home network. If it asks for a password,"
            " set REDIS_PASSWORD.\n".format(self.ini),
            err,
        )


class TestDiff(Live):
    def test_the_same(self):
        status, out, err = self.homectl("diff")
        self.assertEqual((0, ""), (status, out))
        self.assertRegex(err, r"^no differences: live: brain \(revision")

    def test_a_resource_changed(self):
        self.change_source()
        status, out, err = self.homectl("diff")
        self.assertEqual((1, ""), (status, err))
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^--- live: brain \(revision \w{12},")
        self.assertRegex(lines[1], r"^\+\+\+ source: .+ \(revision \w{12}\)$")
        self.assertEqual(
            [
                "changed group/sound players commands for wakeup bath",
                "--- live: sonos/bagno.yaml:1",
                "+++ source: sonos/bagno.yaml:1",
                "@@ -1,3 +1,3 @@",
                " kind: group",
                " name: sound players commands for wakeup bath",
                "-description: null",
                "+description: the bathroom's",
            ],
            lines[2:],
        )

    def test_names_added_and_removed(self):
        (self.root / "sonos/wakeup.yaml").unlink()
        (self.root / "luci.yaml").write_text(
            "kind: appliance\nname: luce sala\ntype: light\n"
            "collection: Lights\n"
        )
        status, out, err = self.homectl("diff", "--names")
        self.assertEqual(1, status)
        self.assertEqual(
            [
                "A appliance/luce sala",
                "D schedule/turn sonos off after 1 hours",
                "D schedule/wake up",
            ],
            out.splitlines()[2:],
        )

    def test_the_addresses_changed(self):
        addresses = self.root / "addresses.yaml"
        addresses.write_text(
            addresses.read_text() + "lifx:\n  luce_sala: d0:73:d5:00:00:01\n"
        )
        status, out, err = self.homectl("diff", "--names")
        self.assertEqual(1, status)
        self.assertEqual(["M addresses"], out.splitlines()[2:])

    def test_redis_not_answering(self):
        self.redis.failing = True
        status, out, err = self.homectl("diff")
        self.assertEqual((2, ""), (status, out))
        self.assertIn("It answers only on the home network.", err)

    def test_a_node_that_published_nothing(self):
        status, out, err = self.homectl("diff", "--node", "ws")
        self.assertEqual(2, status)
        self.assertEqual(
            "error: ws published no configuration in Redis at"
            " 172.31.10.219:6379: is it running an automate-home that"
            " publishes it?\n",
            err,
        )


class TestLiveReads(Live):
    def test_get_lists_what_the_brain_runs(self):
        self.change_source()
        (self.root / "sonos/wakeup.yaml").unlink()
        status, out, err = self.homectl("get", "schedules", "--live")
        self.assertEqual((0, ""), (status, err))
        lines = out.splitlines()
        self.assertEqual(
            "live: brain (revision {}, loaded 2026-12-23 08:00:00+00:00)".format(
                self.published.revision[:12]
            ),
            lines[0],
        )
        # as written: the order homectl get gives from the files
        self.assertEqual(
            ["wake up", "turn sonos off after 1 hours"],
            [line.split("  ")[0] for line in lines[2:]],
        )

    def test_get_yaml_of_what_the_brain_runs(self):
        self.change_source()
        status, out, err = self.homectl(
            "get",
            "group",
            "sound players commands for wakeup bath",
            "--live",
            "-o",
            "yaml",
        )
        self.assertEqual(0, status)
        self.assertIn("# sonos/bagno.yaml:1\n", out)
        self.assertIn("description: null\n", out)

    def test_describe_shows_where_each_piece_is_written(self):
        status, out, err = self.homectl(
            "describe", "appliance", "Sonos Bagno", "--live"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertTrue(out.startswith("live: brain (revision "))
        self.assertIn("Source:      appliances.yaml:1", out)
        self.assertIn("sonos/bagno.yaml", out)

    def test_another_node(self):
        self.redis.values["config:ws"] = self.redis.values["config:brain"]
        status, out, err = self.homectl(
            "get", "groups", "--live", "--node", "ws"
        )
        self.assertEqual(0, status)

    def test_types_dont_come_from_a_node(self):
        for argv in (
            ("get", "types", "--live"),
            ("describe", "type", "light", "--live"),
        ):
            status, out, err = self.homectl(*argv)
            self.assertEqual((1, ""), (status, out), argv)
            self.assertIn("come from automate-home", err)

    def test_a_record_not_rebuilding_to_its_revision(self):
        data = json.loads(self.redis.values["config:brain"])
        data["revision"] = "0" * 64
        self.redis.values["config:brain"] = json.dumps(data)
        status, out, err = self.homectl("get", "groups", "--live")
        self.assertEqual(0, status)
        self.assertRegex(
            err,
            r"^warning: config:brain rebuilds to revision \w{12}, not to the"
            r" 000000000000 it published\n$",
        )

    def test_without_a_configuration_ini(self):
        self.ini.unlink()
        status, out, err = self.homectl("get", "groups", "--live")
        self.assertEqual(1, status)
        self.assertIn("can't read", err)
