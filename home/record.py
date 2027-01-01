# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What the brain did, and why: one :class:`Record` for every delivery of
events to an appliance (majamassarini/homino#201).

A record says where the events came from (its source), what each of them
did to the appliance's state, the commands sent, the timers armed and
cancelled, and which record led to it (``caused_by``): a state schedule
started by a change, at once or after a delay, carries the id of that
change's record, so a reader can follow the chain of causes back to a
button, a cron or a sensor.

>>> import home
>>> player = home.appliance.sound.player
>>> appliance = player.Appliance("player", [])
>>> old_state = appliance.state
>>> _, new_state = appliance.notify(player.event.forced.Event.On)
>>> record = Record.of(
...     "1700000000000-0",
...     1700000000.0,
...     appliance,
...     Schedule("switch the player on", "cron", "player commands"),
...     [player.event.forced.Event.On],
...     old_state,
...     new_state,
...     None,
... )
>>> record.old_state, record.new_state, record.changes
('Off', 'Sleepy Forced On', True)
>>> record.events
[Event(name='home.appliance.sound.player.event.forced.Event.On', value=None, outcome=<Outcome.CHANGED: 'changed'>)]
>>> Record.from_dict(record.to_dict()) == record
True
"""

import dataclasses
import enum
import functools
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union

import home
from home.appliance import contract


class Outcome(str, enum.Enum):
    """What an event did to the state it was delivered to."""

    #: the state changed: another VALUE
    CHANGED = "changed"
    #: same VALUE, but the state keeps the event's new value
    STORED = "stored"
    #: the state has the event already: nothing changed
    UNCHANGED = "unchanged"
    #: the state neither reacts to the event nor keeps it
    IGNORED = "ignored"
    #: the event is disabled in the state
    DISABLED = "disabled"


def named(event: Any) -> Tuple[str, Optional[str]]:
    """
    An event's name, as the appliances' contracts write it, and its value
    as text: with the member for an enum event and no value, the type
    alone for a valued one.

    >>> import home
    >>> named(home.appliance.light.event.forced.Event.On)
    ('home.appliance.light.event.forced.Event.On', None)
    >>> named(home.appliance.light.event.brightness.Event(40))
    ('light.event.brightness.Event', '40')
    """
    name = contract.name_of(type(event))
    if isinstance(event, enum.Enum):
        return "{}.{}".format(name, event.name), None
    if isinstance(event, home.appliance.event.Int):  # Float, Str too
        return name, str(event.value)
    # a sensor's plain value, e.g. a thermometer's float
    return name, str(event)


@dataclasses.dataclass(frozen=True)
class Event:
    """
    An event delivered, and what it did.

    >>> import home
    >>> light = home.appliance.light
    >>> state = light.Appliance("lamp", []).state
    >>> Event.of(light.event.forced.Event.On, state, state.next(light.event.forced.Event.On))
    Event(name='home.appliance.light.event.forced.Event.On', value=None, outcome=<Outcome.CHANGED: 'changed'>)
    >>> Event.of(home.event.presence.Event.On, state, state.next(home.event.presence.Event.On))
    Event(name='home.event.presence.Event.On', value=None, outcome=<Outcome.IGNORED: 'ignored'>)
    """

    #: its full name, as the configuration's tags write it: with the
    #: member for an enum event, the type alone for a valued one
    name: str
    #: a valued event's value, as text (a sensor's plain value too, as a
    #: thermometer's float); None for an enum event
    value: Optional[str]
    outcome: Outcome

    @classmethod
    def of(cls, event: Any, old_state: Any, new_state: Any) -> "Event":
        """The event, with what it did taking old_state to new_state."""
        name, value = named(event)
        return cls(name, value, outcome(event, old_state, new_state))

    @classmethod
    def each(cls, events: Iterable[Any], old_state: Any) -> List["Event"]:
        """
        The events delivered one after the other, starting from old_state,
        each with what it did. They are replayed on copies: old_state
        doesn't change.

        >>> import home
        >>> light = home.appliance.light
        >>> state = light.Appliance("lamp", []).state
        >>> forced = light.event.forced.Event
        >>> [e.outcome.value for e in Event.each([forced.On, forced.On], state)]
        ['changed', 'unchanged']
        """
        result = []
        state = old_state
        for event in events:
            next_state = state.next(event)
            result.append(cls.of(event, state, next_state))
            state = next_state
        return result


def outcome(event: Any, old_state: Any, new_state: Any) -> Outcome:
    """
    What event did, taking old_state to new_state.

    >>> import home
    >>> player = home.appliance.sound.player
    >>> off = player.Appliance("player", []).state
    >>> def did(event, state):
    ...     return outcome(event, state, state.next(event)).value
    >>> did(player.event.forced.Event.On, off)  # Off becomes Sleepy Forced On
    'changed'
    >>> did(player.event.volume.Event(30), off)  # Off keeps the volume
    'stored'
    >>> did(home.event.sleepiness.Event.Sleepy, off)  # it is Sleepy already
    'unchanged'
    >>> did(home.event.sun.brightness.Event.Dark, off)  # nothing in Off cares
    'ignored'
    >>> off.disable(player.event.forced.Event.On)
    >>> did(player.event.forced.Event.On, off)
    'disabled'
    """
    if not old_state.is_enabled(event):
        return Outcome.DISABLED
    if old_state.VALUE != new_state.VALUE:
        return Outcome.CHANGED
    if old_state != new_state:
        return Outcome.STORED
    kept = {type(e) for e in old_state.events}
    if type(event) in contract.reacting_to(old_state) or type(event) in kept:
        return Outcome.UNCHANGED
    return Outcome.IGNORED


@dataclasses.dataclass(frozen=True)
class ProtocolTrigger:
    """Events a device sent: a performer's protocol trigger matched a
    message from the bus."""

    #: the performer whose trigger matched
    performer: str
    #: the protocol trigger's name
    trigger: str
    #: the type of its message, e.g. knx_plugin.trigger.dpt_switch.On
    message: str
    KIND = "protocol trigger"

    @classmethod
    def of(cls, performer: Any, matched: List[Any]) -> "ProtocolTrigger":
        """
        The source of what the matched protocol triggers of performer
        delivered: named by them all when more than one matched.

        >>> import home
        >>> class On:  # a plugin's protocol trigger
        ...     name = "the switch on"
        >>> ProtocolTrigger.of(home.Performer("switch", None, [], []), [On()])  # doctest: +ELLIPSIS
        ProtocolTrigger(performer='switch', trigger='the switch on', message='...On')
        """
        return cls(
            performer.name,
            ", ".join(_name(trigger) for trigger in matched),
            ", ".join(
                "{}.{}".format(type(t).__module__, type(t).__qualname__)
                for t in matched
            ),
        )

    @classmethod
    def of_all(cls, matches: List[Any]) -> "ProtocolTrigger":
        """
        The source of one bus message that the protocol triggers of several
        performers matched, delivered as one (homino#91): named by every
        performer and trigger, in order.

        :param matches: (performer, its matched protocol triggers) pairs

        >>> import home
        >>> class Scene:  # a plugin's protocol trigger
        ...     def __init__(self, name):
        ...         self.name = name
        >>> source = ProtocolTrigger.of_all([
        ...     (home.Performer("scene on", None, [], []), [Scene("scene 15")]),
        ...     (home.Performer("scene hue", None, [], []), [Scene("scene 15 hue")])])
        >>> (source.performer, source.trigger)
        ('scene on, scene hue', 'scene 15, scene 15 hue')

        One performer, as :py:meth:`of`:

        >>> ProtocolTrigger.of_all([(home.Performer("switch", None, [], []),
        ...     [Scene("on")])]) == ProtocolTrigger.of(
        ...     home.Performer("switch", None, [], []), [Scene("on")])
        True
        """
        sources = [
            cls.of(performer, matched) for performer, matched in matches
        ]
        return cls(
            ", ".join(s.performer for s in sources),
            ", ".join(s.trigger for s in sources),
            ", ".join(s.message for s in sources),
        )


def _name(trigger: Any) -> str:
    """A protocol trigger's name: plugins' triggers have one, the type's
    name otherwise."""
    try:
        return str(trigger.name)
    except AttributeError:
        return type(trigger).__name__


def matching(performer: Any, description: Any) -> List[Any]:
    """
    The protocol triggers of performer that a message description
    triggers, as :py:meth:`home.Performer.update_by` finds them; a trigger
    failing to tell is left out.

    >>> class Button:
    ...     def __init__(self, name):
    ...         self.name = name
    ...     def is_triggered(self, description):
    ...         return description == self.name
    >>> class Broken:
    ...     def is_triggered(self, description):
    ...         raise ValueError("no value in the description")
    >>> class Performer:
    ...     triggers = [Button("on"), Button("off"), Broken()]
    >>> [trigger.name for trigger in matching(Performer(), "on")]
    ['on']
    """
    matched = []
    for trigger in performer.triggers:
        try:
            if trigger.is_triggered(description):
                matched.append(trigger)
        except Exception:
            continue
    return matched


@dataclasses.dataclass(frozen=True)
class Schedule:
    """Events a schedule delivered."""

    #: the schedule's name
    name: str
    #: its type, as the configuration writes it, e.g. state.entering.delay
    type: str
    #: the performer it delivered through
    performer: str
    KIND = "schedule"


@dataclasses.dataclass(frozen=True)
class WebUI:
    """A change made from the web UI. Like a button, it names no user."""

    KIND = "web UI"


Source = Union[ProtocolTrigger, Schedule, WebUI]
SOURCES = {
    source.KIND: source for source in (ProtocolTrigger, Schedule, WebUI)
}


def schedule_type(trigger: Any) -> str:
    """
    A scheduler trigger's type, as the configuration writes it.

    >>> import home
    >>> schedule_type(home.scheduler.trigger.state.entering.delay.Trigger("t", [], "On", 5))
    'state.entering.delay'
    """
    return type(trigger).__module__.replace("home.scheduler.trigger.", "", 1)


def cancelled_when(schedule: Any) -> Optional[str]:
    """
    When a timer schedule armed is cancelled before it's due: "exiting"
    (the appliance leaves the schedule's state), "entering" (it enters it
    again), or None.

    >>> import home
    >>> cancelled_when(home.scheduler.trigger.state.entering.delay.Trigger("t", [], "On", 5))
    'exiting'
    >>> print(cancelled_when(home.scheduler.trigger.cron.Trigger("t", [], hour=21)))
    None
    """
    if isinstance(schedule, home.scheduler.trigger.state.delay.Trigger):
        if schedule.CANCELLED_WHEN is not None:
            return schedule.CANCELLED_WHEN.name.lower()
    return None


@dataclasses.dataclass(frozen=True)
class Armed:
    """
    A timer armed: its schedule delivers when it's due.

    >>> Armed("fade in join group", "join bath group", 1700000300.0, "exiting")
    Armed(schedule='fade in join group', performer='join bath group', due=1700000300.0, cancelled_when='exiting')
    """

    schedule: str
    performer: str
    #: when it's due, as a POSIX timestamp
    due: float
    #: when it's cancelled before it's due: "exiting" (when the appliance
    #: leaves its state), "entering" (when it enters it again), or None
    cancelled_when: Optional[str]


@dataclasses.dataclass(frozen=True)
class Cancelled:
    """A pending timer cancelled: its schedule won't deliver."""

    schedule: str
    performer: str


@functools.lru_cache(maxsize=None)
def has_one_state(appliance_type: type) -> bool:
    """
    Whether the appliance type has a single state, as a thermometer: only
    its values change.

    >>> import home
    >>> has_one_state(home.appliance.sensor.thermometer.Appliance)
    True
    >>> has_one_state(home.appliance.light.Appliance)
    False
    """
    return len(contract.of(appliance_type).states) == 1


@dataclasses.dataclass
class Record:
    """One delivery of events to an appliance, and what it did."""

    #: its id: the id of its entries in the Redis streams
    id: str
    #: when, as a POSIX timestamp
    time: float
    appliance: str
    source: Source
    #: the state before and after, as the appliance shows it: its VALUE
    #: ("Forced On"), or a single-state type's value ("21.5 centigrade")
    old_state: str
    new_state: str
    events: List[Event]
    #: whether it is a change: the state's VALUE changed or, for a type
    #: with a single state, one of its values
    changes: bool
    #: the id of the record that led to it, or None
    caused_by: Optional[str]
    #: the commands sent, as text
    commands: List[str]
    armed: List[Armed]
    cancelled: List[Cancelled]

    @classmethod
    def of(
        cls,
        id: str,
        time: float,
        appliance: home.Appliance,
        source: Source,
        events: Iterable[Any],
        old_state: Any,
        new_state: Any,
        caused_by: Optional[str],
    ) -> "Record":
        """The record of events delivered to appliance, which took it from
        old_state to new_state."""
        delivered = Event.each(events, old_state)
        if has_one_state(type(appliance)):
            changes = old_state != new_state
        else:
            changes = old_state.VALUE != new_state.VALUE
        return cls(
            id,
            time,
            appliance.name,
            source,
            old_state.compute(),
            new_state.compute(),
            delivered,
            changes,
            caused_by,
            [],
            [],
            [],
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        The record as plain data, for JSON: its source says its kind.

        >>> record = Record("1-0", 0.0, "lamp", Schedule("at sunset", "sun.sunset", "lamp commands"),
        ...                 "Off", "On", [Event("home.event.sun.phase.Event.Sunset", None, Outcome.CHANGED)],
        ...                 True, None, [], [], [])
        >>> data = record.to_dict()
        >>> data["source"]
        {'name': 'at sunset', 'type': 'sun.sunset', 'performer': 'lamp commands', 'kind': 'schedule'}
        >>> data["events"]
        [{'name': 'home.event.sun.phase.Event.Sunset', 'value': None, 'outcome': 'changed'}]
        """
        data = dataclasses.asdict(self)
        data["source"] = dict(
            dataclasses.asdict(self.source), kind=self.source.KIND
        )
        for event in data["events"]:
            event["outcome"] = event["outcome"].value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Record":
        """A record from what :meth:`to_dict` gave."""
        source = dict(data["source"])
        kind = source.pop("kind")
        return cls(
            data["id"],
            data["time"],
            data["appliance"],
            SOURCES[kind](**source),
            data["old_state"],
            data["new_state"],
            [
                Event(e["name"], e["value"], Outcome(e["outcome"]))
                for e in data["events"]
            ],
            data["changes"],
            data["caused_by"],
            list(data["commands"]),
            [Armed(**a) for a in data["armed"]],
            [Cancelled(**c) for c in data["cancelled"]],
        )


class Ids(object):
    """
    Record ids, as Redis stream ids (``<milliseconds>-<sequence>``),
    always increasing: two records in the same millisecond get a higher
    sequence.

    >>> ids = Ids()
    >>> ids.next(1700000000.0001), ids.next(1700000000.0002), ids.next(1700000001.0)
    ('1700000000000-0', '1700000000000-1', '1700000001000-0')
    """

    def __init__(self) -> None:
        self._last = (0, -1)

    def next(self, time: float) -> str:
        milliseconds = int(time * 1000)
        last_milliseconds, last_sequence = self._last
        if milliseconds <= last_milliseconds:
            self._last = (last_milliseconds, last_sequence + 1)
        else:
            self._last = (milliseconds, 0)
        return "{}-{}".format(*self._last)
