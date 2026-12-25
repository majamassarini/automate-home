# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What an appliance does with the events the configuration sends it, state
by state: the data ``homectl describe appliance`` shows, and the web UI's
details.

For each state of the appliance's type (:class:`State`): the event types
it reacts to, and those of them nothing in the configuration sends; the
event types it keeps; the changes of state the events cause (:class:`Change`),
with who sends each event; and, for each property (a volume, a
brightness…), the event that sets it in that state and who sends it
(:class:`Property`). Then the events sent to the appliance that its type
doesn't use (:class:`NotUsed`).

Senders are :class:`home.configuration.wiring.Sending`: who writes the
events, as the configuration writes them, with the file and line.

>>> from home.tests.configuration.test_wiring import EXAMPLE
>>> description = Description.of(EXAMPLE, "Sonos Bagno")
>>> off = description.state("Off")
>>> [(c.event, c.to) for c in off.changes if c.sent_by]
[('home.event.sleepiness.Event.Awake', ['Fade In']), ('home.appliance.sound.player.event.forced.Event.On', ['Sleepy Forced On', 'Forced On'])]
>>> volume = off.property("volume")
>>> volume.event, [str(s.by.source) for s in volume.sent_by]
('sound.player.event.volume.Event', ['sonos/wakeup.yaml:16'])
>>> [n.event for n in description.not_used]
['home.appliance.light.event.forced.Event.On']
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from home.appliance import contract
from home.configuration import Configuration
from home.configuration.resource import Performer
from home.configuration.wiring import Around, Sending
from home.explain.contracts import contract_of, ignores


@dataclass(frozen=True)
class Change:
    """An event leaving a state, the states it leads to, and who sends
    it."""

    event: str
    to: List[str]
    sent_by: List[Sending]


@dataclass(frozen=True)
class Property:
    """A property of a state (``volume``), the event type setting it in
    that state, and who sends it."""

    attribute: str
    event: str
    sent_by: List[Sending]


@dataclass(frozen=True)
class State:
    """
    One state of the appliance's type, with what the configuration sends.

    - ``reacts_to``: the event types it has a callable for;
    - ``never_sent``: those of them nothing sends;
    - ``keeps``: the event types it keeps;
    - ``changes``: the events leaving it;
    - ``properties``: its value properties;
    - ``flags``: its boolean attributes (``is_on``).
    """

    name: str
    reacts_to: List[str]
    never_sent: List[str]
    keeps: List[str]
    changes: List[Change]
    properties: List[Property]
    flags: Dict[str, bool]

    @classmethod
    def of(
        cls,
        found_contract: contract.Contract,
        state: contract.StateContract,
        sendings: List[Sending],
    ) -> "State":
        """
        A state of a contract, with the sendings to the appliance.

        >>> from home.explain.contracts import contract_of
        >>> player = contract_of("sound.player")
        >>> sleepy = State.of(player, player.states["Sleepy Forced On"], [])
        >>> sleepy.property("volume")
        Property(attribute='volume', event='sound.player.event.sleepy_volume.Event', sent_by=[])
        >>> sleepy.flags["is_on"]
        True
        """
        changes: Dict[str, List[str]] = {}
        for transition in found_contract.transitions_from(state.name):
            changes.setdefault(transition.event, []).append(transition.target)
        return cls(
            state.name,
            list(state.reacts_to),
            [
                event_type
                for event_type in state.reacts_to
                if not sent(event_type, sendings)
            ],
            list(state.stores),
            [
                Change(event, to, senders(event, sendings))
                for event, to in changes.items()
            ],
            [
                Property(attribute, event, senders(event, sendings))
                for attribute, event in state.attributes.items()
                if isinstance(event, str)
            ],
            {
                attribute: value
                for attribute, value in state.attributes.items()
                if isinstance(value, bool)
            },
        )

    def property(self, attribute: str) -> Property:
        """
        One of its properties, by name.

        >>> from home.explain.contracts import contract_of
        >>> motion = contract_of("sensor.motion")
        >>> State.of(motion, motion.states["Missed"], []).property("volume")
        Traceback (most recent call last):
        ...
        KeyError: 'volume'

        :raises KeyError: when the state has no such property
        """
        for found in self.properties:
            if found.attribute == attribute:
                return found
        raise KeyError(attribute)


@dataclass(frozen=True)
class NotUsed:
    """An event sent to the appliance that no state of its type reacts to
    or keeps, and who sends it."""

    event: str
    sent_by: List[Sending]


@dataclass(frozen=True)
class Description:
    """
    An appliance, what is wired to it (``around``) and, when automate-home
    has its type, its initial state, its states and the events sent that
    its type doesn't use. For a type automate-home doesn't have,
    ``initial`` is None and ``states`` and ``not_used`` are empty.
    """

    around: Around
    initial: Optional[str]
    states: List[State]
    not_used: List[NotUsed]

    @classmethod
    def of(cls, configuration: Configuration, name: str) -> "Description":
        """
        The description of an appliance of the configuration.

        >>> from home.tests.configuration.test_wiring import EXAMPLE
        >>> Description.of(EXAMPLE, "Sonos Bagno").initial
        'Off'

        :raises KeyError: when the configuration has no such appliance
        """
        around = Around.of(configuration, name)
        sendings = around.sendings()
        found_contract = contract_of(around.appliance.type)
        if found_contract is None:
            return cls(around, None, [], [])
        return cls(
            around,
            found_contract.initial,
            [
                State.of(found_contract, state, sendings)
                for state in found_contract.states.values()
            ],
            not_used(around, sendings),
        )

    @property
    def known(self) -> bool:
        """
        Whether automate-home has the appliance's type.

        >>> from home.tests.configuration.test_wiring import EXAMPLE
        >>> Description.of(EXAMPLE, "Sonos Bagno").known
        True
        """
        return self.initial is not None

    def state(self, name: str) -> State:
        """
        One of its states, by name.

        >>> from home.tests.configuration.test_wiring import EXAMPLE
        >>> Description.of(EXAMPLE, "Sonos Bagno").state("Spotted")
        Traceback (most recent call last):
        ...
        KeyError: 'Spotted'

        :raises KeyError: when the type has no such state
        """
        for found in self.states:
            if found.name == name:
                return found
        raise KeyError(name)


def sent(event_type: str, sendings: List[Sending]) -> bool:
    """
    Whether something sends an event of that type: the type itself for a
    valued event, one of its members for an enum.

    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> sendings = Around.of(EXAMPLE, "Sonos Bagno").sendings()
    >>> sent("home.event.sleepiness.Event", sendings)
    True
    >>> sent("home.event.presence.Event", sendings)
    False
    """
    return any(
        name == event_type or name.startswith(event_type + ".")
        for sending in sendings
        for name in sending.names()
    )


def not_used(around: Around, sendings: List[Sending]) -> List[NotUsed]:
    """
    The events sent that no state of the type reacts to or keeps, except
    a performer's events that its schedules pass on (a sensor's events,
    sent to the appliances they are for).

    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> around = Around.of(EXAMPLE, "Sonos Bagno")
    >>> [n.event for n in not_used(around, around.sendings())]
    ['home.appliance.light.event.forced.Event.On']
    """
    found: List[str] = []
    for sending in sendings:
        if isinstance(sending.by, Performer) and around.passed_on(sending.by):
            continue
        for name in sending.names():
            if ignores(around.appliance.type, name) and name not in found:
                found.append(name)
    return [NotUsed(name, senders(name, sendings)) for name in found]


def senders(event: str, sendings: List[Sending]) -> List[Sending]:
    """
    The sendings writing an event, by its name.

    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> sendings = Around.of(EXAMPLE, "Sonos Bagno").sendings()
    >>> [str(s.by.source) for s in senders("sound.player.event.volume.Event",
    ...     sendings)]
    ['sonos/wakeup.yaml:16']
    """
    return [sending for sending in sendings if event in sending.names()]
