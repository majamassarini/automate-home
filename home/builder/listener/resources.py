# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What a listener (the web server, the Prometheus exporter) builds of the
brain's home: the appliances and performers it shows, kept up to date
through Redis, and the brain's own home for what is wired to what.

:class:`BrainResources` builds them from the configuration the brain
publishes in Redis, and rebuilds them on each new revision;
:class:`Resources` from a configuration directory.
"""

import asyncio
import dataclasses
import datetime
import logging
import abc
from pathlib import Path
from typing import Awaitable, Callable, Optional

import redis.asyncio as aioredis

from home import builder
from home.builder.listener.brain import Brain
from home.configuration.configuration import Configuration
from home.configuration.published import Published, fingerprints, versions
from home.performer import Performer
from home import redis
import home.redis.configuration


class _Listening(object):
    """Builds the brain's home without what only the brain runs:
    performers keep their appliance but have no commands or triggers, and
    nothing is scheduled. Commands and triggers aren't built, so no plugin
    is needed."""

    def _performer(self, resource, appliance):
        return Performer(resource.name, appliance, [], [])

    def _build_scheduler_triggers(self):
        return []

    def _build_schedule_infos(self):
        return []


class MyHome(_Listening, builder.my_home.Yaml):
    """The listener's home, from a configuration directory."""


class FromBrain(_Listening, builder.my_home.FromBrain):
    """The listener's home, from what the brain published."""


class FromBrainWithoutSecrets(
    _Listening, builder.my_home.FromBrainWithoutSecrets
):
    """The listener's home, from what the brain published, without
    secrets."""


class _Homes(object):
    """The listener's home and the brain's, and the Redis gateway keeping
    the listener's appliances up to date."""

    _myhome: builder.my_home.Home
    _brain_home: builder.my_home.Home
    _redis_gateway: redis.Gateway

    @property
    def brain_performers(self):
        return self._brain_home.performers

    @property
    def brain_group_of_performers(self):
        return self._brain_home.group_of_performers

    @property
    def brain_scheduler_triggers(self):
        return self._brain_home.scheduler_triggers

    @property
    def brain_schedule_infos(self):
        return self._brain_home.schedule_infos

    @property
    def configuration(self):
        """The configuration both homes are built from, as written, with
        the sources of its resources (:mod:`home.configuration`). Ask it,
        and :mod:`home.configuration.wiring`, what is wired to what; ask
        the brain's home only for the built objects a page shows."""
        return self._brain_home.configuration

    def brain_performer(self, name):
        """The brain's performer with that name, or None."""
        for performer in self._brain_home.performers:
            if performer.name == name:
                return performer
        return None

    def brain_scheduler_triggers_named(self, name):
        """The brain's scheduler triggers built for the schedule with that
        name: one, or one per protocol trigger for the protocol types."""
        return list(self._brain_home.find_scheduler_triggers(name))

    @property
    def performers(self):
        return self._myhome.performers

    @property
    def appliances(self):
        return self._myhome.appliances

    @property
    def redis_gateway(self):
        return self._redis_gateway


def _gateway(
    home, redis_host, redis_port, my_node_name, other_nodes_names
) -> redis.Gateway:
    return redis.Gateway(
        redis_host,
        redis_port,
        redis.gateway.serialization.Encoder,
        redis.gateway.serialization.Decoder().run,
        home.appliances,
        home.performers,
        redis.gateway.client.storage.Connection,
        redis.gateway.client.pubsub.Connection,
        my_node_name,
        other_nodes_names,
    )


class Resources(_Homes):
    """The homes built from a configuration directory."""

    def __init__(
        self, yaml_dir, redis_host, redis_port, my_node_name, other_nodes_names
    ):
        self._myhome = MyHome(yaml_dir)
        self._brain_home = builder.my_home.Yaml(yaml_dir)
        self._redis_gateway = _gateway(
            self._myhome,
            redis_host,
            redis_port,
            my_node_name,
            other_nodes_names,
        )
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.DEBUG)

        self.json_encoder = redis.gateway.serialization.Encoder


#: what a listener does once its homes are built from a new revision:
#: start the tasks of the new gateway, reload its pages, …
OnLoaded = Callable[["BrainResources"], Awaitable[None]]


class BrainResources(_Homes):
    """
    The homes built from the configuration the brain publishes in Redis,
    rebuilt on each revision it publishes.

    :meth:`start` waits for the brain's configuration, builds the homes
    and returns; then it follows the brain. On each new revision the
    homes and the gateway are replaced in this same object, so whoever
    holds it sees the new ones, and the listener's ``on_loaded`` is
    awaited to start the new gateway's tasks and to tell its users. The
    listener then publishes the revision it runs, under its own node, for
    ``homectl status``: in the background, as the contract fingerprints
    it carries take seconds to compute.

    A web server following the brain. Its Redis is in memory
    (:mod:`home.redis.memory`), and it listens to no other node, so
    its gateway needs no Redis either:

    >>> import datetime
    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import Appliance, Performer, Source
    >>> from home.redis.configuration import publish
    >>> from home.redis.memory import Memory
    >>> class OnMemory(BrainResources):
    ...     memory = Memory()
    ...     def _connect(self):
    ...         return self.memory.client()
    >>> def brain(*lights):
    ...     configuration = Configuration(addresses={})
    ...     for light in lights:
    ...         configuration.add(Appliance(
    ...             light, "light", "Lights", [], [], Source("luci.yaml", 1)))
    ...         configuration.add(Performer(
    ...             "comando " + light, light, [], [], [],
    ...             Source("luci.yaml", 5)))
    ...     return Published.of(
    ...         configuration, Path("/srv/my-home"), "brain",
    ...         datetime.datetime(2026, 12, 24, 8, tzinfo=datetime.timezone.utc))

    It starts before the brain publishes, waits for it, and builds what
    the brain published. ``on_loaded`` is where the web server starts the
    gateway's tasks and reloads its pages:

    >>> async def example():
    ...     ws = OnMemory(None, "redis", 6379, "ws", [], "brain")
    ...     loaded = asyncio.Event()
    ...     async def on_loaded(resources):
    ...         print("runs", sorted(
    ...             a.name for c in resources.appliances.values() for a in c))
    ...         loaded.set()
    ...     starting = asyncio.create_task(ws.start(on_loaded))
    ...     await asyncio.sleep(0.01)
    ...     print("started:", starting.done())
    ...     await publish(OnMemory.memory.client(), brain("luce bagno"))
    ...     await starting
    ...     print("its performers have no commands:",
    ...           [p.commands for p in ws.performers])
    ...
    ...     # the brain publishes a new revision: the same object rebuilds
    ...     loaded.clear()
    ...     second = brain("luce bagno", "luce cucina")
    ...     await publish(OnMemory.memory.client(), second)
    ...     await loaded.wait()
    ...     print("now:", ws.published.revision == second.revision)
    ...
    ...     # and publishes the revision it runs, for homectl status, in
    ...     # the background: it may not be there yet
    ...     async def runs():
    ...         record = await OnMemory.memory.client().get("config:ws")
    ...         return record and Published.from_json(record).revision
    ...     while await runs() != second.revision:
    ...         await asyncio.sleep(0.01)
    ...     print("config:ws runs the brain's revision")
    ...     await ws.stop()
    >>> asyncio.run(example())
    started: False
    runs ['luce bagno']
    its performers have no commands: [[]]
    runs ['luce bagno', 'luce cucina']
    now: True
    config:ws runs the brain's revision
    """

    def __init__(
        self,
        secrets: Optional[Path],
        redis_host: str,
        redis_port: int,
        my_node_name: str,
        other_nodes_names: list,
        brain_node: str,
    ):
        """
        :param secrets: the directory holding ``secrets.yaml``, or None to
            give every ``!secret`` a placeholder (a sun trigger's times
            are then wrong)
        :param redis_host: the Redis the brain publishes in
        :param redis_port: its port
        :param my_node_name: the listener's node, e.g. ``ws``
        :param other_nodes_names: the nodes it listens to, e.g. the brain
        :param brain_node: the node whose configuration to build
        """
        self._secrets = secrets
        self._redis_host = redis_host
        self._redis_port = int(redis_port)
        self._my_node_name = my_node_name
        self._other_nodes_names = other_nodes_names
        self._brain = Brain(self._connect, brain_node)
        self._published: Optional[Published] = None
        self._following: Optional[asyncio.Task] = None
        self._publishing: Optional[asyncio.Task] = None
        self.logger = logging.getLogger(__name__)
        self.json_encoder = redis.gateway.serialization.Encoder

    def _connect(self):
        return aioredis.Redis(
            host=self._redis_host, port=self._redis_port, decode_responses=True
        )

    @property
    def published(self) -> Optional[Published]:
        """What the homes are built from: the brain's configuration."""
        return self._published

    async def start(self, on_loaded: OnLoaded) -> None:
        """
        Build the homes from the brain's configuration, waiting for the
        brain to publish it, and follow its next revisions in a task.

        :param on_loaded: awaited after each build, with this object
        """
        revisions = self._brain.revisions()
        await self.load(await revisions.__anext__(), on_loaded)
        self._following = asyncio.get_running_loop().create_task(
            self._follow(revisions, on_loaded),
            name="follow the configuration of the brain",
        )

    async def stop(self) -> None:
        """Stop following the brain, publishing, and the gateway's
        tasks."""
        for task in (self._following, self._publishing):
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        self._following = self._publishing = None
        if self._published is not None:
            await self._redis_gateway.close()

    async def _follow(self, revisions, on_loaded: OnLoaded) -> None:
        async for published in revisions:
            try:
                await self.load(published, on_loaded)
            except Exception as error:
                self.logger.error(
                    "can't build revision {} of {}: {}; keeping revision"
                    " {}".format(
                        published.revision[:12],
                        published.key,
                        error,
                        (
                            self._published.revision[:12]
                            if self._published
                            else "none"
                        ),
                    )
                )

    async def load(self, published: Published, on_loaded: OnLoaded) -> None:
        """
        Build the homes and a gateway from a configuration, connect it,
        put them in place of the old ones, await ``on_loaded``, close the
        old gateway, and start publishing the revision this listener runs.

        Publishing is a task: the contract fingerprints it carries take
        seconds to compute, and the listener doesn't wait for them to
        serve. A newer revision cancels the publishing of an older one.
        """
        myhome, brain_home = self._homes(published)
        gateway = self._gateway(myhome)
        await gateway.connect()
        old_gateway = self._redis_gateway if self._published else None
        self._myhome, self._brain_home = myhome, brain_home
        self._redis_gateway = gateway
        self._published = published
        await on_loaded(self)
        if old_gateway is not None:
            await old_gateway.close()
        self.logger.info(
            "runs revision {} of {}".format(
                published.revision[:12], published.key
            )
        )
        if self._publishing is not None:
            self._publishing.cancel()
        self._publishing = asyncio.get_running_loop().create_task(
            self._publish(published, brain_home.configuration),
            name="publish the revision {} runs".format(self._my_node_name),
        )

    def _homes(self, published: Published):
        if self._secrets is None:
            return (
                FromBrainWithoutSecrets(published),
                builder.my_home.FromBrainWithoutSecrets(published),
            )
        return (
            FromBrain(published, self._secrets),
            builder.my_home.FromBrain(published, self._secrets),
        )

    def _gateway(self, myhome) -> redis.Gateway:
        return _gateway(
            myhome,
            self._redis_host,
            self._redis_port,
            self._my_node_name,
            self._other_nodes_names,
        )

    async def _publish(
        self, published: Published, configuration: Configuration
    ) -> None:
        """Publish, under this listener's node, the revision it runs, with
        its own automate-home's versions and contract fingerprints."""
        contracts = await asyncio.to_thread(fingerprints, configuration)
        record = dataclasses.replace(
            published,
            node=self._my_node_name,
            loaded_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            versions=versions(),
            contracts=contracts,
        )
        client = self._connect()
        try:
            await home.redis.configuration.publish(client, record)
        except (aioredis.RedisError, OSError) as error:
            self.logger.error(
                "could not publish the revision {} runs: {}".format(
                    self._my_node_name, error
                )
            )
        finally:
            await client.aclose()


class OnRedisMsg(abc.ABC):
    def __init__(self, websocket_handler, home_resources):
        self._home_resources = home_resources
        self._websocket_handler = websocket_handler

    async def on_appliance_updated(self, new_appliance): ...

    def on_performer_updated(self, performer, old_state, new_state): ...
