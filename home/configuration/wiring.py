# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
What a configuration wires around one appliance, as it is written: its
performers, the groups they join, the schedules sending to them and the
events each of these writes for it.

This module reads what the configuration says. Which events a scheduler
trigger really delivers, and in which order (a ``protocol.Trigger``
replays its protocol trigger's events), is the scheduler triggers' own
business (homino#154).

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
from typing import Any, ClassVar, List, Optional, Union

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
        if self.field not in Around.SENT_AT_ONCE:
            details.append(self.field)
        return "schedule {!r} ({})".format(self.by.name, ", ".join(details))

    def __str__(self) -> str:
        return "{}: {}".format(self.sender(), ", ".join(self.names()))


@dataclass
class Around:
    """The resources wired to one appliance."""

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
    # its "when triggered performers" (the rule tests/simulation.py follows
    # in homino, until the scheduler triggers say it, homino#154).
    OWN_EVENTS_ONLY: ClassVar[tuple] = (
        "protocol.delay.own_events",
        "protocol.delay.cancellable",
    )

    appliance: Appliance
    performers: List[Performer]
    groups: List[Group]
    schedules: List[Schedule]  # sending to its performers
    started: List[Schedule]  # started by its performers' protocol triggers
    configuration: Configuration

    @classmethod
    def of(cls, configuration: Configuration, appliance: str) -> "Around":
        """
        :raises KeyError: when the configuration has no such appliance
        """
        found = configuration.appliance(appliance)
        if found is None:
            raise KeyError(appliance)
        performers = configuration.performers_of(appliance)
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
            appliance=found,
            performers=performers,
            groups=[g for g in configuration.groups if g.name in joined],
            schedules=[
                s for s in configuration.schedules if s.name in sending
            ],
            started=[s for s in configuration.schedules if s.name in started],
            configuration=configuration,
        )

    def resources(self) -> List[Any]:
        """
        The appliance and every resource around it, each once: its
        performers, their groups, the schedules sending to them or that
        they start.
        """
        found: List[Any] = [self.appliance]
        found.extend(self.performers)
        found.extend(self.groups)
        found.extend(self.schedules)
        found.extend(s for s in self.started if s not in self.schedules)
        return found

    def sendings(self) -> List[Sending]:
        """The events written for the appliance: by its performers'
        protocol triggers, by the schedules sending to them, then by the
        timers sending them new events later, in the configuration's
        order."""
        found = []
        for performer in self.performers:
            for trigger in performer.triggers:
                events = (
                    trigger.value.get("events", [])
                    if isinstance(trigger, Tagged)
                    and isinstance(trigger.value, dict)
                    else []
                )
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
            if schedule.type.startswith("protocol")
            and schedule.type not in self.OWN_EVENTS_ONLY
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
