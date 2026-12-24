# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
A small home for examples (the doctests of :mod:`home.process`): a
sprinkler whose run lasts 60 seconds, a performer with two buttons
forcing it on and off, the scheduler triggers given, and stand-ins for
Redis.

>>> import asyncio
>>> example = Sprinkler([])
>>> sprinkler = example.appliances.find("sprinkler")
>>> sprinkler.state.VALUE
'Off'
>>> [trigger.name for trigger in example.performers[0].triggers]
['sprinkler on button', 'sprinkler off button']
>>> OnButton().is_triggered(OnButton()), OnButton().is_triggered(OffButton())
(True, False)
"""

from typing import Any, List

import home
from home.record import Record

forced = home.appliance.sprinkler.event.forced.Event


class Button(home.protocol.Trigger):
    """A button: it triggers when a message of the same button arrives."""

    PROTOCOL = "example"
    NAME = "a button"

    def __init__(self) -> None:
        super(Button, self).__init__(None, [])
        self._label = self.NAME

    @property
    def name(self) -> str:
        return self.NAME

    @classmethod
    def make_from(cls, msg: Any) -> "Button":
        return cls()

    def is_triggered(self, another_description: Any) -> bool:
        return another_description.name == self.name

    def __eq__(self, other: Any) -> bool:
        return self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)


class OnButton(Button):
    """The button forcing the sprinkler on."""

    NAME = "sprinkler on button"
    DEFAULT_EVENTS = [forced.On]


class OffButton(Button):
    """The button forcing the sprinkler off."""

    NAME = "sprinkler off button"
    DEFAULT_EVENTS = [forced.Off]


class Sprinkler(home.MyHome):
    """
    The home: the sprinkler, its performer (in the group "sprinklers"),
    and the scheduler triggers given, for the group.

    >>> from apscheduler.schedulers.asyncio import AsyncIOScheduler
    >>> stop = home.scheduler.trigger.state.entering.delay.duration.Trigger(
    ...     "stop after the duration", [forced.Not], "Forced On")
    >>> example = Sprinkler([stop])
    >>> async def deliver(performer, trigger):
    ...     pass
    >>> example.schedule(AsyncIOScheduler(), deliver)
    >>> (performer,) = example.performers
    >>> [t.name for t in example.find_scheduler_trigger_by_performer(performer)]
    ['stop after the duration']
    >>> example.find_performers_by_trigger(OnButton()) == [performer]
    True
    """

    def __init__(self, scheduler_triggers: List[Any]):
        self._given = scheduler_triggers
        super(Sprinkler, self).__init__()

    def _build_appliances(self) -> Any:
        appliance = home.appliance.sprinkler.Appliance("sprinkler", [])
        appliance.notify(home.appliance.sprinkler.event.duration.Event(60))
        collection = home.appliance.Collection()
        collection["sprinklers"] = set([appliance])
        return collection

    def _build_performers(self) -> List[Any]:
        return [
            home.Performer(
                "sprinkler",
                self.appliances.find("sprinkler"),
                [],
                [OnButton(), OffButton()],
            )
        ]

    def _build_group_of_performers(self) -> Any:
        return {"sprinklers": [self._performers[0]]}

    def _build_scheduler_triggers(self) -> List[Any]:
        return list(self._given)

    def _build_schedule_infos(self) -> List[Any]:
        return [
            (self.find_group_of_performers("sprinklers"), [trigger])
            for trigger in self._given
        ]


class Gateway(object):
    """
    A Redis gateway saving and publishing nothing.

    >>> import asyncio
    >>> asyncio.run(Gateway().on_appliance_updated_by_process(None, None, None))
    """

    async def on_appliance_updated_by_process(
        self, appliance: Any, old_state: Any, new_state: Any
    ) -> None:
        pass

    async def on_performer_updated_by_process(
        self, performer: Any, old_state: Any, new_state: Any
    ) -> None:
        pass


class Kept(object):
    """
    Where records go in the examples: a list.

    >>> import asyncio
    >>> from home.record import WebUI
    >>> kept = Kept()
    >>> asyncio.run(kept.write(Record("1-0", 0.0, "sprinkler", WebUI(), "Off",
    ...                               "Forced On", [], True, None, [], [], [])))
    >>> [record.new_state for record in kept.records]
    ['Forced On']
    """

    def __init__(self) -> None:
        self.records: List[Record] = []

    async def write(self, record: Record) -> None:
        self.records.append(record)
