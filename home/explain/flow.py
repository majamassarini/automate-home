# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Who sends which event to whom, as the brain delivers it: the data
``homectl events`` and ``homectl graph`` show, and the web UI's details.

A :class:`Graph` is made from a built home (:mod:`home.configuration.build`).
Each :class:`Flow` is one delivery: a sender, the events in the order the
performer notifies them (the last one wins), the performer receiving them
and its appliance. The senders are:

- a performer's own protocol trigger (:class:`ProtocolSending`): a wall
  switch, a sensor; its events go to the performer's appliance;
- a schedule (:class:`ScheduleSending`), through a group or a performer,
  with what its scheduler trigger says it delivers
  (:meth:`home.scheduler.Trigger.deliveries`) and when
  (:class:`Timing`): a ``protocol.Trigger`` adds the events of the
  protocol trigger starting it, a state trigger sends when the appliance
  enters, leaves or stays in a state.

What the appliance does with an event comes from its type's contract
(:mod:`home.appliance.contract`), and the graph points out two mistakes
(:class:`Ignored`, :class:`AnotherStatesProperty`).

Nothing here is in words: :mod:`home.cli.flow` says it in English.

>>> from home.tests.cli.test_flow import built_example
>>> graph = Graph(built_example())
>>> for flow in graph.to("luce bagno"):
...     print(flow.sender.KIND, flow.names("light"))
protocol trigger ['forced.On']
schedule ['forced.Off']
schedule ['forced.Off']
schedule ['sleepiness.Awake']
schedule ['courtesy.On']
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

import home
from home.appliance import contract
from home.configuration.build import Home
from home.configuration.resource import Appliance, Performer, Schedule, Tagged
from home.configuration.wiring import reached_by
from home.explain.contracts import contract_of, ignores
from home.explain.events import event_name, event_type, matches, text
from home.scheduler.delivery import Action, Delivery, When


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

    def data(self) -> Dict[str, Any]:
        return {
            "kind": self.KIND,
            "performer": self.performer.name,
            "trigger": self.what(),
            "source": self.source,
        }

    def what(self) -> str:
        """
        The protocol trigger as written: its tag and its addresses.

        >>> from home.configuration.resource import Role, Source
        >>> button = Performer("pulsante", "luce", [], [], [],
        ...     Source("luci.yaml", 1), Role.INPUT)
        >>> switch = Tagged("knx.Switch", {"addresses": ["1/1/1", "1/1/2"]})
        >>> ProtocolSending(button, None, switch).what()
        'knx.Switch 1/1/1 1/1/2'

        When the written triggers don't match the built ones one by one:

        >>> ProtocolSending(button, None, None).what()
        'a protocol trigger'
        """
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
class Timing:
    """
    When a schedule's events arrive:

    - ``kind``: the schedule's type (``cron``, ``sun.phase``,
      ``state.entering.delay``…);
    - ``written``: its own fields as written, without its events and
      the performers it names: a cron's ``hour`` and ``minute``, a
      timeout;
    - ``when``: when it fires, or when the appliance enters, leaves or
      stays in a state (:class:`When`), in ``state``;
    - ``after``: the seconds it waits, if delayed;
    - ``started_by``: the performers whose protocol triggers start it, as
      the schedule names them;
    - ``cancelled_when``: when a delayed delivery still pending is
      cancelled.
    """

    kind: str
    written: Dict[str, Any]
    when: When
    state: Optional[str]
    after: Optional[float]
    started_by: Tuple[Any, ...]
    cancelled_when: Optional[When]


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

    def timing(self) -> "Timing":
        """
        When the events arrive.

        >>> from home.configuration.resource import Source
        >>> fade = Schedule("fade", "state.entering.delay", [], [], {},
        ...     Source("fade.yaml", 1))
        >>> ScheduleSending(fade, "players", Delivery((), When.ENTERING,
        ...     state="Fade In", after=8, cancelled_when=When.EXITING)).timing()
        Timing(kind='state.entering.delay', written={}, when=<When.ENTERING: 'when the appliance enters the state'>, state='Fade In', after=8, started_by=(), cancelled_when=<When.EXITING: 'when the appliance leaves the state'>)

        A cron's time is in what it writes:

        >>> morning = Schedule("svegli", "cron", [], [], {"hour": 7,
        ...     "minute": 30, "notify events": [Tagged("x.Event.On", "")]},
        ...     Source("wakeup.yaml", 1))
        >>> ScheduleSending(morning, "luci", Delivery(())).timing().written
        {'hour': 7, 'minute': 30}
        """
        delivery = self.delivery
        started_by: Tuple[Any, ...] = ()
        if delivery.armed_by:
            started_by = tuple(
                self.schedule.fields[starter]
                for starter in Schedule.STARTER_FIELDS
                if starter in self.schedule.fields
            )
        named = set(Schedule.PERFORMER_FIELDS)
        written = {
            name: value
            for name, value in self.schedule.fields.items()
            if name not in named and not _events(name, value)
        }
        return Timing(
            self.schedule.type,
            written,
            delivery.when,
            delivery.state,
            delivery.after,
            started_by,
            delivery.cancelled_when,
        )

    def data(self) -> Dict[str, Any]:
        """
        The sender, as data.

        >>> from home.configuration.resource import Source
        >>> fade = Schedule("fade", "state.entering.delay", [], [], {},
        ...     Source("fade.yaml", 1))
        >>> ScheduleSending(fade, "players", Delivery((), When.ENTERING,
        ...     state="Fade In", after=8, cancelled_when=When.EXITING)).data()
        {'kind': 'schedule', 'schedule': 'fade', 'type': 'state.entering.delay', 'through': 'players', 'when': 'entering', 'state': 'Fade In', 'after': 8, 'cancelled_when': 'exiting', 'source': 'fade.yaml:1'}
        """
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
        """
        The changes of state the event causes, from the type's contract;
        none for a type automate-home doesn't have.

        >>> from home.tests.cli.test_flow import built_example
        >>> from home.configuration.resource import Source
        >>> graph = Graph(built_example())
        >>> lamp = Appliance("lampada", "lamp", "", [], [], Source("a.yaml", 1))
        >>> graph.reaction(lamp, home.event.presence.Event.On)
        []
        """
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


def _events(name: str, value: Any) -> bool:
    """
    Whether a written field is a list of events: one holding events, or
    an empty one named after them.

    >>> presence = [Tagged("home.event.presence.Event.On", "")]
    >>> _events("notify events", presence), _events("hour", 30)
    (True, False)
    >>> _events("notify more events", []), _events("events_in_a_day", [])
    (True, False)
    """
    return isinstance(value, list) and (
        name.endswith("events")
        or any(isinstance(one, Tagged) for one in value)
    )
