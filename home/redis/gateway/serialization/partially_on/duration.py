# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.sprinkler.event.partially_on.duration import Event
from home.redis.gateway.serialization.duration import Deserializer as DParent
from home.redis.gateway.serialization.duration import Serializer as SParent

KEY = "home.appliance.sprinkler.event.partially_on.duration.Event"


class Serializer(SParent):
    @property
    def key(self):
        return KEY


class Deserializer(DParent):
    @property
    def key(self):
        return KEY

    @property
    def klass(self):
        return Event
