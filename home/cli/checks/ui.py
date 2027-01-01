# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Where the web UI won't behave like a button (homino#91).

An appliance whose performers all have roles runs its main performer on
every change, the web UI's too; an action performer runs only when its
own triggers or schedules fire. These checks warn where a button does
more than the state it leads to, so the same state reached from the web
UI does less, or where a button and the main performer send the same
thing twice. The user decides: a warning, not an error.
"""

import copy
from typing import Any, Iterator, List, Optional

import home
from home.cli.checks.base import Check, Checked, Finding, Level
from home.configuration.resource import Role, Schedule

#: the schedule types whose events arrive a while after a button started
#: them
TIMERS = (
    "protocol.delay",
    "protocol.delay.own_events",
    "protocol.delay.cancellable",
    "protocol.timer",
)


class UIMissesButtonCommands(Check):
    """
    An action performer with triggers whose button takes its appliance
    into a state, with commands its main performer doesn't have: the same
    state reached from the web UI doesn't send them.
    """

    ID = "ui-misses-button-commands"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for performer, written, state in _buttons(checked):
            main = checked.home.main_of(performer.appliance)
            missing = [
                tag
                for command, tag in zip(
                    performer.commands, _tags(written.commands)
                )
                if not _in(command, main)
            ]
            if missing:
                yield self.finding(
                    written.source,
                    "a button of action {!r} takes {!r} into {!r} and sends"
                    " {}, which its main performer doesn't: {!r} reached"
                    " from the web UI won't send {}".format(
                        performer.name,
                        written.for_appliance,
                        state,
                        ", ".join(missing),
                        state,
                        "it" if len(missing) == 1 else "them",
                    ),
                )


class SentTwice(Check):
    """
    An action performer with triggers and its appliance's main performer
    with the same command (same type, same device): when a button changes
    the appliance, both send it.
    """

    ID = "sent-twice"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.home is None:
            return
        for performer, written in _actions_with_triggers(checked):
            main = checked.home.main_of(performer.appliance)
            if main is None:
                continue
            for command, tag in zip(
                performer.commands, _tags(written.commands)
            ):
                if _in(command, main):
                    yield self.finding(
                        written.source,
                        "action {!r} and main performer {!r} both send {}:"
                        " when a button of the action changes {!r}, it is"
                        " sent twice".format(
                            performer.name,
                            main.name,
                            tag,
                            written.for_appliance,
                        ),
                    )


class UIMissesButtonTimers(Check):
    """
    A delay or timer schedule started by a button that takes its
    appliance into a state, and that later sends to the same appliance:
    the same state reached from the web UI doesn't start it.
    """

    ID = "ui-misses-button-timers"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.home is None:
            return
        for schedule in checked.configuration.schedules:
            if schedule.type not in TIMERS:
                continue
            reached = _appliances(checked, _receivers(schedule))
            for starter in _built(checked, schedule.starter_references()):
                appliance = starter.appliance
                if appliance not in reached or not checked.home.by_role(
                    appliance
                ):
                    continue
                state = button_state(starter)
                if state is None:
                    continue
                yield self.finding(
                    schedule.source,
                    "schedule {!r} is started by a button of {!r}, which"
                    " takes {!r} into {!r}: {!r} reached from the web UI"
                    " won't start it (a state.entering.delay schedule"
                    " would)".format(
                        schedule.name,
                        starter.name,
                        appliance.name,
                        state,
                        state,
                    ),
                )
                break


class CarrierEvent(Check):
    """
    A schedule that fires on a state change and reaches only action
    performers: its events only carry their commands. Commands that
    follow a change belong to the main performer, reading the state's
    attributes (e.g. ``is_fading``).
    """

    ID = "carrier-event"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        for schedule in checked.configuration.schedules:
            if not schedule.type.startswith("state.") or (
                schedule.type.endswith("able_events")
            ):
                continue
            reached = [p for _, p in checked.reached(schedule)]
            if reached and all(p.role is Role.ACTION for p in reached):
                yield self.finding(
                    schedule.source,
                    "schedule {!r} fires on a state change and reaches only"
                    " action performers ({}): its events only carry their"
                    " commands; make them commands of the main performer,"
                    " following the change".format(
                        schedule.name,
                        ", ".join(sorted({repr(p.name) for p in reached})),
                    ),
                )


def button_state(performer: Any) -> Optional[str]:
    """
    The state the events of performer's protocol triggers take its
    appliance into, from the state it starts in; None when they don't
    change its state.

    >>> light = home.appliance.light.Appliance("light", [])
    >>> forced = home.appliance.light.event.forced.Event
    >>> class Button:
    ...     label = "button"
    ...     events = [forced.On]
    >>> button_state(home.performer.Input("button", light, [], [Button()]))
    'Forced On'
    >>> Button.events = [forced.Not]
    >>> print(button_state(home.performer.Input("button", light, [], [Button()])))
    None
    """
    try:
        appliance = copy.deepcopy(performer.appliance)
        before = appliance.state.VALUE
        for trigger in performer.triggers:
            for event in trigger.events:
                appliance.notify(event)
        after = appliance.state.VALUE
    except Exception:  # a plugin's trigger can fail in many ways
        return None
    return str(after) if after != before else None


def _buttons(checked: Checked) -> Iterator[Any]:
    """The action performers with triggers that change their appliance's
    state: each built, as written, and the state they lead to."""
    if checked.home is None:
        return
    for performer, written in _actions_with_triggers(checked):
        state = button_state(performer)
        if state is not None:
            yield performer, written, state


def _actions_with_triggers(checked: Checked) -> Iterator[Any]:
    """The action performers with triggers, of appliances whose
    performers all have roles: built, and as written."""
    for performer in checked.home.performers:
        if not isinstance(performer, home.performer.Action):
            continue
        if not performer.triggers:
            continue
        if not checked.home.by_role(performer.appliance):
            continue
        written = checked.configuration.performer(performer.name)
        if written is not None:
            yield performer, written


def _in(command: Any, main: Any) -> bool:
    """
    Whether main has the command: one of the same type, for the same
    device.

    >>> class Relay:
    ...     def __init__(self, address):
    ...         self.address = address
    ...     def __eq__(self, other):
    ...         return self.address == other.address
    >>> class Main:
    ...     commands = [Relay("1/1/1")]
    >>> _in(Relay("1/1/1"), Main()), _in(Relay("1/1/2"), Main())
    (True, False)
    >>> _in(Relay("1/1/1"), None)
    False
    """
    if main is None:
        return False
    return any(
        type(other) is type(command) and home.performer.is_echo(other, command)
        for other in main.commands
    )


def _tags(written: List[Any]) -> List[str]:
    """The tags of commands as written, in their order."""
    return [getattr(item, "tag", type(item).__name__) for item in written]


def _receivers(schedule: Schedule) -> List[str]:
    """
    The names of the performers and groups a schedule sends to, now or
    later.

    >>> from home.configuration.resource import Source
    >>> _receivers(Schedule("s", "protocol.timer", ["g"], ["p"],
    ...     {"to performers": "q"}, Source("a.yaml", 1)))
    ['g', 'p', 'q']
    """
    names = list(schedule.for_groups) + list(schedule.for_performers)
    later = schedule.fields.get("to performers")
    if later:
        names.extend([later] if isinstance(later, str) else later)
    return names


def _built(checked: Checked, names: List[str]) -> List[Any]:
    """The built performers with these names, or in these groups."""
    found = []
    for name in names:
        for performer in checked.home.group_of_performers.get(name, []):
            if performer not in found:
                found.append(performer)
    return found


def _appliances(checked: Checked, names: List[str]) -> List[Any]:
    """The appliances of the built performers with these names, or in
    these groups."""
    return [p.appliance for p in _built(checked, names)]
