# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import logging


def key_of(name: str) -> str:
    """
    The Redis key of the history of the appliance name.

    >>> key_of("lamp")
    'Appliance lamp'
    """
    return "{} {}".format(Client.PREFIX, name)


def changes_key_of(name: str) -> str:
    """
    The Redis channel where another node, the web UI, asks for changes
    to the appliance name.

    >>> changes_key_of("lamp")
    'Changes lamp'
    """
    return "{} {}".format(Client.CHANGES_PREFIX, name)


#: A change asked on the changes channel: notify its event, or enable or
#: disable the events of its type. A message is a list of
#: ``[change, event]``, applied in order.
NOTIFY = "notify"
ENABLE = "enable"
DISABLE = "disable"


class Client(object):

    PREFIX = "Appliance"
    CHANGES_PREFIX = "Changes"

    def __init__(self, appliance, storage_connection, pubsub_connection):
        self._storage_connection = storage_connection
        self._pubsub_connection = pubsub_connection
        self._appliance = appliance
        self._id = key_of(self._appliance.name)
        self._changes_id = changes_key_of(self._appliance.name)

        self._logger = logging.getLogger(__name__)

    async def subscribe(self):
        await self._pubsub_connection.subscribe(self._id)

    def _update(self, new_appliance):
        if new_appliance:
            if not hasattr(new_appliance, "events"):
                self._logger.error(
                    "new_appliance: {} not correctly serialized".format(
                        new_appliance
                    )
                )
            else:
                # Restore the stored values first: disabling an event
                # disables its whole type, so it would block them.
                for event in new_appliance.events:
                    if not self._appliance.is_notified(event):
                        self._appliance.notify(event)
                for event in new_appliance.events_disabled:
                    # A disabled event is notified only when it is the
                    # stored value of its type. Otherwise it was disabled
                    # to ignore it for a while (the echo of a command) and
                    # notifying it would change the appliance: a player
                    # saved in Forced On while its stop echo was disabled
                    # was reloaded Off.
                    if event in new_appliance.events:
                        self._appliance.enable(event)
                        self._appliance.notify(event)
                    self._appliance.disable(event)

    async def subscribe_changes(self):
        await self._pubsub_connection.subscribe(self._changes_id)

    async def send_changes(self, changes):
        """
        Ask the node owning the appliance, the brain, for changes.

        :param changes: a list of ``[change, event]``, change one of
            NOTIFY, ENABLE, DISABLE
        """
        await self._pubsub_connection.write(self._changes_id, changes)

    async def run_changes(self, on_changes):
        """
        Call on_changes with the appliance and each list of changes
        another node asks for, for ever.
        """
        while True:
            changes = await self._pubsub_connection.read(self._changes_id)
            await on_changes(self._appliance, changes)

    async def notify(self, appliance):
        await self._pubsub_connection.write(self._id, appliance)

    async def save(self, appliance):
        await self._storage_connection.set(self._id, appliance)

    async def update(self):
        appliance = await self._storage_connection.get(self._id)
        self._update(appliance)
        return self._appliance

    async def get_history(self, num_of_events):
        history = await self._storage_connection.get_history(
            self._id, num_of_events
        )
        return history

    async def get_history_range(self, start_ts: float, end_ts: float):
        return await self._storage_connection.get_history_range(
            self._id, start_ts, end_ts
        )

    async def run(self, on_appliance_updated):
        appliance = await self._storage_connection.get(self._id)
        self._update(appliance)
        while True:
            appliance = await self._pubsub_connection.read(self._id)
            await on_appliance_updated(appliance)
