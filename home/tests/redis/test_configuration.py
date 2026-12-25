# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""The configuration a node loaded, published in Redis."""

import asyncio
import datetime
import json
import unittest
from unittest import mock

import redis.asyncio as aioredis

from home.redis.server import Server
from home import configuration
from home.configuration.published import FORMAT, Published, key
from home.redis.configuration import (
    publish,
    publish_at_startup,
    start_publishing,
)
from home.tests.configuration.test_configuration import (
    MANIFESTS,
    ConfigurationDirectory,
)

NOW = datetime.datetime(2026, 12, 23, 8, 0, tzinfo=datetime.timezone.utc)


class FakeRedis(object):
    """What a node writes to Redis, kept; an error when told to fail."""

    def __init__(self, failing=False):
        self.failing = failing
        self.values = {}
        self.notices = []
        self.closed = False

    async def set(self, name, value):
        if self.failing:
            raise aioredis.ConnectionError("Error 111 connecting")
        self.values[name] = value

    async def publish(self, channel, message):
        self.notices.append((channel, message))

    async def aclose(self):
        self.closed = True


class Loaded(unittest.TestCase):
    def setUp(self):
        directory = ConfigurationDirectory(MANIFESTS)
        self.addCleanup(directory.cleanup)
        self.root = directory.root
        self.configuration = configuration.load(self.root)
        self.published = Published.of(
            self.configuration, self.root, "brain", NOW
        )


class TestPublished(Loaded):
    def test_what_it_holds(self):
        published = self.published
        self.assertEqual("config:brain", published.key)
        self.assertEqual(self.configuration.revision, published.revision)
        self.assertEqual(self.configuration.dump(), published.resources)
        self.assertEqual(self.configuration.addresses, published.addresses)
        self.assertEqual(
            ["appliances.yaml", "sonos/bagno.yaml", "sonos/wakeup.yaml"],
            published.files,
        )
        self.assertEqual(str(self.root), published.directory)
        self.assertEqual("2026-12-23T08:00:00+00:00", published.loaded_at)
        self.assertIn("automate-home", published.versions)
        self.assertEqual(FORMAT, published.format)

    def test_a_fingerprint_per_appliance_of_a_known_type(self):
        self.assertEqual(
            ["Sonos Bagno", "luce bagno"], sorted(self.published.contracts)
        )
        self.assertRegex(
            self.published.contracts["Sonos Bagno"], "^[0-9a-f]+$"
        )

    def test_its_revision_is_the_one_of_what_it_holds(self):
        loaded = json.loads(self.published.to_json())
        data = json.dumps(
            {
                "resources": loaded["resources"],
                "addresses": loaded["addresses"],
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        import hashlib

        self.assertEqual(
            self.published.revision,
            hashlib.sha256(data.encode("utf-8")).hexdigest(),
        )

    def test_it_reads_back(self):
        self.assertEqual(
            self.published, Published.from_json(self.published.to_json())
        )

    def test_another_format_isnt_read(self):
        data = json.loads(self.published.to_json())
        data["format"] = FORMAT + 1
        with self.assertRaisesRegex(
            ValueError,
            "of format {}, this automate-home reads format {}".format(
                FORMAT + 1, FORMAT
            ),
        ):
            Published.from_json(json.dumps(data))

    def test_it_rebuilds_the_configuration_it_was_made_of(self):
        rebuilt = Published.from_json(self.published.to_json()).configuration()
        self.assertEqual(self.configuration.dump(), rebuilt.dump())
        self.assertEqual(self.configuration.revision, rebuilt.revision)
        self.assertEqual(
            [str(p.source) for p in self.configuration.performers],
            [str(p.source) for p in rebuilt.performers],
        )

    def test_it_rebuilds_in_the_order_the_files_give(self):
        directory = ConfigurationDirectory(
            {
                "b.yaml": "kind: group\nname: alfa\n",
                "a.yaml": "- kind: group\n  name: zulu\n"
                "- kind: group\n  name: bravo\n",
            }
        )
        self.addCleanup(directory.cleanup)
        loaded = configuration.load(directory.root)
        published = Published.of(loaded, directory.root, "brain", NOW)
        rebuilt = Published.from_json(published.to_json()).configuration()
        self.assertEqual(
            ["zulu", "bravo", "alfa"], [g.name for g in loaded.groups]
        )
        self.assertEqual(
            [g.name for g in loaded.groups], [g.name for g in rebuilt.groups]
        )

    def test_a_resource_without_a_source_comes_last(self):
        data = json.loads(self.published.to_json())
        del data["sources"]["appliance/Sonos Bagno"]
        rebuilt = Published.from_json(json.dumps(data)).configuration()
        self.assertEqual(
            ["luce bagno", "Sonos Bagno"],
            [a.name for a in rebuilt.appliances],
        )
        self.assertEqual(
            "config:brain:0", str(rebuilt.appliance("Sonos Bagno").source)
        )
        self.assertEqual(self.published.revision, rebuilt.revision)

    def test_the_key_of_a_node(self):
        self.assertEqual("config:ws", key("ws"))


class TestPublish(Loaded):
    def test_the_record_under_its_key_and_the_revision_on_its_channel(self):
        client = FakeRedis()
        asyncio.run(publish(client, self.published))
        self.assertEqual(
            self.published, Published.from_json(client.values["config:brain"])
        )
        self.assertEqual(
            [("config:brain", self.published.revision)], client.notices
        )

    def run_at_startup(self, client):
        with mock.patch(
            "home.redis.server.aioredis.Redis", return_value=client
        ) as redis:
            published = asyncio.run(
                publish_at_startup(
                    Server("redis", 6379, "s3cret"), lambda: self.published
                )
            )
        redis.assert_called_once_with(
            host="redis", port=6379, password="s3cret", decode_responses=True
        )
        return published

    def test_at_startup(self):
        client = FakeRedis()
        with self.assertLogs("home.redis.configuration", "INFO") as logs:
            self.assertTrue(self.run_at_startup(client))
        self.assertIn(
            "published the configuration of brain under config:brain",
            logs.output[0],
        )
        self.assertTrue(client.closed)

    def test_redis_not_answering_doesnt_stop_the_node(self):
        client = FakeRedis(failing=True)
        with self.assertLogs("home.redis.configuration", "ERROR") as logs:
            self.assertFalse(self.run_at_startup(client))
        self.assertIn(
            "could not publish the configuration of brain (revision {}) in Redis"
            " at redis:6379: Error 111 connecting".format(
                self.published.revision[:12]
            ),
            logs.output[0],
        )
        self.assertTrue(client.closed)
        self.assertEqual([], client.notices)


class TestStartPublishing(Loaded):
    def test_a_task_of_the_loop_publishes_what_was_loaded(self):
        client = FakeRedis()
        loop = asyncio.new_event_loop()
        self.addCleanup(loop.close)
        with mock.patch(
            "home.redis.server.aioredis.Redis", return_value=client
        ):
            task = start_publishing(
                loop,
                Server("redis", 6379, ""),
                self.configuration,
                self.root,
                "brain",
            )
            self.assertEqual("publish configuration", task.get_name())
            self.assertTrue(loop.run_until_complete(task))
        published = Published.from_json(client.values["config:brain"])
        self.assertEqual(self.configuration.revision, published.revision)
        self.assertEqual(str(self.root), published.directory)
