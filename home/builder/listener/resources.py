# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import logging
import abc

from home import builder
from home.performer import Performer
from home import redis


class MyHome(builder.my_home.Yaml):
    """The brain's home without what only the brain runs: performers keep
    their appliance but have no commands or triggers, and nothing is
    scheduled. Commands and triggers aren't built, so no plugin is
    needed."""

    def _performer(self, resource, appliance):
        return Performer(resource.name, appliance, [], [])

    def _build_scheduler_triggers(self):
        return []

    def _build_schedule_infos(self):
        return []


class Resources(object):
    def __init__(
        self, yaml_dir, redis_host, redis_port, my_node_name, other_nodes_names
    ):
        self._myhome = MyHome(yaml_dir)
        self._brain_home = builder.my_home.Yaml(yaml_dir)
        self._redis_gateway = redis.Gateway(
            redis_host,
            redis_port,
            redis.gateway.serialization.Encoder,
            redis.gateway.serialization.Decoder().run,
            self._myhome.appliances,
            self._myhome.performers,
            redis.gateway.client.storage.Connection,
            redis.gateway.client.pubsub.Connection,
            my_node_name,
            other_nodes_names,
        )
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.DEBUG)

        self.json_encoder = redis.gateway.serialization.Encoder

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


class OnRedisMsg(abc.ABC):
    def __init__(self, websocket_handler, home_resources):
        self._home_resources = home_resources
        self._websocket_handler = websocket_handler

    async def on_appliance_updated(self, new_appliance): ...

    def on_performer_updated(self, performer, old_state, new_state): ...
