# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.builder.scheduler.trigger.state.entering import Builder as Parent
from home.scheduler.trigger.state.entering.disable_events import Trigger


class Builder(Parent):
    TAG_NAME = "state.entering.disable_events.Trigger"

    @property
    def trigger(self):
        return Trigger

    def _build_args(self, mapping):
        name = mapping["name"]
        events = mapping["disable events"]
        state = mapping["when appliance state became"]
        return [name, events, state]
