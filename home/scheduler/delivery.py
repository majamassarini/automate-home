# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What a scheduler trigger delivers to its performers, and when.

Every scheduler trigger describes itself with
:py:meth:`home.scheduler.Trigger.deliveries`: the events, **in the order
the performer notifies them** (the last one wins), and when. A trigger
can have more than one delivery: a ``protocol.timer`` sends some events at
once and others later, a ``circadian_rhythm`` one of its events in a day
each time it fires.

The events come from the trigger itself, not from the configuration that
built it: a sun trigger adds its own (``sun.phase.Event.Sunrise``), a
``protocol.Trigger`` the events of the protocol trigger that starts it.
"""

import enum
from dataclasses import dataclass
from typing import Any, Optional, Tuple


class When(enum.Enum):
    """When a delivery happens, before its delay (:py:attr:`Delivery.after`)."""

    #: at its time (cron, sun, interval, a date, a forecast), or when one
    #: of the protocol triggers in :py:attr:`Delivery.armed_by` fires
    FIRES = "when it fires"
    #: one of the deliveries of the trigger each time it fires, in turn
    IN_TURN = "in turn, each time it fires"
    #: when the appliance gets an event and stays in the state
    STAYING = "when the appliance stays in the state"
    #: when the appliance enters the state
    ENTERING = "when the appliance enters the state"
    #: when the appliance of the performers the trigger is scheduled for
    #: enters the state: the delivery goes to other performers
    #: (:py:attr:`Delivery.to`)
    ANOTHER_ENTERING = "when the appliance it watches enters the state"
    #: when the appliance leaves the state
    EXITING = "when the appliance leaves the state"
    #: when the appliance has been in the state as long as the state lasts
    #: (its ``duration``)
    ENTERING_FOR_ITS_DURATION = (
        "when the appliance has been in the state for its duration"
    )


class Action(enum.Enum):
    """What the performer does with the events."""

    NOTIFY = "notifies"
    DISABLE = "disables"
    ENABLE = "enables"


@dataclass(frozen=True)
class Delivery:
    """
    One delivery of a scheduler trigger.

    >>> import home
    >>> off = home.appliance.light.event.forced.Event.Off
    >>> Delivery((off,), When.ENTERING, state="On", after=60)
    Delivery(events=(<Event.Off: 'Off'>,), when=<When.ENTERING: 'when the appliance enters the state'>, action=<Action.NOTIFY: 'notifies'>, state='On', after=60, armed_by=(), to=None, cancelled_when=None)
    """

    #: the events, in the order they are notified
    events: Tuple[Any, ...]
    when: When = When.FIRES
    action: Action = Action.NOTIFY
    #: the appliance state of a state trigger
    state: Optional[str] = None
    #: seconds to wait after :py:attr:`when`; a delay restarts when what
    #: started it happens again, a protocol.timer's doesn't
    after: Optional[float] = None
    #: the protocol triggers whose firing starts it (all of them, for a
    #: protocol.multi)
    armed_by: Tuple[Any, ...] = ()
    #: the performers it goes to, when they aren't those the trigger is
    #: scheduled for (a protocol.timer's later events, a state.entering.to's
    #: events)
    to: Optional[Any] = None
    #: a delayed delivery still pending is cancelled when the appliance
    #: does this with :py:attr:`state`: a delay started on entering a
    #: state is cancelled when the appliance leaves it (:py:attr:`When.EXITING`),
    #: one started on leaving it when the appliance enters it again
    #: (:py:attr:`When.ENTERING`)
    cancelled_when: Optional[When] = None
