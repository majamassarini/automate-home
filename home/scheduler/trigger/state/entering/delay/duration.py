# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

from home.scheduler.trigger.state.entering import delay
from typing import Iterable, List

from home.scheduler.delivery import Delivery, When


class Trigger(delay.Trigger):
    """
    Like ``state.entering.delay``, with the timeout read from the state's own
    ``duration`` when the appliance enters ``when appliance state became (and
    appliance state duration elapsed)``: a sprinkler runs as long as its
    configuration says.

    Example::

        kind: schedule
        name: "sprinkler done"
        type: state.entering.delay.duration
        for performers: ["sprinkler commands"]
        notify events:
          - !home.event.enable.Event.Off
        when appliance state became (and appliance state duration elapsed): "On"
    """

    def __init__(self, name: str, events: Iterable[home.Event], state: str):
        # timeout_seconds is 0 here; the real value is read from
        # new_state.duration each time is_triggered() fires.
        super(Trigger, self).__init__(name, events, state, 0)

    def is_triggered(
        self,
        old_state: home.appliance.State,
        new_state: home.appliance.State,
    ) -> bool:
        """
        Return ``True`` when the state changes and the new state matches
        the configured state value, and update the delay timeout from
        ``new_state.duration``.

        :param old_state: the appliance state before the last event
        :param new_state: the appliance state after the last event
        """
        triggered = super(Trigger, self).is_triggered(old_state, new_state)
        try:
            self._delay.timeout = new_state.duration  # type: ignore[attr-defined]
        except AttributeError as e:
            self._logger.debug("{} for {}".format(e, new_state))
        return triggered

    def __str__(self):
        s = ", entering state delay for given duration: %s" % self._timeout
        return super(Trigger, self).__str__() + s

    def deliveries(self) -> List[Delivery]:
        """Its events, when the appliance has been in its state for the
        state's duration."""
        return [
            Delivery(
                tuple(self._delay.events),
                When.ENTERING_FOR_ITS_DURATION,
                self.ACTION,
                state=self._state,
                cancelled_when=self.CANCELLED_WHEN,
            )
        ]
