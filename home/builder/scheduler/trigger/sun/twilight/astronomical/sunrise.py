# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.builder.scheduler.trigger.sun import Builder as Parent
from home.scheduler.trigger.sun.twilight.astronomical.sunrise import Trigger


class Builder(Parent):
    TAG_NAME = "sun.twilight.astronomical.sunrise.Trigger"

    @property
    def trigger(self):
        return Trigger
