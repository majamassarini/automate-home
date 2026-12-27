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
    appliance enters the state ``when appliance state became``. Entering it
    again restarts the timer; leaving it cancels the timer, so nothing is
    delivered: a volume step of a fade in doesn't happen once the player has
    been forced off.

    Example::

        kind: schedule
        name: "fade in to volume 5"
        type: state.entering.delay
        for performers: ["bathroom player fade"]
        notify events:
          - !sound.player.event.fade_in.volume.Event { value: 5 }
        when appliance state became: "Fade In"
        and timeout expires: 10

    >>> import home
    >>> off = home.appliance.sound.player.state.off.State()
    >>> fade_in = home.appliance.sound.player.state.fade_in.State()
    >>> trigger = home.scheduler.trigger.state.entering.delay.Trigger("adjust volume", [], 'Fade In', 1)
    >>> trigger.is_triggered(off, fade_in)
    True
    """

    WHEN = When.ENTERING

    def is_triggered(
        self, old_state: home.appliance.State, new_state: home.appliance.State
    ) -> bool:
        """
        Return ``True`` when the state changes and the new state matches
        the configured state value.

        :param old_state: the appliance state before the last event
        :param new_state: the appliance state after the last event
        """
        triggered = False
        if (old_state and new_state) and (old_state.VALUE != new_state.VALUE):
            triggered = new_state.VALUE == self._state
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
        s = ", entering state delay: %s" % self._timeout
        return super(Trigger, self).__str__() + s


from home.scheduler.trigger.state.entering.delay import duration
from home.scheduler.trigger.state.entering.delay import enable_events
