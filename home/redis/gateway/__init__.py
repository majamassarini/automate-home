# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import asyncio

from home.redis.gateway import serialization
from home.redis.gateway import client as c


class Gateway(object):
    def __init__(
        self,
        server,
        encoder,
        decoder,
        appliances,
        performers,
        storage_client,
        pubsub_client,
        my_node_name,
        other_nodes_names,
    ):
        """
        :param server: the Redis server (:class:`home.redis.server.Server`)
        """
        self._storage_connection = storage_client(server, encoder, decoder)
        self._pubsub_connection = pubsub_client(
            server, encoder, decoder, my_node_name, other_nodes_names
        )
        self._my_node_name = my_node_name
        self._other_nodes_names = other_nodes_names

        self._appliances = {
            appliance: c.appliance.Client(
                appliance, self._storage_connection, self._pubsub_connection
            )
            for collections in appliances.values()
            for appliance in collections
        }
        self._performers = {
            performer: c.performer.Client(
                performer, self._storage_connection, self._pubsub_connection
            )
            for performer in performers
        }
        self._tasks = []

    async def connect(self):
        await self._storage_connection.connect()
        await self._pubsub_connection.connect()
        for appliance in self._appliances.values():
            await appliance.subscribe()
        for performer in self._performers.values():
            await performer.subscribe()

    async def disconnect(self):
        await self._storage_connection.disconnect()
        await self._pubsub_connection.disconnect()

    async def close(self):
        """
        Stop the tasks :meth:`create_tasks` started and disconnect: for
        a listener replacing its gateway with one for a new configuration.

        >>> import home
        >>> from home.redis.gateway import client, serialization
        >>> from home.redis.server import Server
        >>> async def example():
        ...     gateway = Gateway(
        ...         Server("redis", 6379, ""), serialization.Encoder,
        ...         serialization.Decoder().run, home.appliance.Collection(), [],
        ...         client.storage.Stub, client.pubsub.Stub, "ws", [])
        ...     await gateway.connect()
        ...     gateway.create_tasks(asyncio.get_running_loop(), None, None)
        ...     tasks = list(gateway._tasks)
        ...     await gateway.close()
        ...     print([task.get_name() for task in tasks],
        ...           [task.cancelled() for task in tasks])
        >>> asyncio.run(example())
        ['Redis pubsub dispatch'] [True]
        """
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks = []
        await self.disconnect()

    def _get_client(self, obj):
        client = None
        if obj in self._appliances:
            client = self._appliances[obj]
        elif obj in self._performers:
            client = self._performers[obj]

        return client

    async def save(self, obj):
        client = self._get_client(obj)
        if client:
            await client.save(obj)

    async def update(self, obj):
        client = self._get_client(obj)
        if client:
            await client.update()

    async def notify(self, obj, *args, **kwargs):
        client = self._get_client(obj)
        if client:
            await client.notify(obj, *args, **kwargs)

    async def send_changes(self, appliance, changes):
        """
        Ask the node owning appliance for changes: the web UI asks the
        brain, instead of publishing the whole appliance.

        :param appliance: the appliance to change
        :param changes: a list of ``[change, event]``, change one of
            :py:data:`home.redis.gateway.client.appliance.NOTIFY`,
            ``ENABLE``, ``DISABLE``

        >>> import home
        >>> from home.redis.gateway import client, serialization
        >>> from home.redis.gateway.client.appliance import NOTIFY
        >>> from home.redis.server import Server
        >>> lamp = home.appliance.light.Appliance("lamp", [])
        >>> lights = home.appliance.Collection()
        >>> lights["Lights"] = [lamp]
        >>> def a_gateway():
        ...     return Gateway(
        ...         Server("redis", 6379, ""), serialization.Encoder,
        ...         serialization.Decoder().run, lights, [],
        ...         client.storage.Stub, client.pubsub.Stub, "ws", [])
        >>> async def example():
        ...     gateway = a_gateway()
        ...     await gateway.connect()
        ...     await gateway.send_changes(
        ...         lamp, [[NOTIFY, home.appliance.light.event.forced.Event.On]])
        ...     await gateway.close()
        >>> asyncio.run(example())
        """
        await self._appliances[appliance].send_changes(changes)

    async def subscribe_changes(self):
        """
        Listen for the changes other nodes ask for: only the node owning
        the appliances, the brain, does. Call it after :meth:`connect`.

        >>> import home
        >>> from home.redis.gateway import client, serialization
        >>> from home.redis.gateway.client.appliance import NOTIFY
        >>> from home.redis.server import Server
        >>> lamp = home.appliance.light.Appliance("lamp", [])
        >>> lights = home.appliance.Collection()
        >>> lights["Lights"] = [lamp]
        >>> def a_gateway():
        ...     return Gateway(
        ...         Server("redis", 6379, ""), serialization.Encoder,
        ...         serialization.Decoder().run, lights, [],
        ...         client.storage.Stub, client.pubsub.Stub, "ws", [])
        >>> async def example():
        ...     gateway = a_gateway()
        ...     await gateway.connect()
        ...     await gateway.subscribe_changes()
        ...     print(sorted(gateway._pubsub_connection._queues))
        ...     await gateway.close()
        >>> asyncio.run(example())
        ['Appliance lamp', 'Changes lamp']
        """
        for client in self._appliances.values():
            await client.subscribe_changes()

    def create_changes_tasks(self, loop, on_changes):
        """
        Call on_changes(appliance, changes) for each list of changes
        another node asks for. Call it after :meth:`subscribe_changes`.

        >>> import home
        >>> from home.redis.gateway import client, serialization
        >>> from home.redis.gateway.client.appliance import NOTIFY
        >>> from home.redis.server import Server
        >>> lamp = home.appliance.light.Appliance("lamp", [])
        >>> lights = home.appliance.Collection()
        >>> lights["Lights"] = [lamp]
        >>> def a_gateway():
        ...     return Gateway(
        ...         Server("redis", 6379, ""), serialization.Encoder,
        ...         serialization.Decoder().run, lights, [],
        ...         client.storage.Stub, client.pubsub.Stub, "ws", [])
        >>> async def example():
        ...     gateway = a_gateway()
        ...     await gateway.connect()
        ...     await gateway.subscribe_changes()
        ...     gateway.create_changes_tasks(asyncio.get_running_loop(), None)
        ...     print([task.get_name() for task in gateway._tasks])
        ...     await gateway.close()
        >>> asyncio.run(example())
        ['Appliance lamp changes asked by redis']
        """
        for appliance, client in self._appliances.items():
            self._tasks.append(
                loop.create_task(
                    client.run_changes(on_changes),
                    name="Appliance {} changes asked by redis".format(
                        appliance.name
                    ),
                )
            )

    async def get_history(self, obj, num_of_events):
        client = self._get_client(obj)
        history = await client.get_history(num_of_events)
        return history

    async def get_history_range(self, obj, start_ts: float, end_ts: float):
        client = self._get_client(obj)
        return await client.get_history_range(start_ts, end_ts)

    async def on_appliance_updated_by_process(
        self, appliance, old_state, new_state
    ):
        if old_state != new_state:
            await self.save(appliance)
            await self.notify(appliance)

    async def on_performer_updated_by_process(
        self, performer, old_state, new_state
    ):
        if old_state != new_state:
            await self.save(performer.appliance)
            await self.notify(performer.appliance)
            # await self.notify(performer, old_state, new_state)

    def create_tasks(
        self,
        loop,
        on_appliance_updated_by_redis,
        on_performer_updated_by_redis,
    ):
        self._tasks.append(
            loop.create_task(
                self._pubsub_connection.dispatch(),
                name="Redis pubsub dispatch",
            )
        )
        for appliance, client in self._appliances.items():
            self._tasks.append(
                loop.create_task(
                    client.run(on_appliance_updated_by_redis),
                    name="Appliance {} updated by redis".format(
                        appliance.name
                    ),
                )
            )
        seen_performer_channels = set()
        for performer, client in self._performers.items():
            if client._id not in seen_performer_channels:
                seen_performer_channels.add(client._id)
                self._tasks.append(
                    loop.create_task(
                        client.run(on_performer_updated_by_redis),
                        name="Performer {} updated by redis".format(
                            performer.name
                        ),
                    )
                )
