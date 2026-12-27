# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.socket.presence.christmas.effect.event.effect.christmas import (
    Event,
)
from home.redis.gateway.serialization.event.str import Deserializer as DParent
from home.redis.gateway.serialization.event import Serializer as SParent

KEY = "home.appliance.socket.presence.christmas.effect.event.effect.christmas.Event"


class Serializer(SParent):
    """
    >>> import json
    >>> json.dumps(Serializer().run(Event("Stars")))
    '{"home.appliance.socket.presence.christmas.effect.event.effect.christmas.Event": "Stars"}'
    """

    @property
    def key(self):
        return KEY


class Deserializer(DParent):
    """
    >>> Deserializer().run({KEY: "Stars"}) == Event("Stars")
    True
    """

    @property
    def key(self):
        return KEY

    @property
    def klass(self):
        return Event
