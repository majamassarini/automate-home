# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.redis.gateway.serialization import deserializer
from home.redis.gateway.serialization import serializer


class StateDecodingException(Exception):
    pass


class Serializer(serializer.Serializer):
    def run(self, obj):
        serialization = {
            "events": obj.events,
            "events_disabled": list(obj.events_disabled),
        }
        key = obj.__class__.__module__ + "." + obj.__class__.__name__
        return {key: serialization}


class Deserializer(deserializer.Deserializer):
    def __init__(self):
        self._clss = list()
        self._clss.extend(home.appliance.state.registry_for_redis)

    def check(self, serialization):
        for cls in self._clss:
            for key in serialization.keys():
                if cls in key:
                    return True

    def run(self, serialization):
        for cls in self._clss:
            for key in serialization.keys():
                if cls in key:
                    packages = key.split(".")
                    if packages[0] == "home":
                        space = home
                        for name in packages[1:]:
                            try:
                                space = getattr(space, name)
                            except AttributeError:
                                raise StateDecodingException(
                                    "home.Appliance  package {} is unknown ({})".format(
                                        name, serialization
                                    )
                                )
                        # The saved events already hold the state's values:
                        # rebuild them as they were and only mark the
                        # disabled events. Building the state with
                        # events_disabled would set their values too, and
                        # an event disabled to ignore an echo (a player's
                        # stop right after play) is not its type's value.
                        # An event that no longer exists is decoded as
                        # None (enumeration.Deserializer): drop it.
                        state = space(
                            [
                                event
                                for event in serialization[cls]["events"]
                                if event is not None
                            ]
                        )
                        for event in serialization[cls]["events_disabled"]:
                            if event is not None:
                                state.disable(event)
                        return state
