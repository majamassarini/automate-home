# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.builder.scheduler.trigger.state.entering.delay import (
    Builder as Parent,
)
from home.scheduler.trigger.state.entering.delay.enable_events import Trigger


class Builder(Parent):
    TAG_NAME = "state.entering.delay.enable_events.Trigger"

    @property
    def trigger(self):
        return Trigger

    def _build_args(self, mapping):
        name = mapping["name"]
        events = mapping["enable events"]
        state = mapping["when appliance state became"]
        timeout = mapping["and timeout expires"]
        return [name, events, state, timeout]
