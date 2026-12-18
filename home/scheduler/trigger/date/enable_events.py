# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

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
