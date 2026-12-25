# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.builder.scheduler.trigger.crawler.osmer_fvg.will_rain import (
    Builder as Parent,
)
from home.scheduler.trigger.crawler.osmer_fvg.will_rain.on import Trigger


class Builder(Parent):
    TAG_NAME = "crawler.osmer_fvg.will_rain.on.Trigger"

    @property
    def trigger(self):
        return Trigger
