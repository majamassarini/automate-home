# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

from home.scheduler.trigger.state import delay
from home.scheduler.delivery import When


class Trigger(delay.Trigger):
    """
    Delivers ``notify events`` ``and timeout expires`` seconds after the
    appliance leaves the state ``when appliance state is no more``. Leaving it
    again restarts the timer; entering it again cancels the timer. Here a
    player forced on goes back to its usual volume a minute after it stops
    playing.

    Example::

        kind: schedule
        name: "usual volume after the party"
        type: state.exiting.delay
        for performers: ["lounge player commands"]
        notify events:
          - !sound.player.event.volume.Event { value: 10 }
        when appliance state is no more: "Forced On"
        and timeout expires: 60
    """

    WHEN = When.EXITING
    CANCELLED_WHEN = When.ENTERING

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
        s = ", exiting state delay: %s" % self._timeout
        return super(Trigger, self).__str__() + s
