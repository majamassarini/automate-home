# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What a configuration wires around one appliance, as it is written: its
performers, the groups they join, the schedules sending to them and the
events each of these writes for it.

This module reads what the configuration says. Which events a scheduler
trigger really delivers, and in which order (a ``protocol.Trigger``
replays its protocol trigger's events), the built scheduler triggers say
themselves (:meth:`home.scheduler.Trigger.deliveries`), and ``homectl
events`` shows it (:mod:`home.explain.flow`).

>>> from home.tests.configuration.test_wiring import EXAMPLE
>>> around = Around.of(EXAMPLE, "Sonos Bagno")
>>> [p.name for p in around.performers]
['sonos commands bath', 'sonos triggers bath']
>>> [g.name for g in around.groups]
['sound players commands for wakeup bath']
>>> for sending in around.sendings()[:3]:
...     print(sending)
performer 'sonos triggers bath' (knx_plugin.trigger.dpt_switch.On): home.appliance.sound.player.event.forced.Event.On
schedule 'wake up' (cron, through 'sound players commands for wakeup bath'): home.event.sleepiness.Event.Awake
schedule 'turn sonos off after 1 hours' (protocol.delay.own_events, through 'sonos commands bath'): home.appliance.sound.player.event.forced.Event.Off
"""

from dataclasses import dataclass
from typing import Any, ClassVar, List, Optional, Tuple, Union

from home.configuration.configuration import Configuration
from home.configuration.resource import (
    Appliance,
    Group,
    Performer,
    Schedule,
    Tagged,
)


def event_name(event: Any) -> Optional[str]:
    """
    The name of a written event, as an appliance contract names it: the
    tag of an event with values (``…forced.Event.On``), or of an event
    carrying a value (``sound.player.event.volume.Event``).

    >>> event_name(Tagged("home.event.presence.Event.On", ""))
    'home.event.presence.Event.On'
    >>> event_name(Tagged("sound.player.event.volume.Event", {"value": 15}))
    'sound.player.event.volume.Event'
    >>> print(event_name(30))
    None
    """
    return event.tag if isinstance(event, Tagged) else None


def trigger_events(trigger: Any) -> List[Any]:
    """
    The events a protocol trigger writes, as written.

    >>> trigger_events(Tagged("knx_plugin.trigger.dpt_switch.On",
    ...     {"addresses": [], "events": [Tagged("home.event.presence.Event.On", "")]}))
    [!home.event.presence.Event.On '']
    >>> trigger_events(Tagged("knx_plugin.trigger.dpt_switch.On", None))
    []
    """
    if isinstance(trigger, Tagged) and isinstance(trigger.value, dict):
        return list(trigger.value.get("events") or [])
    return []


def passes_on(schedule: Schedule) -> bool:
    """
    Whether the schedule also sends the events of the protocol triggers of
    its ``when triggered performers``: every protocol type does, except
    those sending only their own events. It reads the configuration; the
    built scheduler trigger says what it really delivers
    (:meth:`home.scheduler.Trigger.deliveries`).

    >>> from home.configuration.resource import Source
    >>> def schedule(type):
    ...     return Schedule("s", type, [], [], {}, Source("s.yaml", 1))
    >>> passes_on(schedule("protocol")), passes_on(schedule("protocol.timer"))
    (True, True)
    >>> passes_on(schedule("protocol.delay.own_events")), passes_on(schedule("cron"))
    (False, False)
    """
    return (
        schedule.type.startswith("protocol")
        and schedule.type not in Wired.OWN_EVENTS_ONLY
    )


def performers_named(
    configuration: Configuration, name: str
) -> List[Performer]:
    """The performer with that name, or the performers in the group with
    that name."""
    found = configuration.performer(name)
    return [found] if found is not None else configuration.performers_in(name)


def reached_by(
    configuration: Configuration, schedule: Schedule
) -> List[Tuple[str, Performer]]:
    """
    The performers a schedule sends to, each with the group or performer
    it goes through, in the schedule's order.

    >>> from home.tests.configuration.test_wiring import EXAMPLE
    >>> [(through, p.name) for through, p in
    ...  reached_by(EXAMPLE, EXAMPLE.schedule("wake up"))]
    [('sound players commands for wakeup bath', 'sonos commands bath')]
    """
    found = []
    for name in sorted(schedule.for_groups) + sorted(schedule.for_performers):
        for performer in performers_named(configuration, name):
            found.append((name, performer))
    return found


@dataclass(frozen=True)
class Sending:
    """
    Events a performer or a schedule writes for an appliance.

    - ``by``: the performer, for the events of one of its protocol
      triggers, or the schedule;
    - ``through``: the protocol trigger's tag, or the group or the
      performer the schedule sends to;
    - ``field``: the field the events are written in, e.g. ``events`` or
      ``notify more events``;
    - ``events``: the events, as written.
    """

    by: Union[Performer, Schedule]
    through: str
    field: str
    events: List[Any]

    def names(self) -> List[str]:
        """The events' names, without what isn't an event."""
        return [n for n in map(event_name, self.events) if n is not None]

    def sender(self) -> str:
        """
        Who sends, in words.

        >>> from home.configuration.resource import Source
        >>> wake_up = Schedule("wake up", "cron", ["bath"], [], {},
        ...     Source("wakeup.yaml", 1))
        >>> Sending(wake_up, "bath", "notify events", []).sender()
        "schedule 'wake up' (cron, through 'bath')"
        >>> Sending(wake_up, "bath", "and notify new events", []).sender()
        "schedule 'wake up' (cron, through 'bath', and notify new events)"
        """
        if isinstance(self.by, Performer):
            return "performer {!r} ({})".format(self.by.name, self.through)
        details = [self.by.type, "through {!r}".format(self.through)]
        if self.field not in Wired.SENT_AT_ONCE:
            details.append(self.field)
        return "schedule {!r} ({})".format(self.by.name, ", ".join(details))

    def __str__(self) -> str:
        return "{}: {}".format(self.sender(), ", ".join(self.names()))


@dataclass
class Wired:
    """The resources wired to some performers: the groups they join, the
    schedules sending to them and the schedules they start."""

    # The fields of a schedule listing the events it sends to its groups
    # and performers.
    SENT_AT_ONCE: ClassVar[tuple] = (
        "notify events",
        "notify more events",
        "events",
        "events_in_a_day",
    )
    # A protocol.timer schedule sends these to "to performers", later.
    SENT_LATER: ClassVar[tuple] = (("and notify new events", "to performers"),)
    # The protocol schedule types that send only their own events; every
    # other protocol type passes on the events of the protocol triggers of
    # its "when triggered performers". The built scheduler triggers say it
    # themselves: Trigger.deliveries().
    OWN_EVENTS_ONLY: ClassVar[tuple] = (
        "protocol.delay.own_events",
        "protocol.delay.cancellable",
    )
    # The state schedule types that only watch the appliances of their
    # groups and performers, and send to "to performers".
    WATCHING_ONLY: ClassVar[tuple] = ("state.entering.to",)

    performers: List[Performer]
    groups: List[Group]
    schedules: List[Schedule]  # sending to the performers
    started: List[Schedule]  # started by the performers' protocol triggers
    configuration: Configuration

    @classmethod
    def to(
        cls, configuration: Configuration, performers: List[Performer]
    ) -> "Wired":
        """
        >>> from home.tests.configuration.test_wiring import EXAMPLE
        >>> wired = Wired.to(EXAMPLE, [EXAMPLE.performer("sonos triggers bath")])
        >>> [s.name for s in wired.started]
        ['turn sonos off after 1 hours', 'scene']
        >>> wired.schedules
        []
        """
        joined = {g for p in performers for g in p.in_groups}
        sending = {
            s.name
            for p in performers
            for s in configuration.schedules_for(p.name)
        }
        started = {
            s.name
            for p in performers
            for s in configuration.schedules_started_by(p.name)
        }
        return cls(
            performers=performers,
            groups=[g for g in configuration.groups if g.name in joined],
            schedules=[
                s for s in configuration.schedules if s.name in sending
            ],
            started=[s for s in configuration.schedules if s.name in started],
            configuration=configuration,
        )

    def sendings(self) -> List[Sending]:
        """The events written for the performers' appliances: by their
        protocol triggers, by the schedules sending to them, then by the
        timers sending them new events later, in the configuration's
        order."""
        found = []
        for performer in self.performers:
            for trigger in performer.triggers:
                events = trigger_events(trigger)
                if events:
                    found.append(
                        Sending(performer, trigger.tag, "events", events)
                    )
        for schedule in self.schedules:
            for through in self._targets(schedule):
                for name in self.SENT_AT_ONCE:
                    if schedule.fields.get(name):
                        found.append(
                            Sending(
                                schedule, through, name, schedule.fields[name]
                            )
                        )
        for schedule in self.configuration.schedules:
            for name, to in self.SENT_LATER:
                through = schedule.fields.get(to)
                if schedule.fields.get(name) and through in self._names():
                    found.append(
                        Sending(schedule, through, name, schedule.fields[name])
                    )
        return found

    def passed_on(self, performer: Performer) -> List[Schedule]:
        """
        The schedules passing on the events of the performer's protocol
        triggers, e.g. a ``protocol.Trigger`` sending a wind sensor's
        events to the curtains.

        >>> from home.tests.configuration.test_wiring import EXAMPLE
        >>> around = Around.of(EXAMPLE, "Sonos Bagno")
        >>> [s.name for s in around.passed_on(around.performers[1])]
        ['scene']
        """
        names = {performer.name} | set(performer.in_groups)
        return [
            schedule
            for schedule in self.started
            if passes_on(schedule)
            and schedule.fields.get("when triggered performers") in names
        ]

    def _names(self) -> set:
        """The performers' and their groups' names."""
        return {p.name for p in self.performers} | {
            g for p in self.performers for g in p.in_groups
        }

    def _targets(self, schedule: Schedule) -> List[str]:
        """The groups and performers through which the schedule reaches
        the appliance."""
        names = self._names()
        return [
            name
            for name in sorted(schedule.for_groups)
            + sorted(schedule.for_performers)
            if name in names
        ]


@dataclass
class Around(Wired):
    """The resources wired to one appliance."""

    appliance: Appliance

    @classmethod
    def of(cls, configuration: Configuration, appliance: str) -> "Around":
        """
        :raises KeyError: when the configuration has no such appliance
        """
        found = configuration.appliance(appliance)
        if found is None:
            raise KeyError(appliance)
        wired = Wired.to(configuration, configuration.performers_of(appliance))
        return cls(
            performers=wired.performers,
            groups=wired.groups,
            schedules=wired.schedules,
            started=wired.started,
            configuration=configuration,
            appliance=found,
        )

    def resources(self) -> List[Any]:
        """
        The appliance and every resource around it, each once: its
        performers, their groups, the schedules sending to them, and those
        naming them (started or stopped by them, or sending them their
        later events).
        """
        found: List[Any] = [self.appliance]
        found.extend(self.performers)
        found.extend(self.groups)
        found.extend(self.schedules)
        naming = {
            s.name
            for p in self.performers
            for s in self.configuration.schedules_naming(p.name)
        }
        found.extend(
            s
            for s in self.configuration.schedules
            if s.name in naming and s not in self.schedules
        )
        return found
