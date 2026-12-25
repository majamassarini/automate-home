# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.builder.scheduler.trigger import Builder as Parent
from home.scheduler.trigger.date import Trigger


class Builder(Parent):
    """
    Build a :py:class:`home.scheduler.trigger.date.Trigger`: it sends its
    ``notify events`` once, at ``run_date`` (a date, or a date and a time),
    in the optional ``timezone``.

    There is no builder for ``date.resettable.Trigger``: it is the timer a
    delay trigger arms and disables when it fires again, and nothing in a
    configuration could disable it.
    """

    TAG_NAME = "date.Trigger"

    @property
    def trigger(self):
        return Trigger

    def _run(self, mapping, group_of_performers):
        """
        >>> import datetime
        >>> import home
        >>> map = {
        ... "name": "christmas",
        ... "notify events": [home.event.sleepiness.Event.Awake],
        ... "run_date": datetime.datetime(2026, 12, 25, 8, 0)}
        >>> (trigger,) = home.builder.scheduler.trigger.date.Builder()._run(map, [])
        >>> trigger.name
        'christmas'
        >>> trigger.events
        [<Event.Awake: 'Awake'>]
        >>> trigger.run_date.replace(tzinfo=None)
        datetime.datetime(2026, 12, 25, 8, 0)
        """
        return [
            self.trigger(
                mapping["name"],
                mapping["notify events"],
                run_date=mapping["run_date"],
                timezone=mapping.get("timezone"),
            )
        ]
