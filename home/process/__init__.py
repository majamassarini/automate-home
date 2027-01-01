# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The process: what moves the home. Three things change appliances, each
in a module of its own:

* :mod:`home.process.protocol`: the messages from the buses (a button,
  a sensor, a device's echo);
* :mod:`home.process.scheduler`: the scheduler triggers (a cron, the sun,
  a timer), delivered one at a time from :mod:`home.process.deliveries`;
* :mod:`home.process.web_ui`: another node, the web UI.

Whatever changed an appliance, :mod:`home.process.state` runs the state
scheduler triggers of its performers, :mod:`home.process.recorder`
records the change, and :mod:`home.process.writers` sends the commands'
messages.
"""

import asyncio
import logging

from home.process.changes import Changes
from home.process.deliveries import Deliveries, Origin
from home.process.protocol import ProtocolTriggers
from home.process.recorder import Recorder
from home.process.scheduler import SchedulerTriggers
from home.process.state import StateReactions
from home.process.steps import Steps
from home.process.web_ui import WebUI
from home.process.writers import Writers

__all__ = ["Origin", "Process"]


class Process(object):
    """
    Runs the home: the protocol gateways, the Redis gateway and the
    scheduler, each passing what happens to the part of the process that
    handles it.

    Typical lifecycle::

        process = Process(my_home, redis_gateway, records)
        process.add(knx_gateway)
        my_home.schedule(scheduler, process.schedule)
        process.run(scheduler)           # blocks until KeyboardInterrupt

    >>> from pathlib import Path
    >>> from unittest import mock
    >>> from home.configuration import Configuration
    >>> from home.configuration.build import HomeWithoutSecrets
    >>> from home.redis.records import Nowhere
    >>> empty = HomeWithoutSecrets(Configuration(addresses={}), Path("."))
    >>> process = Process(empty, mock.AsyncMock(), Nowhere())
    >>> process.schedule == process.deliveries.schedule
    True
    """

    def __init__(self, my_home, redis_gateway, records_kept):
        """
        :param my_home: the :py:class:`MyHome` instance holding all
            appliances, performers, and scheduler triggers
        :param redis_gateway: the Redis gateway used for inter-node
            state synchronisation
        :param records_kept: where the records of the deliveries go:
            :py:class:`home.redis.records.Records`, or
            :py:class:`home.redis.records.Nowhere` to keep none
        """
        self._redis_gateway = redis_gateway
        self.deliveries = Deliveries()
        self.changes = Changes()
        self.writers = Writers()
        recorder = Recorder(records_kept)
        self.reactions = StateReactions(my_home, self.deliveries, self.changes)
        reactions = self.reactions
        self.protocol_triggers = ProtocolTriggers(
            my_home,
            self.deliveries,
            reactions,
            recorder,
            redis_gateway,
            self.writers,
        )
        self.scheduler_triggers = SchedulerTriggers(
            self.deliveries,
            reactions,
            recorder,
            redis_gateway,
            self.writers,
            self.changes,
            Steps(my_home),
        )
        self.web_ui = WebUI(
            my_home, reactions, recorder, self.writers, redis_gateway
        )
        self._logger = logging.getLogger(__name__)

    @property
    def schedule(self):
        """What APScheduler calls with a performer and the trigger that
        fired: :py:meth:`Deliveries.schedule`."""
        return self.deliveries.schedule

    def add(self, protocol):
        """
        Add a protocol gateway: its messages reach
        :py:class:`ProtocolTriggers`, and the commands' messages are sent
        through its writer.

        :param protocol: a protocol gateway with a ``run`` coroutine, a
            ``writer`` coroutine and a ``WRITER_TIMEOUT``
        """
        self.writers.add(protocol)

    async def disconnect(self):
        """Disconnect the Redis gateway and all the protocol gateways."""
        await self._redis_gateway.disconnect()
        await self.writers.disconnect()

    def create_tasks(self, loop, scheduler):
        """
        Create the tasks delivering the scheduler triggers and reading
        each protocol gateway, and start the APScheduler.

        Must be called from within a running event loop (e.g. from an
        ``asyncSetUp`` coroutine or just before ``loop.run_forever()``).

        :param loop: the running :py:class:`asyncio.AbstractEventLoop`
        :param scheduler: an ``AsyncIOScheduler`` that has already been
            configured via :py:meth:`MyHome.schedule`
        """
        loop.create_task(
            self.scheduler_triggers.run(scheduler),
            name="Process _run(scheduler)",
        )
        for gateway in self.writers.protocols:
            loop.create_task(
                gateway.run(
                    [
                        lambda trigger: self.protocol_triggers.on_event(
                            scheduler, trigger
                        )
                    ]
                ),
                name=("On protocol {} event".format(gateway.PROTOCOL)),
            )
        loop.call_soon(scheduler.start)

    async def monitor(self):
        """
        Periodically log all running asyncio tasks for debugging purposes.

        Sleeps for three minutes between each log entry.
        """
        while True:
            self._logger.debug("\n\nNew tasks:\n")
            for task in asyncio.all_tasks():
                self._logger.debug(task.get_name())
            await asyncio.sleep(180)

    def run(self, scheduler):
        """
        Start the asyncio event loop and run until a :py:exc:`KeyboardInterrupt`.

        Connects the Redis gateway, registers its callbacks, and then
        enters ``loop.run_forever()``.  On exit the loop is closed cleanly.

        :param scheduler: an ``AsyncIOScheduler`` that has already been
            configured via :py:meth:`MyHome.schedule`
        """
        loop = asyncio.get_event_loop()
        loop.set_debug(enabled=False)
        self.create_tasks(loop, scheduler)
        loop.create_task(self.monitor(), name="monitor")
        try:
            loop.run_until_complete(self._redis_gateway.connect())
            self._redis_gateway.create_tasks(
                loop,
                lambda new_appliance: self.web_ui.on_appliance_updated(
                    scheduler, new_appliance
                ),
                self.web_ui.on_performer_updated,
            )
            loop.run_until_complete(self._redis_gateway.subscribe_changes())
            self._redis_gateway.create_changes_tasks(
                loop,
                lambda appliance, changes: self.web_ui.on_changes(
                    scheduler, appliance, changes
                ),
            )
            loop.run_forever()
        except KeyboardInterrupt as e:
            self._logger.error(e)
            loop.run_until_complete(self.disconnect())
            loop.close()
        finally:
            loop.run_until_complete(self.disconnect())
            loop.close()
