# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import abc


class Serializer:
    def __init__(self, *args, **kwargs):
        pass

    @abc.abstractmethod
    def run(self, obj): ...
