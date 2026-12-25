# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What an appliance type manages, as data: its states, the events each state
reacts to and stores, what each state tells the commands, and the
transitions between states.

State machines aren't declarative: a state reacts to the event types in its
callables, stores the event types of its ``DEFAULTS``, and moves to another
state when a callable returns one. :func:`of` explores them: from the
initial state it notifies every member of every event each state reacts to
and records where it lands, breadth-first, until no new state appears.

The transitions are the *observed* ones, labelled with the event that
caused them. A state name is a class, while a state is a class plus the
events it stores, so one event can lead from one state to several (a sound
player forced on goes to Sleepy Forced On or Forced On): the contract lists
both and doesn't say which stored event decides.

Only enum events (forced, presence, sleepiness, …) are reacted to: valued
events (a volume, a brightness) are stored and read by the commands, and no
state has a callable for them. The exploration relies on it, and the tests
check it for every appliance type.

The events disabled come from the configuration (``events_disabled``), not
from the type: a contract has none.

>>> import home
>>> contract = of(home.appliance.light.Appliance)
>>> contract.initial
'Off'
>>> sorted(contract.states)
['Forced Off', 'Forced On', 'Off', 'On']
>>> print(contract.states["On"].attributes["is_on"])
True
>>> for transition in contract.transitions_from("Off"):
...     print(transition)
Off --home.appliance.light.event.forced.Event.On--> Forced On
Off --home.event.courtesy.Event.On--> On
Off --home.event.sun.brightness.Event.DeepDark--> On
"""

import collections
import enum
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional, Set, Tuple

import home
from home.appliance.attribute import mixin

# The most concrete states explored for one appliance type: today's largest,
# light.zone.hue, has a few hundred.
LIMIT = 20000


def name_of(event_type: type) -> str:
    """The name of an event type as a configuration's tags write it, e.g.
    ``!sound.player.event.volume.Event { value: 30 }``.

    >>> name_of(home.appliance.sound.player.event.volume.Event)
    'sound.player.event.volume.Event'
    >>> name_of(home.appliance.sound.player.event.forced.Event)
    'home.appliance.sound.player.event.forced.Event'
    >>> name_of(float)
    'builtins.float'
    """
    for name, registered in home.event.registry.items():
        if registered is event_type and name.endswith(
            "." + event_type.__name__
        ):
            return name
    for name in home.appliance.data.registry:
        if name.endswith("." + event_type.__name__):
            space: Any = home.appliance
            for part in name.split("."):
                space = getattr(space, part, None)
            if space is event_type:
                return name
    return "{}.{}".format(event_type.__module__, event_type.__qualname__)


def _short(event: enum.Enum) -> str:
    """An event as a transition shows it, by its tag.

    >>> _short(home.event.presence.Event.On)
    'home.event.presence.Event.On'
    """
    return "{}.{}".format(name_of(type(event)), event.name)


@dataclass(frozen=True)
class Transition:
    """A state change observed when a state is notified an event.

    >>> transition = Transition(
    ...     "Missed", "home.event.motion.Event.Spotted", "Spotted"
    ... )
    >>> print(transition)
    Missed --home.event.motion.Event.Spotted--> Spotted

    Transitions compare by value, so they can be looked up in a contract:

    >>> motion = of(home.appliance.sensor.motion.Appliance)
    >>> transition in motion.transitions
    True
    >>> Transition("Missed", "home.event.motion.Event.Missed", "Spotted") in (
    ...     motion.transitions
    ... )
    False
    """

    source: str
    event: str
    target: str

    def __str__(self) -> str:
        return "{} --{}--> {}".format(self.source, self.event, self.target)


@dataclass
class StateContract:
    """
    One state, by name (its ``VALUE``).

    - ``reacts_to``: the event types it has a callable for;
    - ``stores``: the event types it keeps, whatever it reacts to;
    - ``attributes``: what it tells the commands. A boolean attribute has
      its value (``is_on: True``); a value attribute names the event type
      backing it in this state (``volume``: ``…sleepy_volume.Event`` in
      Sleepy Forced On), or None when the state has none;
    - ``forced``: the event type that forces it.

    A sound player forced on while sleepy plays at the sleepy volume:

    >>> player = of(home.appliance.sound.player.Appliance)
    >>> sleepy = player.states["Sleepy Forced On"]
    >>> sleepy.attributes["is_on"], sleepy.attributes["is_fading"]
    (True, False)
    >>> sleepy.attributes["volume"]
    'sound.player.event.sleepy_volume.Event'
    >>> sleepy.forced
    'home.appliance.sound.player.event.forced.Event'
    >>> "home.event.sleepiness.Event" in sleepy.reacts_to
    True

    A sensor can't be forced:

    >>> motion = of(home.appliance.sensor.motion.Appliance)
    >>> print(motion.states["Spotted"].forced)
    None
    """

    name: str
    reacts_to: List[str] = field(default_factory=list)
    stores: List[str] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)
    forced: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """The state as plain data, its lists sorted.

        >>> state = StateContract(
        ...     "On",
        ...     reacts_to=["home.event.presence.Event"],
        ...     stores=["home.event.presence.Event"],
        ...     attributes={"is_on": True},
        ... )
        >>> from pprint import pprint
        >>> pprint(state.to_dict())
        {'attributes': {'is_on': True},
         'forced': None,
         'reacts to': ['home.event.presence.Event'],
         'stores': ['home.event.presence.Event']}
        """
        return {
            "reacts to": sorted(self.reacts_to),
            "stores": sorted(self.stores),
            "attributes": dict(sorted(self.attributes.items())),
            "forced": self.forced,
        }


@dataclass
class Contract:
    """The contract of an appliance type.

    >>> motion = of(home.appliance.sensor.motion.Appliance)
    >>> motion.type
    'home.appliance.sensor.motion.Appliance'
    >>> motion.initial, list(motion.states), motion.complete
    ('Missed', ['Missed', 'Spotted'], True)
    """

    type: str
    initial: str
    states: Dict[str, StateContract]
    transitions: List[Transition]
    complete: bool  # False when the exploration stopped at LIMIT

    def transitions_from(self, state: str) -> List[Transition]:
        """The transitions leaving a state.

        >>> light = of(home.appliance.light.indoor.dimmerable.Appliance)
        >>> for transition in light.transitions_from("Forced Show"):
        ...     print(transition.event.rsplit(".", 3)[-3:], transition.target)
        ['forced', 'Event', 'Not'] Off
        ['forced', 'Event', 'Off'] Off
        ['presence', 'Event', 'Off'] Off
        """
        return [t for t in self.transitions if t.source == state]

    def transitions_to(self, state: str) -> List[Transition]:
        """The transitions entering a state.

        >>> light = of(home.appliance.light.indoor.dimmerable.Appliance)
        >>> for transition in light.transitions_to("Forced Show"):
        ...     print(transition.source, transition.event)
        Off home.appliance.light.indoor.dimmerable.event.forced.Event.Show
        """
        return [t for t in self.transitions if t.target == state]

    def to_dict(self) -> Dict[str, Any]:
        """The contract as plain data, in a stable order: states by name,
        transitions by source, event and target. It can be written as JSON
        or YAML as it is.

        >>> import json
        >>> data = of(home.appliance.sensor.motion.Appliance).to_dict()
        >>> list(data)
        ['type', 'initial', 'complete', 'states', 'transitions']
        >>> for transition in data["transitions"]:
        ...     print(transition)
        ['Missed', 'home.event.motion.Event.Spotted', 'Spotted']
        ['Spotted', 'home.event.motion.Event.Missed', 'Missed']
        >>> json.loads(json.dumps(data)) == data
        True
        """
        return {
            "type": self.type,
            "initial": self.initial,
            "complete": self.complete,
            "states": {
                name: self.states[name].to_dict()
                for name in sorted(self.states)
            },
            "transitions": [
                [t.source, t.event, t.target]
                for t in sorted(
                    self.transitions,
                    key=lambda t: (t.source, t.event, t.target),
                )
            ],
        }

    @property
    def fingerprint(self) -> str:
        """A hash of :meth:`to_dict`: equal fingerprints mean the type
        manages the same states, events, attributes and transitions.

        >>> light = of(home.appliance.light.Appliance)
        >>> len(light.fingerprint)
        64
        >>> light.fingerprint == of(home.appliance.light.Appliance).fingerprint
        True
        >>> presence = of(home.appliance.light.presence.Appliance)
        >>> light.fingerprint == presence.fingerprint
        False
        """
        data = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _key(state: Any) -> Tuple[Any, ...]:
    """What tells two concrete states apart: their class, the events they
    store and the events disabled."""
    return (
        type(state),
        tuple((name_of(t), str(e)) for t, e in state._events.items()),
        tuple(sorted(str(e) for e in state._disabled)),
    )


def reacting_to(state: Any) -> List[enum.EnumMeta]:
    """The event types a concrete state has a callable for.

    A callable registered under anything but an event type, e.g. an event
    (``sensor.alarm``) or a metaclass (``light.indoor.dimmerable``'s show
    period and waveform), is never run, and is left out.

    >>> import home
    >>> state = home.appliance.light.Appliance("lamp")._state
    >>> [name_of(t) for t in reacting_to(state)]  # doctest: +NORMALIZE_WHITESPACE
    ['home.event.courtesy.Event', 'home.event.sun.brightness.Event',
     'home.appliance.light.event.forced.Event']
    """
    return [key for key in state._callables if isinstance(key, enum.EnumMeta)]


def _attributes(state: Any) -> Dict[str, Any]:
    """What a concrete state tells the commands: the value of each boolean
    attribute, the event type backing each valued one.

    >>> state = home.appliance.light.indoor.dimmerable.Appliance("x")._state
    >>> rhythm = _attributes(state.next(state.forced_enum.CircadianRhythm))
    >>> for name in ("is_on", "is_circadian_rhythm", "is_showing"):
    ...     print(name, rhythm[name])
    is_on True
    is_circadian_rhythm True
    is_showing False
    >>> rhythm["brightness"]
    'light.event.circadian_rhythm.brightness.Event'
    >>> rhythm["starting_brightness"]
    'light.event.show.starting_brightness.Event'
    """
    attributes: Dict[str, Any] = {}
    for klass in type(state).__mro__:
        if klass.__module__ != mixin.__name__:
            continue
        for name, value in vars(klass).items():
            if not isinstance(value, property) or name in attributes:
                continue
            backing = name.upper() + "_EVENT"
            if hasattr(state, backing):
                event_type = getattr(state, backing)
                attributes[name] = name_of(event_type) if event_type else None
            else:
                attributes[name] = getattr(state, name)
    return attributes


def _forced(state: Any) -> Optional[str]:
    """The forced event type, or None for a state that can't be forced (a
    sensor's ``forced_enum`` is an empty list)."""
    forced = state.forced_enum
    return name_of(forced) if isinstance(forced, type) else None


def _describe(state: Any, states: Dict[str, StateContract]) -> None:
    """Add the state's name to the contract the first time it's reached."""
    if state.VALUE not in states:
        states[state.VALUE] = StateContract(
            state.VALUE,
            stores=sorted({name_of(type(e)) for e in state.DEFAULTS}),
            attributes=_attributes(state),
            forced=_forced(state),
        )


def of(appliance_type: type) -> Contract:
    """
    The contract of an appliance type.

    :param appliance_type: an :class:`home.appliance.Appliance` subclass,
        e.g. ``home.appliance.sound.player.Appliance``
    """
    start = appliance_type("contract")._state
    seen: Set[Tuple[Any, ...]] = {_key(start)}
    queue: Deque[Any] = collections.deque([start])
    states: Dict[str, StateContract] = {}
    _describe(start, states)
    transitions: Set[Transition] = set()
    while queue and len(seen) < LIMIT:
        state = queue.popleft()
        contract = states[state.VALUE]
        for event_type in reacting_to(state):
            if name_of(event_type) not in contract.reacts_to:
                contract.reacts_to.append(name_of(event_type))
            members: List[enum.Enum] = list(event_type)
            for event in members:
                reached = state.next(event)
                if reached.VALUE != state.VALUE:
                    transitions.add(
                        Transition(state.VALUE, _short(event), reached.VALUE)
                    )
                if _key(reached) not in seen:
                    seen.add(_key(reached))
                    queue.append(reached)
                    _describe(reached, states)
    return Contract(
        name_of(appliance_type),
        start.VALUE,
        states,
        sorted(transitions, key=_order(states)),
        complete=not queue,
    )


def _order(states: Dict[str, StateContract]):
    """Transitions in the order states were reached, then by event."""
    position = {name: number for number, name in enumerate(states)}

    def key(transition: Transition) -> Tuple[int, int, str]:
        return (
            position[transition.source],
            position[transition.target],
            transition.event,
        )

    return key
