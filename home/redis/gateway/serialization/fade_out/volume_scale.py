# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.sound.player.event.fade_out.volume_scale import Event
from home.redis.gateway.serialization.volume import Deserializer as DParent
from home.redis.gateway.serialization.volume import Serializer as SParent

KEY = "home.appliance.sound.player.event.fade_out.volume_scale.Event"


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
