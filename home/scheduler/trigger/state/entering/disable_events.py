# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.scheduler.trigger.state.entering import Trigger as Parent
from home.scheduler.delivery import Action


class Trigger(Parent):
    """
    A **Scheduler Trigger** that, when entering the specified state,
    disables the specified events in the Appliance state machine.
    """

    ACTION = Action.DISABLE
