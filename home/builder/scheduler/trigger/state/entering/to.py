# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from typing import Any, Dict, List

from home.builder.scheduler.trigger.state import Builder as Parent
from home.scheduler.trigger.state.entering.to import Trigger


class Builder(Parent):
    TAG_NAME = "state.entering.to.Trigger"

    @property
    def trigger(self):
        return Trigger

    def _run(self, mapping: Dict[str, Any], group_of_performers) -> List[Any]:
        """
        One trigger, sending ``and notify new events`` to the performers
        of the group or performer ``to performers`` names.

        >>> built = Builder()._run(
        ...     {"name": "lamp on", "and notify new events": [],
        ...      "when appliance state became": "Triggered",
        ...      "to performers": "lamps"},
        ...     {"lamps": ["lamp commands"]})
        >>> [(t.name, t.recipients("button")) for t in built]
        [('lamp on', ['lamp commands'])]
        """
        return [
            self.trigger(
                mapping["name"],
                mapping["and notify new events"],
                mapping["when appliance state became"],
                group_of_performers[mapping["to performers"]],
            )
        ]
