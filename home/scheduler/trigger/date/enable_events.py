# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from typing import List

from home.scheduler.delivery import Action, Delivery, When
from home.scheduler.trigger.date.resettable import Trigger as Parent


class Trigger(Parent):
    """
    A resettable date trigger that, when fired, re-enables events
    in the Appliance state machine.
    """

    def deliveries(self) -> List[Delivery]:
        """It enables its events when it fires."""
        return [Delivery(tuple(self._events), When.FIRES, Action.ENABLE)]
