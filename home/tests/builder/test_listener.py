# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""A listener following the configuration the brain publishes, on an
in-memory Redis."""

import asyncio
import datetime
import json
import threading
import unittest
from unittest import mock

import redis.asyncio as aioredis

import home
from home.builder.listener.brain import Brain
from home.configuration import load
from home.configuration.published import Published
from home.redis.memory import Memory, PubSub
from home.tests.configuration.test_configuration import (
    ConfigurationDirectory,
)

NOW = datetime.datetime(2026, 12, 24, 8, 0, tzinfo=datetime.timezone.utc)

LIGHT = """\
        - kind: appliance
          name: {}
          type: light
          collection: Lights
"""

HOME = """\
        - kind: performer
          name: comando luce bagno
          for appliance: luce bagno
          triggers: []
          commands: []
        - kind: schedule
          name: alba
          type: sun.sunrise
          for performers: [comando luce bagno]
          notify more events: []
          latitude: !secret latitude
          longitude: !secret longitude
          elevation: 0
"""


def files(*lights):
    """A configuration with these lights, a performer and a schedule
    using secrets."""
    return {"luci.yaml": "".join(LIGHT.format(name) for name in lights) + HOME}


ALL = files("luce bagno", "luce cucina")
WITHOUT_CUCINA = files("luce bagno")


def latitude(resources):
    (alba,) = resources.brain_scheduler_triggers_named("alba")
    return str(alba._observer.lat)


class FakeGateway(object):
    """The Redis gateway of a listener, recording what is done with it."""

    def __init__(self, home):
        self.home = home
        self.connected = self.closed = False
        self.tasks_created = 0

    async def connect(self):
        self.connected = True

    async def close(self):
        self.closed = True

    def create_tasks(self, loop, on_appliance, on_performer):
        self.tasks_created += 1


class Configurations(object):
    """Configuration directories, published as the brain publishes them."""

    def __init__(self, test):
        self._test = test

    def published(self, files, node="brain"):
        directory = ConfigurationDirectory(files)
        self._test.addCleanup(directory.cleanup)
        configuration = load(directory.root)
        return Published.from_json(
            Published.of(configuration, directory.root, node, NOW).to_json()
        )


class TestBrain(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = Memory()
        self.brain = Brain(self.store.client, "brain", retry_seconds=0)
        self.revisions = self.brain.revisions()
        self.first = Configurations(self).published(ALL)
        self.second = Configurations(self).published(WITHOUT_CUCINA)

    async def publish(self, published):
        await home.redis.configuration.publish(self.store.client(), published)

    async def next(self):
        return await asyncio.wait_for(self.revisions.__anext__(), 2)

    async def test_it_waits_for_the_brain_to_publish(self):
        with self.assertLogs("home.builder.listener.brain", "INFO") as logs:
            waiting = asyncio.create_task(self.next())
            await asyncio.sleep(0.05)
        self.assertFalse(waiting.done())
        self.assertIn(
            "waiting for brain to publish its configuration under"
            " config:brain",
            logs.output[0],
        )
        await self.publish(self.first)
        self.assertEqual(self.first, await waiting)

    async def test_each_revision_once(self):
        await self.publish(self.first)
        self.assertEqual(self.first.revision, (await self.next()).revision)
        await self.publish(self.first)  # the brain restarted, same files
        await self.publish(self.second)
        self.assertEqual(self.second.revision, (await self.next()).revision)

    async def test_a_record_it_cant_read(self):
        await self.publish(self.first)
        await self.next()
        waiting = asyncio.create_task(self.next())
        data = json.loads(self.second.to_json())
        data["format"] = 1
        with self.assertLogs("home.builder.listener.brain", "ERROR") as logs:
            self.store.values["config:brain"] = json.dumps(data)
            await self.store.client().publish("config:brain", "x")
            await asyncio.sleep(0.05)
        self.assertIn("can't read config:brain", logs.output[0])
        self.assertFalse(waiting.done())
        await self.publish(self.second)
        self.assertEqual(self.second.revision, (await waiting).revision)

    async def test_redis_going_away(self):
        await self.publish(self.first)
        subscribe = PubSub.subscribe
        failures = [aioredis.ConnectionError("Error 111 connecting")] * 2

        async def failing_twice(pubsub, channel):
            if failures:
                raise failures.pop()
            await subscribe(pubsub, channel)

        with (
            mock.patch.object(PubSub, "subscribe", failing_twice),
            self.assertLogs("home.builder.listener.brain", "ERROR") as logs,
        ):
            self.assertEqual(self.first, await self.next())
        self.assertEqual(2, len(logs.output))
        self.assertIn("lost Redis following config:brain", logs.output[0])


class TestBrainResources(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = Memory()
        self.configurations = Configurations(self)
        self.secrets = ConfigurationDirectory({})
        self.addCleanup(self.secrets.cleanup)
        (self.secrets.root / "secrets.yaml").write_text(
            "latitude: 45.5\nlongitude: 9.2\n"
        )
        self.gateways = []
        self.loads = []
        self.resources = self.make(self.secrets.root)
        self.addAsyncCleanup(self.resources.stop)

    def make(self, secrets):
        resources = home.builder.listener.BrainResources(
            secrets,
            home.redis.server.Server("redis", 6379, ""),
            "ws",
            ["brain"],
            "brain",
        )
        resources._connect = self.store.client
        resources._brain = Brain(self.store.client, "brain", retry_seconds=0)
        resources._gateway = self.gateway
        return resources

    def gateway(self, myhome):
        self.gateways.append(FakeGateway(myhome))
        return self.gateways[-1]

    async def on_loaded(self, resources):
        resources.redis_gateway.create_tasks(None, None, None)
        self.loads.append(
            sorted(
                appliance.name
                for collection in resources.appliances.values()
                for appliance in collection
            )
        )

    async def publish(self, files):
        published = self.configurations.published(files)
        await home.redis.configuration.publish(self.store.client(), published)
        return published

    async def wait_for_loads(self, number):
        for _ in range(200):
            if len(self.loads) >= number:
                return
            await asyncio.sleep(0.01)
        self.fail("{} loads, not {}".format(len(self.loads), number))

    async def test_it_builds_what_the_brain_published(self):
        published = await self.publish(ALL)
        with mock.patch(
            "home.builder.listener.resources.fingerprints", return_value={}
        ):
            await self.resources.start(self.on_loaded)
        self.assertEqual([["luce bagno", "luce cucina"]], self.loads)
        self.assertEqual(published.revision, self.resources.published.revision)
        self.assertEqual(
            published.revision, self.resources.configuration.revision
        )
        self.assertTrue(self.gateways[0].connected)
        self.assertEqual(1, self.gateways[0].tasks_created)
        self.assertEqual(
            ["comando luce bagno"],
            [performer.name for performer in self.resources.performers],
        )
        self.assertIsNotNone(
            self.resources.brain_performer("comando luce bagno")
        )

    async def test_what_the_brain_runs(self):
        await self.publish(ALL)
        with mock.patch(
            "home.builder.listener.resources.fingerprints", return_value={}
        ):
            await self.resources.start(self.on_loaded)
        self.assertEqual(
            "luce bagno",
            self.resources.configuration.performer(
                "comando luce bagno"
            ).for_appliance,
        )
        self.assertIsNone(self.resources.brain_performer("nobody"))
        self.assertEqual(
            ["alba"],
            [
                t.name
                for t in self.resources.brain_scheduler_triggers_named("alba")
            ],
        )
        self.assertEqual(
            [], self.resources.brain_scheduler_triggers_named("nobody")
        )

    async def test_it_follows_a_new_revision(self):
        await self.publish(ALL)
        with mock.patch(
            "home.builder.listener.resources.fingerprints", return_value={}
        ):
            await self.resources.start(self.on_loaded)
            old = self.resources
            second = await self.publish(WITHOUT_CUCINA)
            await self.wait_for_loads(2)
        self.assertIs(old, self.resources)
        self.assertEqual(
            [["luce bagno", "luce cucina"], ["luce bagno"]], self.loads
        )
        self.assertTrue(self.gateways[0].closed)
        self.assertFalse(self.gateways[1].closed)
        self.assertIs(self.gateways[1], self.resources.redis_gateway)
        for _ in range(100):
            ws = self.store.values.get("config:ws")
            if ws and Published.from_json(ws).revision == second.revision:
                break
            await asyncio.sleep(0.01)
        ws = Published.from_json(self.store.values["config:ws"])
        self.assertEqual(("ws", second.revision), (ws.node, ws.revision))
        self.assertIn("automate-home", ws.versions)

    async def test_secrets_come_from_the_secrets_file(self):
        await self.publish(ALL)
        with mock.patch(
            "home.builder.listener.resources.fingerprints", return_value={}
        ):
            await self.resources.start(self.on_loaded)
        self.assertEqual("45:30:00.0", latitude(self.resources))

    async def test_without_secrets_they_are_placeholders(self):
        resources = self.make(None)
        self.addAsyncCleanup(resources.stop)
        await self.publish(ALL)
        with mock.patch(
            "home.builder.listener.resources.fingerprints", return_value={}
        ):
            await resources.start(self.on_loaded)
        self.assertEqual("0:00:00.0", latitude(resources))

    async def test_a_revision_that_cant_be_built_keeps_the_old_one(self):
        first = await self.publish(ALL)
        with mock.patch(
            "home.builder.listener.resources.fingerprints", return_value={}
        ):
            await self.resources.start(self.on_loaded)
            broken = dict(ALL)
            broken["broken.yaml"] = (
                "kind: appliance\nname: x\ntype: no.such.type\n"
                "collection: X\n"
            )
            with self.assertLogs(
                "home.builder.listener.resources", "ERROR"
            ) as logs:
                await self.publish(broken)
                await asyncio.sleep(0.1)
        self.assertIn(
            "keeping revision {}".format(first.revision[:12]), logs.output[0]
        )
        self.assertEqual(first.revision, self.resources.published.revision)
        self.assertEqual(1, len(self.loads))

    async def test_redis_not_answering_when_it_publishes_its_revision(self):
        await self.publish(ALL)

        async def failing(*arguments):
            raise aioredis.ConnectionError("Error 111 connecting")

        with (
            mock.patch(
                "home.builder.listener.resources.fingerprints", return_value={}
            ),
            mock.patch(
                "home.redis.configuration.publish", side_effect=failing
            ),
            self.assertLogs(
                "home.builder.listener.resources", "ERROR"
            ) as logs,
        ):
            await self.resources.start(self.on_loaded)
            await self.resources._publishing
        self.assertIn("could not publish the revision ws runs", logs.output[0])

    async def test_it_serves_before_its_revision_is_published(self):
        await self.publish(ALL)
        computing = threading.Event()

        def slow_fingerprints(configuration):
            computing.wait(5)
            return {}

        with mock.patch(
            "home.builder.listener.resources.fingerprints",
            side_effect=slow_fingerprints,
        ):
            await asyncio.wait_for(self.resources.start(self.on_loaded), 2)
            self.assertEqual(1, len(self.loads))
            self.assertNotIn("config:ws", self.store.values)
            computing.set()
            await self.resources._publishing
        self.assertIn("config:ws", self.store.values)


class TestBrainResourcesConnect(unittest.TestCase):
    def test_its_client_has_the_password(self):
        resources = home.builder.listener.BrainResources(
            None,
            home.redis.server.Server("redis", 6379, "s3cret"),
            "ws",
            ["brain"],
            "brain",
        )
        client = resources._connect()
        self.assertEqual(
            "s3cret", client.connection_pool.connection_kwargs["password"]
        )


class TestGatewayClose(unittest.IsolatedAsyncioTestCase):
    async def test_it_cancels_its_tasks(self):
        gateway = home.redis.Gateway(
            home.redis.server.Server("redis", 6379, ""),
            home.redis.gateway.serialization.Encoder,
            home.redis.gateway.serialization.Decoder().run,
            home.appliance.Collection(),
            [],
            home.redis.gateway.client.storage.Stub,
            home.redis.gateway.client.pubsub.Stub,
            "ws",
            ["brain"],
        )
        gateway._tasks.append(asyncio.create_task(asyncio.sleep(60)))
        with mock.patch.object(gateway, "disconnect") as disconnect:
            await gateway.close()
        disconnect.assert_awaited_once()
        self.assertEqual([], gateway._tasks)
