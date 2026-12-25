# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.redis.gateway.serialization.event import Deserializer as Parent


class Deserializer(Parent):
    def run(self, serialization):
        return self.klass(float(serialization[self.key]))
