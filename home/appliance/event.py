# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from typing import Any

from home.appliance.data import Registry
from home.event.base import Event


class Int(Event, metaclass=Registry):
    def __init__(self, value: int):
        self._value: Any = value
        self._str = "An abstract int event: {}"

    def __eq__(self, other):
        if self.__class__ == other.__class__ and self.value == other.value:
            return True
        else:
            return False

    def __repr__(self):
        return self._str.format(self.value)

    def __str__(self):
        return self._str.format(self.value)

    def __hash__(self):
        return hash(str(self))

    @property
    def value(self):
        return self._value


class Float(Int):
    def __init__(self, value: float):
        self._value = value
        self._str = "An abstract float event: {}"


class Str(Int):
    def __init__(self, value: str):
        self._value = value
        self._str = "An abstract str event: {}"
