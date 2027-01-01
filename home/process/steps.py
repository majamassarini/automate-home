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
        """
        Whether the appliance changed: any event, not only its state's
        name.

        >>> light = home.appliance.light.Appliance("hall light", [])
        >>> forced = home.appliance.light.event.forced.Event
        >>> old_state, new_state = light.notify(forced.On)
        >>> Step(old_state, new_state, []).changed
        True
        >>> Step(new_state, new_state, []).changed
        False

        A value changing, the state staying the same, is a change too:

        >>> dimmer = home.appliance.light.indoor.dimmerable.Appliance("dimmer", [])
        >>> brightness = home.appliance.light.event.brightness.Event
        >>> old_state, new_state = dimmer.notify(brightness(30))
        >>> (old_state.VALUE, new_state.VALUE, old_state.brightness, new_state.brightness)
        ('Off', 'Off', 100, 30)
        >>> Step(old_state, new_state, []).changed
        True
        """
        return bool(self.old_state != self.new_state)

    @property
    def msgs(self) -> List[Any]:
        """
        Every message of the step, in order.

        >>> Step(None, None, [("bell", ["chime"]), ("light", ["1 on", "2 on"])]).msgs
        ['chime', '1 on', '2 on']
        >>> Step(None, None, [("light", [])]).msgs
        []
        """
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

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        >>> from home.tests.test_process_by_role import Hall, Message, ROLES, NO_ROLES
        >>> forced = home.appliance.light.event.forced.Event
        >>> hall = Hall(ROLES)
        >>> Steps(hall).is_for(hall.light)
        True
        >>> hall = Hall(NO_ROLES)
        >>> Steps(hall).is_for(hall.light)
        False
        """
        return bool(self._my_home.by_role(appliance))

    def of_events(self, performer: Any, events: Any) -> List[Step]:
        """
        Deliver the events, one at a time, through performer: a step each.

        :param performer: the performer a schedule delivered them to
        :param events: the events, in order

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        >>> from home.tests.test_process_by_role import Hall, Message, ROLES, NO_ROLES
        >>> forced = home.appliance.light.event.forced.Event
        >>> hall = Hall(ROLES)
        >>> light, switch, bell = hall.performers
        >>> steps = Steps(hall)
        >>> def sent(steps):
        ...     return [[(p.name, m) for p, m in s.sent] for s in steps]

        Two events, two steps, the main performer sending each change:

        >>> sent(steps.of_events(light, [forced.On, forced.Off]))
        [[('hall light', ['1/1/1 on', '1/1/2 on'])], [('hall light', ['1/1/1 off', '1/1/2 off'])]]

        Delivered to the switch, an input performer, the events still
        reach the main performer; the switch sends nothing:

        >>> sent(steps.of_events(switch, [forced.On]))
        [[('hall light', ['1/1/1 on', '1/1/2 on'])]]

        The bell, an action performer, chimes for every event, then the
        main performer sends the change, if any:

        >>> sent(steps.of_events(bell, [forced.On, forced.Off]))
        [[('hall bell', ['9/9/9 chime'])], [('hall bell', ['9/9/9 chime']), ('hall light', ['1/1/1 off', '1/1/2 off'])]]

        No events, no steps:

        >>> steps.of_events(light, [])
        []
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

    def of_message(self, performers: Any, description: Any) -> Optional[Step]:
        """
        Apply a bus message to the performers of one appliance listening to
        it, in trigger order: one step, from before the first to after the
        last (homino#91, "one message, one delivery"). Each action
        performer among them sends its commands, then the main performer
        sends the change, but nothing back to the device the message came
        from. None when none of their triggers matched.

        :param performers: performers of one appliance, with a trigger for
            the message
        :param description: the message

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        >>> from home.tests.test_process_by_role import Hall, Message, ROLES, NO_ROLES
        >>> forced = home.appliance.light.event.forced.Event
        >>> hall = Hall(ROLES)
        >>> light, switch, bell = hall.performers
        >>> steps = Steps(hall)

        The wall switch, on the same address as the first relay, turns the
        light on: the main performer sends to the second relay only:

        >>> step = steps.of_message([switch], Message("1/1/1", "on"))
        >>> (step.new_state.VALUE, [(p.name, m) for p, m in step.sent])
        ('Forced On', [('hall light', ['1/1/2 on'])])

        Pressed again, nothing changes and nothing is sent:

        >>> step = steps.of_message([switch], Message("1/1/1", "on"))
        >>> (step.changed, step.msgs)
        (False, [])

        The bell's button changes nothing in the light, and the bell
        chimes:

        >>> step = steps.of_message([bell], Message("1/1/9", "on"))
        >>> (step.changed, [(p.name, m) for p, m in step.sent])
        (False, [('hall bell', ['9/9/9 chime'])])

        A message none of the performer's triggers listens to:

        >>> print(steps.of_message([switch], Message("7/7/7", "on")))
        None

        A scene reaching two input performers of a dimmable light, one
        forcing it on, the other setting its brightness, and an action
        chiming: the main performer sends the two changes as one
        (``Stage`` is in ``home.tests.test_process_by_role`` too):

        >>> from home.tests.test_process_by_role import Stage
        >>> stage = Stage()
        >>> step = Steps(stage).of_message(stage.scene, Message("5/5/5", "on"))
        >>> [(p.name, m) for p, m in step.sent]
        [('scene bell', ['9/9/9 chime']), ('stage light', ['2/2/2 on at 30'])]
        """
        old_state, new_state = None, None
        for performer in performers:
            before, after = performer.update_by(description)
            if before and after:
                if old_state is None:
                    old_state = before
                new_state = after
        if not (old_state and new_state):
            return None
        sent = []
        for performer in performers:
            sent.extend(self._of_action(performer, old_state, new_state))
        main = self._my_home.main_of(performers[0].appliance)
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

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        >>> from home.tests.test_process_by_role import Hall, Message, ROLES, NO_ROLES
        >>> forced = home.appliance.light.event.forced.Event
        >>> import copy
        >>> hall = Hall(ROLES)
        >>> steps = Steps(hall)
        >>> published = copy.deepcopy(hall.light)
        >>> _ = published.notify(forced.On)

        The main performer sends to both relays, the bell doesn't chime:

        >>> step = steps.of_update(hall.light, published)
        >>> (step.new_state.VALUE, [(p.name, m) for p, m in step.sent])
        ('Forced On', [('hall light', ['1/1/1 on', '1/1/2 on'])])

        The same state published again changes nothing:

        >>> steps.of_update(hall.light, published).sent
        []
        """
        old_state, new_state = appliance.update(new_appliance)
        main = self._my_home.main_of(appliance)
        sent = []
        if main is not None and old_state != new_state:
            sent.append((main, list(main.execute(old_state, new_state))))
        return Step(old_state, new_state, sent)

    def of_web_ui(self, appliance: Any, event: Any) -> Step:
        """
        Notify an event the web UI asked for: the main performer sends the
        change. No action performer runs: they are run by their own
        triggers and schedules only.

        :param appliance: the appliance
        :param event: the event

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        >>> import home
        >>> from home.tests.test_process_by_role import Hall, ROLES
        >>> forced = home.appliance.light.event.forced.Event
        >>> hall = Hall(ROLES)
        >>> steps = Steps(hall)

        The main performer sends to both relays, the bell doesn't chime:

        >>> step = steps.of_web_ui(hall.light, forced.On)
        >>> (step.new_state.VALUE, [(p.name, m) for p, m in step.sent])
        ('Forced On', [('hall light', ['1/1/1 on', '1/1/2 on'])])

        The same event again changes nothing, and nothing is sent:

        >>> step = steps.of_web_ui(hall.light, forced.On)
        >>> (step.changed, step.sent)
        (False, [])
        """
        old_state, new_state = appliance.notify(event)
        main = self._my_home.main_of(appliance)
        sent = []
        if main is not None and old_state != new_state:
            sent.append((main, list(main.execute(old_state, new_state))))
        return Step(old_state, new_state, sent)

    @staticmethod
    def _of_action(
        performer: Any, old_state: Any, new_state: Any
    ) -> List[Tuple[Any, List[Any]]]:
        """
        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        The messages of performer, when it is an action performer.

        >>> from home.tests.test_process_by_role import Hall, Message, ROLES, NO_ROLES
        >>> forced = home.appliance.light.event.forced.Event
        >>> hall = Hall(ROLES)
        >>> light, switch, bell = hall.performers
        >>> old_state, new_state = hall.light.notify(forced.On)
        >>> [(p.name, m) for p, m in Steps._of_action(bell, old_state, new_state)]
        [('hall bell', ['9/9/9 chime'])]
        >>> Steps._of_action(light, old_state, new_state)
        []
        >>> Steps._of_action(switch, old_state, new_state)
        []
        """
        if isinstance(performer, home.performer.Action):
            return [(performer, list(performer.execute(old_state, new_state)))]
        return []
