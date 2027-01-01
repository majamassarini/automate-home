# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Who sends which event to whom, as the brain delivers it, in English.

The data is :mod:`home.explain.flow`'s: a
:class:`home.explain.flow.Graph` made from a built home
(:mod:`home.configuration.build`), each flow one delivery from a
performer's own protocol trigger or from a schedule. This module says
who sends, when, and what is wrong, for ``homectl events`` and ``homectl
graph``.

>>> from home.explain.flow import Graph
>>> from home.tests.cli.test_flow import built_example
>>> graph = Graph(built_example())
>>> for flow in graph.to("luce bagno"):
...     print(sender_text(flow.sender), "->", flow.names("light"))
performer 'pulsante bagno' (home.tests.configuration.test_build.Trigger test.switch) -> ['forced.On']
schedule 'sera' (cron, through 'luci') -> ['forced.Off']
schedule 'spegni dopo' (protocol.delay.own_events, through 'comando luce bagno', 60 s after 'pulsante bagno' fires) -> ['forced.Off']
schedule 'svegli' (cron, through 'luci') -> ['sleepiness.Awake']
schedule 'cortesia' (protocol, through 'luci', when 'sensore' fires) -> ['courtesy.On']
"""

from home.explain.events import event_name, event_type, short
from home.explain.flow import (
    AnotherStatesProperty,
    Finding,
    Ignored,
    ProtocolSending,
    ScheduleSending,
    Sending,
)
from home.scheduler.delivery import When


def sender_text(sender: Sending) -> str:
    """
    Who sends, in words.

    >>> from home.configuration.resource import Schedule, Source
    >>> from home.scheduler.delivery import Delivery
    >>> evening = Schedule("sera", "cron", [], [], {}, Source("luci.yaml", 1))
    >>> sender_text(ScheduleSending(evening, "luci", Delivery(())))
    "schedule 'sera' (cron, through 'luci')"
    """
    if isinstance(sender, ProtocolSending):
        return "performer {!r} ({})".format(
            sender.performer.name, sender.what()
        )
    details = [sender.schedule.type, "through {!r}".format(sender.through)]
    when = when_text(sender)
    if when:
        details.append(when)
    return "schedule {!r} ({})".format(
        sender.schedule.name, ", ".join(details)
    )


def when_text(sending: ScheduleSending) -> str:
    """
    When the events arrive, in words; empty for a schedule firing at its
    time (cron, sun…).

    >>> from home.configuration.resource import Schedule, Source
    >>> from home.scheduler.delivery import Delivery
    >>> fade = Schedule("fade", "state.entering.delay", [], [], {},
    ...     Source("fade.yaml", 1))
    >>> later = Delivery((), When.ENTERING, state="Fade In", after=8)
    >>> when_text(ScheduleSending(fade, "players", later))
    "8 s after entering 'Fade In'"
    >>> when_text(ScheduleSending(fade, "players", Delivery((), When.ENTERING,
    ...     state="Fade In")))
    "on entering 'Fade In'"

    A delayed delivery still pending is cancelled when the appliance
    leaves the state (or, for a delay on leaving it, enters it again):

    >>> when_text(ScheduleSending(fade, "players", Delivery((), When.ENTERING,
    ...     state="Fade In", after=8, cancelled_when=When.EXITING)))
    "8 s after entering 'Fade In', unless it leaves 'Fade In' first"
    >>> when_text(ScheduleSending(fade, "players", Delivery((), When.EXITING,
    ...     state="Fade In", after=8, cancelled_when=When.ENTERING)))
    "8 s after leaving 'Fade In', unless it enters 'Fade In' again first"

    A state.entering.to watches the appliance of the performers it is
    scheduled for:

    >>> scene = Schedule("scene", "state.entering.to", [], ["watch tv button"],
    ...     {}, Source("scenes.yaml", 1))
    >>> when_text(ScheduleSending(scene, "lamps", Delivery((),
    ...     When.ANOTHER_ENTERING, state="Triggered")))
    "on the appliance of 'watch tv button' entering 'Triggered'"

    In turn, and once the appliance has been in a state for its duration:

    >>> when_text(ScheduleSending(fade, "players", Delivery((), When.IN_TURN)))
    'in turn'
    >>> when_text(ScheduleSending(fade, "players", Delivery((),
    ...     When.ENTERING_FOR_ITS_DURATION, state="Fade In")))
    "when 'Fade In' has lasted its duration"
    """
    timing = sending.timing()
    state = repr(timing.state)
    event = {
        When.FIRES: "",
        When.IN_TURN: "",
        When.STAYING: "an event in {}".format(state),
        When.ENTERING: "entering {}".format(state),
        When.EXITING: "leaving {}".format(state),
        When.ANOTHER_ENTERING: "the appliance of {} entering {}".format(
            " and ".join(
                repr(name)
                for name in sorted(sending.schedule.for_groups)
                + sorted(sending.schedule.for_performers)
            ),
            state,
        ),
        When.ENTERING_FOR_ITS_DURATION: "",
    }[timing.when]
    started = sending.delivery.armed_by
    if started:
        event = " ".join(
            filter(
                None,
                [
                    event,
                    " and ".join(repr(by) for by in timing.started_by)
                    + " fires",
                ],
            )
        )
    if timing.after:
        words = "{} s after {}".format(_number(timing.after), event)
    elif started:
        words = "when " + event
    else:
        words = "on " + event if event else ""
    if timing.when is When.IN_TURN:
        words = ", ".join(filter(None, [words, "in turn"]))
    if timing.when is When.ENTERING_FOR_ITS_DURATION:
        # lasting its duration already says it stays in the state
        return "when {} has lasted its duration".format(state)
    if timing.cancelled_when is When.EXITING:
        words += ", unless it leaves {} first".format(state)
    elif timing.cancelled_when is When.ENTERING:
        words += ", unless it enters {} again first".format(state)
    return words


def finding_text(finding: Finding) -> str:
    """What is wrong with sending an event, in words."""
    if isinstance(finding, Ignored):
        return "{} ignores {}: no state reacts to it or keeps it".format(
            finding.appliance.type, short(event_name(finding.event), None)
        )
    assert isinstance(finding, AnotherStatesProperty)
    return "in {!r} the {} comes from {}, not {}".format(
        finding.state,
        finding.attribute,
        short(finding.its_event, finding.appliance.type),
        short(event_type(finding.event), finding.appliance.type),
    )


def _number(value: float) -> str:
    """
    >>> _number(60.0), _number(1.5)
    ('60', '1.5')
    """
    return "{:g}".format(value)
