# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

from home.scheduler.trigger.state import Trigger as Parent
from home.scheduler.delivery import When


class Trigger(Parent):
    """
    Delivers ``notify events`` when the appliance it reaches leaves the state
    ``when appliance state is no more``. Here a player that stops greeting, for
    whatever reason, records that the greeting is over.

    Example::

        kind: schedule
        name: "greeting over"
        type: state.exiting
        for groups: ["greeting players"]
        notify events:
          - !home.event.elapsed.Event.On
        when appliance state is no more: "Greeting"
    """

    WHEN = When.EXITING

    def is_triggered(
        self, old_state: home.appliance.State, new_state: home.appliance.State
    ) -> bool:
        """
        Return ``True`` when the state changes and the old state matched
        the configured state value.

        :param old_state: the appliance state before the last event
        :param new_state: the appliance state after the last event
        """
        triggered = False
        if (old_state and new_state) and (old_state.VALUE != new_state.VALUE):
            triggered = old_state.VALUE == self._state
        if triggered:
            self._logger.info(
                "Trigger {} triggered by old state {} and new state {}".format(
                    self.name, old_state.VALUE, new_state.VALUE
                )
            )
        else:
            self._logger.debug(
                "Trigger {} not triggered by old state {} and new state {}".format(
                    self.name, old_state.VALUE, new_state.VALUE
                )
            )
        return triggered

    def __str__(self):
        s = " exiting state trigger: %s" % self._state
        return super(Trigger, self).__str__() + s


from home.scheduler.trigger.state.exiting import delay
