# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.builder.scheduler.trigger.state import Builder as Parent
from home.scheduler.trigger.state.entering import Trigger


class Builder(Parent):
    TAG_NAME = "state.entering.Trigger"

    @property
    def trigger(self):
        return Trigger

    def _build_args(self, mapping):
        name = mapping["name"]
        events = mapping["notify events"]
        state = mapping["when appliance state became"]
        return [name, events, state]


from home.builder.scheduler.trigger.state.entering import delay
from home.builder.scheduler.trigger.state.entering import disable_events
from home.builder.scheduler.trigger.state.entering import enable_events
from home.builder.scheduler.trigger.state.entering import to
