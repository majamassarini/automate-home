# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
import logging
from home.redis.gateway.serialization import deserializer
from home.redis.gateway.serialization import serializer


class EnumDecodingException(Exception):
    pass


class Serializer(serializer.Serializer):

    KEY = "home.event.Enum"

    def run(self, obj):
        return {Serializer.KEY: str(obj)}


class Deserializer(deserializer.Deserializer):
    """
    Decode an Enum event saved by its full name.

    >>> Deserializer().run({"home.event.Enum": "home.event.presence.Event.On"})
    <Event.On: 'On'>

    An event that no longer exists (a saved state or a history entry older
    than its removal) is skipped with a warning: the state deserializer
    drops it.

    >>> print(Deserializer().run({"home.event.Enum": "home.event.gone.Event.On"}))
    None
    >>> print(Deserializer().run({"home.event.Enum": "other.Event.On"}))
    None
    """

    def check(self, serialization):
        if Serializer.KEY in serialization:
            return True

    def run(self, serialization):
        packages = serialization[Serializer.KEY].split(".")
        if packages[0] != "home":
            return self._unknown(packages[0], serialization)
        space = home
        for name in packages[1:]:
            try:
                space = getattr(space, name)
            except AttributeError:
                return self._unknown(name, serialization)
        return space

    def _unknown(self, name, serialization):
        """
        Log an event that can't be decoded, and decode it as nothing.

        >>> print(Deserializer()._unknown("gone", {}))
        None
        """
        logging.getLogger(__name__).warning(
            "home.Enum event package {} is unknown, skipped ({})".format(
                name, serialization
            )
        )
        return None
