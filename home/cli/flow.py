# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Who sends which event to whom, as the brain delivers it.

A :class:`Graph` is made from a built home (:mod:`home.configuration.build`).
Each :class:`Flow` is one delivery: a sender, the events in the order the
performer notifies them (the last one wins), the performer receiving them
and its appliance. The senders are:

- a performer's own protocol trigger (:class:`ProtocolSending`): a wall
  switch, a sensor; its events go to the performer's appliance;
- a schedule (:class:`ScheduleSending`), through a group or a performer,
  with what its scheduler trigger says it delivers
  (:meth:`home.scheduler.Trigger.deliveries`): a ``protocol.Trigger``
  adds the events of the protocol trigger starting it, a state trigger
  sends when the appliance enters, leaves or stays in a state.

What the appliance does with an event comes from its type's contract
(:mod:`home.appliance.contract`), and the graph points out two mistakes
(:class:`Ignored`, :class:`AnotherStatesProperty`).

>>> from home.tests.cli.test_flow import built_example
>>> graph = Graph(built_example())
>>> for flow in graph.to("luce bagno"):
...     print(flow.sender.text(), "->", flow.names("light"))
performer 'pulsante bagno' (home.tests.configuration.test_build.Trigger test.switch) -> ['forced.On']
schedule 'sera' (cron, through 'luci') -> ['forced.Off']
schedule 'spegni dopo' (protocol.delay.own_events, through 'comando luce bagno', 60 s after 'pulsante bagno' fires) -> ['forced.Off']
schedule 'svegli' (cron, through 'luci') -> ['sleepiness.Awake']
schedule 'cortesia' (protocol, through 'luci', when 'sensore' fires) -> ['courtesy.On']
"""

import enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

import home
from home.appliance import contract
from home.cli.describe.common import contract_of
from home.cli.describe.common import event_type as common_event_type
from home.cli.describe.common import ignores, used_by
from home.configuration.build import Home
from home.configuration.resource import Appliance, Performer, Schedule, Tagged
from home.configuration.wiring import reached_by
from home.scheduler.delivery import Action, Delivery, When


def event_name(event: Any) -> str:
    """
    An event's full name, as a configuration's tags and an appliance
    contract write it.

    >>> event_name(home.event.presence.Event.On)
    'home.event.presence.Event.On'
    >>> event_name(home.appliance.sound.player.event.volume.Event(15))
    'sound.player.event.volume.Event'
    """
    if isinstance(event, enum.Enum):
        return "{}.{}".format(contract.name_of(type(event)), event.name)
    return contract.name_of(type(event))


def event_type(event: Any) -> str:
    """
    The name of an event's type: an enum event without its member.

    >>> event_type(home.event.presence.Event.On)
    'home.event.presence.Event'
    """
    return contract.name_of(type(event))


def short(name: str, appliance_type: Optional[str]) -> str:
    """
    An event's name, without what the appliance type receiving it makes
    obvious: ``home.event.``, ``Event``, and the ``event`` package of an
    appliance type when the receiving type uses that event type. An event
    the type doesn't use keeps its package, so it stands out (a plain
    light's ``forced`` sent to a dimmerable light). For a type
    automate-home doesn't have, the package of the type or of a parent
    type is dropped.

    >>> short("home.appliance.light.event.forced.Event.On", "light.zone")
    'forced.On'
    >>> short("home.appliance.light.indoor.dimmerable.event.forced.Event.On",
    ...     "light.zone.hue")
    'forced.On'
    >>> short("home.appliance.light.event.forced.Event.Off",
    ...     "light.indoor.dimmerable")
    'light.forced.Off'
    >>> short("home.event.presence.Event.On", "light.zone.hue")
    'presence.On'
    >>> short("sound.player.event.sleepy_volume.Event", "sound.player")
    'sleepy_volume'
    >>> short("home.appliance.light.event.forced.Event.On", "light.lamp")
    'forced.On'
    """
    parts = name.split(".")
    if parts[:2] == ["home", "event"]:
        parts = parts[2:]
    elif parts[:2] == ["home", "appliance"]:
        parts = parts[2:]
    if "event" in parts:
        at = parts.index("event")
        if _obvious(name, ".".join(parts[:at]), appliance_type):
            parts = parts[at + 1 :]
        else:
            parts = parts[:at] + parts[at + 1 :]
    return ".".join(part for part in parts if part != "Event")


def _obvious(name: str, owner: str, appliance_type: Optional[str]) -> bool:
    """Whether the appliance type receiving the event makes the event's
    package, owner, obvious."""
    if appliance_type is None:
        return False
    used = used_by(appliance_type)
    if used is None:
        return appliance_type == owner or appliance_type.startswith(
            owner + "."
        )
    return common_event_type(name) in used


def text(event: Any, appliance_type: Optional[str]) -> str:
    """
    An event to read, with its value when it carries one.

    >>> text(home.appliance.sound.player.event.volume.Event(15), "sound.player")
    'volume = 15'
    """
    name = short(event_name(event), appliance_type)
    if not isinstance(event, enum.Enum) and hasattr(event, "value"):
        return "{} = {}".format(name, event.value)
    return name


def matches(event: Any, query: str) -> bool:
    """
    Whether an event is the one a query names: by its full name, or by its
    last parts, with or without ``Event``.

    >>> on = home.appliance.sound.player.event.forced.Event.On
    >>> matches(on, "forced.On"), matches(on, "forced.Event.On")
    (True, True)
    >>> matches(on, "On"), matches(on, "presence.On")
    (True, False)
    >>> volume = home.appliance.sound.player.event.volume.Event(15)
    >>> matches(volume, "volume"), matches(volume, "sleepy_volume")
    (True, False)
    """
    name = event_name(event)
    for candidate in (
        name,
        ".".join(p for p in name.split(".") if p != "Event"),
    ):
        if candidate == query or candidate.endswith("." + query):
            return True
    return False


@dataclass(frozen=True)
class ProtocolSending:
    """
    A performer's own protocol trigger: its events go to the performer's
    appliance. ``trigger`` is the built protocol trigger, ``written`` the
    trigger as the configuration writes it.
    """

    performer: Performer
    trigger: Any = field(compare=False)
    written: Optional[Tagged]

    KIND = "protocol trigger"

    @property
    def source(self) -> str:
        return str(self.performer.source)

    def text(self) -> str:
        return "performer {!r} ({})".format(self.performer.name, self._what())

    def data(self) -> Dict[str, Any]:
        return {
            "kind": self.KIND,
            "performer": self.performer.name,
            "trigger": self._what(),
            "source": self.source,
        }

    def _what(self) -> str:
        if self.written is None:
            return "a protocol trigger"
        addresses = []
        if isinstance(self.written.value, dict):
            for address in self.written.value.get("addresses") or []:
                addresses.append(
                    address.value
                    if isinstance(address, Tagged)
                    else str(address)
                )
        return " ".join([self.written.tag] + addresses)


@dataclass(frozen=True)
class ScheduleSending:
    """A schedule, through a group or a performer, and one of its
    scheduler trigger's deliveries."""

    schedule: Schedule
    through: str
    delivery: Delivery

    KIND = "schedule"

    @property
    def source(self) -> str:
        return str(self.schedule.source)

    def text(self) -> str:
        details = [self.schedule.type, "through {!r}".format(self.through)]
        when = self.when()
        if when:
            details.append(when)
        return "schedule {!r} ({})".format(
            self.schedule.name, ", ".join(details)
        )

    def when(self) -> str:
        """
        When the events arrive, in words; empty for a schedule firing at
        its time (cron, sun…).

        >>> from home.configuration.resource import Source
        >>> fade = Schedule("fade", "state.entering.delay", [], [], {},
        ...     Source("fade.yaml", 1))
        >>> later = Delivery((), When.ENTERING, state="Fade In", after=8)
        >>> ScheduleSending(fade, "players", later).when()
        "8 s after entering 'Fade In'"
        >>> ScheduleSending(fade, "players", Delivery((), When.ENTERING,
        ...     state="Fade In")).when()
        "on entering 'Fade In'"

        A delayed delivery still pending is cancelled when the appliance
        leaves the state (or, for a delay on leaving it, enters it again):

        >>> ScheduleSending(fade, "players", Delivery((), When.ENTERING,
        ...     state="Fade In", after=8, cancelled_when=When.EXITING)).when()
        "8 s after entering 'Fade In', unless it leaves 'Fade In' first"
        >>> ScheduleSending(fade, "players", Delivery((), When.EXITING,
        ...     state="Fade In", after=8, cancelled_when=When.ENTERING)).when()
        "8 s after leaving 'Fade In', unless it enters 'Fade In' again first"
        """
        delivery = self.delivery
        state = repr(delivery.state)
        event = {
            When.FIRES: "",
            When.IN_TURN: "",
            When.STAYING: "an event in {}".format(state),
            When.ENTERING: "entering {}".format(state),
            When.EXITING: "leaving {}".format(state),
            When.ENTERING_FOR_ITS_DURATION: "",
        }[delivery.when]
        if delivery.armed_by:
            event = " ".join(
                filter(
                    None,
                    [
                        event,
                        " and ".join(
                            repr(self.schedule.fields[starter])
                            for starter in Schedule.STARTER_FIELDS
                            if starter in self.schedule.fields
                        )
                        + " fires",
                    ],
                )
            )
        if delivery.after:
            words = "{} s after {}".format(_number(delivery.after), event)
        elif delivery.armed_by:
            words = "when " + event
        else:
            words = "on " + event if event else ""
        if delivery.when is When.IN_TURN:
            words = ", ".join(filter(None, [words, "in turn"]))
        if delivery.when is When.ENTERING_FOR_ITS_DURATION:
            # lasting its duration already says it stays in the state
            return "when {} has lasted its duration".format(state)
        if delivery.cancelled_when is When.EXITING:
            words += ", unless it leaves {} first".format(state)
        elif delivery.cancelled_when is When.ENTERING:
            words += ", unless it enters {} again first".format(state)
        return words

    def data(self) -> Dict[str, Any]:
        found: Dict[str, Any] = {
            "kind": self.KIND,
            "schedule": self.schedule.name,
            "type": self.schedule.type,
            "through": self.through,
            "when": self.delivery.when.name.lower(),
        }
        if self.delivery.state is not None:
            found["state"] = self.delivery.state
        if self.delivery.after:
            found["after"] = self.delivery.after
        if self.delivery.cancelled_when is not None:
            found["cancelled_when"] = self.delivery.cancelled_when.name.lower()
        found["source"] = self.source
        return found


def _number(value: float) -> str:
    """
    >>> _number(60.0), _number(1.5)
    ('60', '1.5')
    """
    return "{:g}".format(value)


Sending = Union[ProtocolSending, ScheduleSending]


@dataclass(frozen=True)
class Flow:
    """One delivery: who sends, the events in order, what it does with
    them, and the performer and the appliance receiving them."""

    sender: Sending
    events: Tuple[Any, ...]
    action: Action
    performer: Performer
    appliance: Appliance

    def names(self, appliance_type: Optional[str]) -> List[str]:
        """The events, to read."""
        return [text(event, appliance_type) for event in self.events]


@dataclass(frozen=True)
class Ignored:
    """An event sent to an appliance whose type neither reacts to it nor
    keeps it, in a delivery whose other events it ignores too: the wiring
    does nothing. An ignored event delivered with one the appliance uses
    (a sun phase with a twilight) isn't one."""

    event: Any
    appliance: Appliance

    KIND = "ignored"

    def text(self) -> str:
        return "{} ignores {}: no state reacts to it or keeps it".format(
            self.appliance.type, short(event_name(self.event), None)
        )


@dataclass(frozen=True)
class AnotherStatesProperty:
    """A property event sent while the appliance is in a state taking the
    property from another event: it changes a value the state doesn't
    use (a ``volume`` sent in Sleepy Forced On, which plays at the
    ``sleepy_volume``)."""

    event: Any
    appliance: Appliance
    state: str
    attribute: str
    its_event: str

    KIND = "another state's property"

    def text(self) -> str:
        return "in {!r} the {} comes from {}, not {}".format(
            self.state,
            self.attribute,
            short(self.its_event, self.appliance.type),
            short(event_type(self.event), self.appliance.type),
        )


Finding = Union[Ignored, AnotherStatesProperty]


class Graph:
    """Every delivery of a built home."""

    def __init__(self, built: Home):
        self._configuration = built.configuration
        self.flows: List[Flow] = []
        # The protocol triggers starting a scheduler trigger: their events
        # are for the schedule, not for their own appliance.
        self._starting: List[Any] = []
        for trigger in built.scheduler_triggers:
            for delivery in trigger.deliveries():
                self._starting.extend(delivery.armed_by)
        # The built protocol triggers of each appliance's performers.
        self._triggers: Dict[str, List[Any]] = {}
        for performer in built.performers:
            self._add_protocol_sendings(performer)
        for trigger in built.scheduler_triggers:
            self._add_schedule_sendings(trigger)

    def _add_protocol_sendings(self, built: home.Performer) -> None:
        resource = self._configuration.performer(built.name)
        appliance = self._configuration.appliance(resource.for_appliance)
        if appliance is None:
            return
        written = list(resource.triggers)
        triggers = list(built.triggers)
        self._triggers.setdefault(appliance.name, []).extend(triggers)
        for number, trigger in enumerate(triggers):
            if not trigger.events:
                continue
            self.flows.append(
                Flow(
                    ProtocolSending(
                        resource,
                        trigger,
                        (
                            written[number]
                            if len(written) == len(triggers)
                            else None
                        ),
                    ),
                    tuple(trigger.events),
                    Action.NOTIFY,
                    resource,
                    appliance,
                )
            )

    def _add_schedule_sendings(self, trigger: Any) -> None:
        schedule = self._configuration.schedule(trigger.name)
        if schedule is None:
            return
        for delivery in trigger.deliveries():
            if delivery.to is None:
                receivers = reached_by(self._configuration, schedule)
            else:
                to = schedule.fields.get("to performers", "")
                receivers = [
                    (to, performer)
                    for performer in self._configuration.performers_in(to)
                    + [self._configuration.performer(to)]
                    if performer is not None
                ]
            for through, performer in receivers:
                appliance = self._configuration.appliance(
                    performer.for_appliance
                )
                if appliance is None:
                    continue
                self.flows.append(
                    Flow(
                        ScheduleSending(schedule, through, delivery),
                        delivery.events,
                        delivery.action,
                        performer,
                        appliance,
                    )
                )

    def to(self, appliance: str) -> List[Flow]:
        """The deliveries to an appliance."""
        return [
            flow for flow in self.flows if flow.appliance.name == appliance
        ]

    def of(self, query: str) -> List[Tuple[Flow, Any]]:
        """Each event a query names, with its delivery."""
        return [
            (flow, event)
            for flow in self.flows
            for event in flow.events
            if matches(event, query)
        ]

    def started_by(self, appliance: str) -> List[Flow]:
        """The deliveries the protocol triggers of the appliance's
        performers start, to whatever appliance."""
        mine = self._triggers.get(appliance, [])
        return [
            flow
            for flow in self.flows
            if isinstance(flow.sender, ScheduleSending)
            and _among(flow.sender.delivery.armed_by, mine)
        ]

    def findings(self, flow: Flow, event: Any) -> List[Finding]:
        """What is wrong with sending this event in this delivery."""
        found: List[Finding] = []
        if self._dead(flow) and not self._passed_on(flow):
            found.append(Ignored(event, flow.appliance))
        found.extend(self._another_states_property(flow, event))
        return found

    def _dead(self, flow: Flow) -> bool:
        """Whether the appliance ignores every event of the delivery."""
        return all(
            ignores(flow.appliance.type, event_name(event))
            for event in flow.events
        )

    def _passed_on(self, flow: Flow) -> bool:
        """Whether the events of a protocol trigger start a scheduler
        trigger: a sensor's events, for the appliances it is wired to."""
        return isinstance(flow.sender, ProtocolSending) and _among(
            (flow.sender.trigger,), self._starting
        )

    def _another_states_property(
        self, flow: Flow, event: Any
    ) -> List[AnotherStatesProperty]:
        """A property event sent by a state trigger, when the appliance is
        in a known state that takes the property from another event. The
        state is known for the events before any that could change it."""
        sender = flow.sender
        if not isinstance(
            sender, ScheduleSending
        ) or sender.delivery.when not in (
            When.ENTERING,
            When.STAYING,
            When.ENTERING_FOR_ITS_DURATION,
        ):
            return []
        found_contract = contract_of(flow.appliance.type)
        if (
            found_contract is None
            or sender.delivery.state not in found_contract.states
        ):
            return []
        state = found_contract.states[sender.delivery.state]
        for before in flow.events:
            if before is event:
                break
            if event_type(before) in state.reacts_to:
                return []
        sent = event_type(event)
        return [
            AnotherStatesProperty(
                event, flow.appliance, state.name, attribute, backing
            )
            for attribute, backing in state.attributes.items()
            if isinstance(backing, str)
            and backing != sent
            and any(
                other.attributes.get(attribute) == sent
                for other in found_contract.states.values()
            )
        ]

    def reaction(
        self, appliance: Appliance, event: Any
    ) -> List[contract.Transition]:
        """The changes of state the event causes, from the type's
        contract."""
        found_contract = contract_of(appliance.type)
        if found_contract is None:
            return []
        name = event_name(event)
        return [t for t in found_contract.transitions if t.event == name]

    def commands(self, appliance: str) -> List[Tuple[Performer, List[str]]]:
        """The performers of an appliance sending commands, each with its
        commands' tags."""
        return [
            (performer, [command.tag for command in performer.commands])
            for performer in self._configuration.performers_of(appliance)
            if performer.commands
        ]


def _among(some: Tuple[Any, ...], others: List[Any]) -> bool:
    """Whether one of some is one of others (protocol triggers don't
    compare by value)."""
    return any(one is other for one in some for other in others)
