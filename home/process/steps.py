# SPDX-FileCopyrightText: 2027 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The steps of a change to an appliance whose performers have roles
(homino#91): whatever caused it, the appliance changes, then the action
performer that caused it sends its commands, then the main performer sends
the change.

A step is one event, or one bus message. The state reactions, the records
and the writers are the callers' (:mod:`home.process.scheduler`,
:mod:`home.process.protocol`, :mod:`home.process.web_ui`): a step only
says what changed and what to send.
"""

import dataclasses
from typing import Any, List, Optional, Tuple

import home


@dataclasses.dataclass
class Step:
    """
    One step: the appliance before and after it, and the messages each
    performer sends for it, in order.
    """

    old_state: Any
    new_state: Any
    sent: List[Tuple[Any, List[Any]]]

    @property
    def changed(self) -> bool:
        """Whether the appliance changed: any event, not only its state's
        name."""
        return bool(self.old_state != self.new_state)

    @property
    def msgs(self) -> List[Any]:
        """Every message of the step, in order."""
        return [msg for _, msgs in self.sent for msg in msgs]


class Steps(object):
    """
    What events and messages do to an appliance whose performers have
    roles.

    A sprinkler, its main performer opening and closing the valve, and an
    action performer testing the valve whenever it is run:

    >>> class Valve:
    ...     label = "valve"
    ...     def make_msgs_from(self, old_state, new_state):
    ...         if old_state.is_on != new_state.is_on:
    ...             return ["open"] if new_state.is_on else ["close"]
    ...         return []
    >>> class Test:
    ...     label = "test"
    ...     def make_msgs_from(self, old_state, new_state):
    ...         return ["test"]
    >>> class Garden(home.MyHome):
    ...     def _build_appliances(self):
    ...         self.sprinkler = home.appliance.sprinkler.Appliance("sprinkler", [])
    ...         collection = home.appliance.Collection()
    ...         collection["Garden"] = [self.sprinkler]
    ...         return collection
    ...     def _build_performers(self):
    ...         return [home.performer.Main("valve", self.sprinkler, [Valve()], []),
    ...                 home.performer.Action("valve test", self.sprinkler, [Test()], [])]
    ...     def _build_group_of_performers(self):
    ...         return {}
    ...     def _build_scheduler_triggers(self):
    ...         return []
    ...     def _build_schedule_infos(self):
    ...         return []
    >>> garden = Garden()
    >>> main, test = garden.performers
    >>> steps = Steps(garden)
    >>> forced = home.appliance.sprinkler.event.forced.Event

    An event delivered to the main performer changes the sprinkler, and
    the main performer sends the change:

    >>> [(s.new_state.VALUE, s.msgs) for s in steps.of_events(main, [forced.On])]
    [('Forced On', ['open'])]

    The same event again changes nothing, and nothing is sent:

    >>> [(s.changed, s.msgs) for s in steps.of_events(main, [forced.On])]
    [(False, [])]

    An action performer sends for every event it is delivered, changed or
    not, before the main performer:

    >>> [s.msgs for s in steps.of_events(test, [forced.On, forced.Not])]
    [['test'], ['test', 'close']]
    """

    def __init__(self, my_home: Any):
        """
        :param my_home: the home: each appliance's performers and main
            performer
        """
        self._my_home = my_home

    def is_for(self, appliance: Any) -> bool:
        """
        Whether the appliance's changes go through these steps: every
        performer of it has a role.

        :param appliance: an appliance of the home
        """
        return bool(self._my_home.by_role(appliance))

    def of_events(self, performer: Any, events: Any) -> List[Step]:
        """
        Deliver the events, one at a time, through performer: a step each.

        :param performer: the performer a schedule delivered them to
        :param events: the events, in order
        """
        appliance = performer.appliance
        main = self._my_home.main_of(appliance)
        steps = []
        for event in events:
            old_state, new_state = appliance.notify(event)
            sent = self._of_action(performer, old_state, new_state)
            if main is not None and old_state != new_state:
                sent.append((main, list(main.execute(old_state, new_state))))
            steps.append(Step(old_state, new_state, sent))
        return steps

    def of_message(self, performer: Any, description: Any) -> Optional[Step]:
        """
        Apply a bus message to performer, one of those listening to it:
        its step, None when none of its triggers matched. The main
        performer sends nothing back to the device the message came from.

        :param performer: a performer with a trigger for the message
        :param description: the message
        """
        old_state, new_state = performer.update_by(description)
        if not (old_state and new_state):
            return None
        main = self._my_home.main_of(performer.appliance)
        sent = self._of_action(performer, old_state, new_state)
        if main is not None and old_state != new_state:
            sent.append(
                (
                    main,
                    list(
                        main.execute_but_echo(
                            old_state, new_state, description
                        )
                    ),
                )
            )
        return Step(old_state, new_state, sent)

    def of_update(self, appliance: Any, new_appliance: Any) -> Step:
        """
        Take the state another node published (the web UI): the main
        performer sends the change. No action performer runs: they are run
        by their own triggers and schedules only.

        :param appliance: the local appliance
        :param new_appliance: the appliance as the other node published it
        """
        old_state, new_state = appliance.update(new_appliance)
        main = self._my_home.main_of(appliance)
        sent = []
        if main is not None and old_state != new_state:
            sent.append((main, list(main.execute(old_state, new_state))))
        return Step(old_state, new_state, sent)

    @staticmethod
    def _of_action(
        performer: Any, old_state: Any, new_state: Any
    ) -> List[Tuple[Any, List[Any]]]:
        """The messages of performer, when it is an action performer."""
        if isinstance(performer, home.performer.Action):
            return [(performer, list(performer.execute(old_state, new_state)))]
        return []
