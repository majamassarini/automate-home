# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from abc import ABC, abstractmethod
from collections import defaultdict

import home
from home.protocol.message import Unknown

#: the classes of the performers with a role
_ROLES = (home.performer.Input, home.performer.Main, home.performer.Action)


class MyHome(ABC):
    """
    Abstract base class for a concrete home configuration.

    Every deployment subclasses ``MyHome`` and implements the five
    ``_build_*`` factory methods to declare:

    * the appliances present in the home,
    * the performers that translate appliance state into protocol messages,
    * logical groups of performers,
    * the scheduler triggers (state-based, protocol-based, cron, …), and
    * the ``(performers, triggers)`` pairs that wire them together.

    On construction the instance builds all lookup tables so that
    :py:class:`Process` can efficiently resolve performers and triggers
    at runtime.
    """

    #: Seconds APScheduler is allowed to run a misfired job late before
    #: dropping it.  Set to three minutes to tolerate brief system load spikes.
    MISFIRE_GRACE_TIME = 180

    def __init__(self):
        self._appliances = self._build_appliances()
        self._performers = self._build_performers()
        self._group_of_performers = dict()
        self._performers_by_scheduler_trigger = defaultdict(list)
        self._performers_by_appliance = defaultdict(list)
        group_of_performers = self._build_group_of_performers()
        for key, value in group_of_performers.items():
            self._group_of_performers[key] = home.Performers(value)
        for performer in self.performers:
            self._group_of_performers[performer.name] = home.Performers(
                [performer]
            )
        for collection in self.appliances.values():
            for appliance in collection:
                self._performers_by_appliance[appliance] = [
                    p for p in self.performers if p.is_for(appliance)
                ]
        self._commands = list()
        for performers in self.performers:
            self._commands.extend(performers.commands)
        self._triggers = list()
        for performers in self.performers:
            self._triggers.extend(performers.triggers)

        self._performers_by_trigger = defaultdict(list)
        self._scheduler_triggers = self._build_scheduler_triggers()
        self._scheduler_triggers_by_name = defaultdict(list)
        for scheduler_trigger in self._scheduler_triggers:
            self._scheduler_triggers_by_name[scheduler_trigger.name].append(
                scheduler_trigger
            )
        self._schedule_infos = list()
        self._schedule_infos = self._build_schedule_infos()
        self._scheduler_triggers_by_performer = defaultdict(list)

        self._protocol_event_triggers = list()
        self._scheduler_event_triggers = list()
        self._appliance_state_triggers = list()

    @property
    def appliances(self):
        """All appliance collections, keyed by category name."""
        return self._appliances

    @property
    def scheduler_triggers(self):
        """Flat list of all scheduler triggers defined for this home."""
        return self._scheduler_triggers

    @property
    def performers(self):
        """Flat list of all performers defined for this home."""
        return self._performers

    @property
    def group_of_performers(self):
        """
        Dictionary mapping group name to a :py:class:`Performers` instance.

        Each individual performer is also accessible by its own name.
        """
        return self._group_of_performers

    @property
    def schedule_infos(self):
        """
        List of ``(Performers, triggers)`` pairs built by
        :py:meth:`_build_schedule_infos`.

        Used by :py:meth:`schedule` to register jobs with APScheduler.
        """
        return self._schedule_infos

    @abstractmethod
    def _build_appliances(self):
        """Return the :py:class:`Collection` of all appliances."""
        ...

    @abstractmethod
    def _build_performers(self):
        """Return the list of all :py:class:`Performer` instances."""
        ...

    @abstractmethod
    def _build_group_of_performers(self):
        """
        Return a dict mapping group name to a list of performers.

        Groups allow a single scheduler trigger to notify several
        performers at once.
        """
        ...

    @abstractmethod
    def _build_scheduler_triggers(self):
        """Return the list of all scheduler triggers."""
        ...

    @abstractmethod
    def _build_schedule_infos(self):
        """
        Return the list of ``(performers, triggers)`` pairs that
        associate scheduler triggers with performers.
        """
        ...

    def schedule_performer(self, scheduler, callable, performer, trigger):
        """
        Register a single ``(performer, trigger)`` job with APScheduler
        and update the internal lookup tables.

        :param scheduler: the APScheduler ``AsyncIOScheduler`` instance
        :param callable: the coroutine to call when the trigger fires
            (typically :py:meth:`Process.schedule`)
        :param performer: the performer to pass as the first argument
        :param trigger: the scheduler trigger to pass as the second argument
            and use as the APScheduler firing trigger
        """
        scheduler.add_job(
            callable,
            trigger,
            args=(performer, trigger),
            misfire_grace_time=self.MISFIRE_GRACE_TIME,
            coalesce=False,
        )
        self._performers_by_scheduler_trigger[trigger].append(performer)
        self._scheduler_triggers_by_performer[performer].append(trigger)

    def schedule(self, scheduler, callable):
        """
        Register all ``(performer, trigger)`` jobs from
        :py:attr:`schedule_infos` with APScheduler and build the
        protocol-trigger-to-performer lookup table.

        Called once during startup, before the event loop starts.

        :param scheduler: the APScheduler ``AsyncIOScheduler`` instance
        :param callable: the coroutine to invoke when a trigger fires
            (typically :py:meth:`Process.schedule`)
        """
        for performers, triggers in self._schedule_infos:
            for performer in self.reached(performers):
                for trigger in triggers:
                    if not isinstance(trigger, Unknown):
                        self.schedule_performer(
                            scheduler, callable, performer, trigger
                        )

        # once each, however many groups a performer is in (each performer
        # is a group of its own too): a message is applied to it once
        for trigger in self._triggers:
            for performers in self._group_of_performers.values():
                for performer in performers:
                    listening = self._performers_by_trigger[trigger]
                    if performer.has(trigger) and not any(
                        performer is p for p in listening
                    ):
                        listening.append(performer)

    def commands_by(self, protocol):
        """
        Return all commands that belong to *protocol*, or every command
        if *protocol* is ``None``.

        :param protocol: a protocol identifier string, or ``None``
        :return: list of matching commands
        """
        return [
            command
            for command in self._commands
            if command.PROTOCOL == protocol or protocol is None
        ]

    def triggers_by(self, protocol):
        """
        Return all protocol triggers that belong to *protocol*, or every
        trigger if *protocol* is ``None``.

        :param protocol: a protocol identifier string, or ``None``
        :return: list of matching triggers
        """
        return [
            trigger
            for trigger in self._triggers
            if trigger.PROTOCOL == protocol or protocol is None
        ]

    def find_scheduler_triggers(self, name):
        """
        Return all scheduler triggers registered under *name*.

        :param name: the trigger name
        :return: list of matching scheduler triggers (may be empty)
        """
        return self._scheduler_triggers_by_name[name]

    def find_scheduler_trigger_by_performer(self, performer):
        """
        Return all scheduler triggers associated with *performer*.

        :param performer: a :py:class:`Performer` instance
        :return: list of scheduler triggers (may be empty)
        """
        return self._scheduler_triggers_by_performer[performer]

    def find_group_of_performers(self, name):
        """
        Return the :py:class:`Performers` group registered under *name*.

        :param name: the group name
        :return: a :py:class:`Performers` instance
        """
        return self._group_of_performers[name]

    def by_role(self, appliance):
        """
        Whether every performer of *appliance* has a role (homino#91): then
        a change runs its main performer, whatever caused it. An appliance
        with a performer without a role, while the configuration is
        migrated, runs as before.

        :param appliance: an :py:class:`Appliance` instance
        :return: bool

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        >>> from home.tests.test_process_by_role import Hall, ROLES, NO_ROLES
        >>> hall = Hall(ROLES)
        >>> hall.by_role(hall.light)
        True

        The same hall, before its performers have roles, or while only some
        of them have one:

        >>> hall = Hall(NO_ROLES)
        >>> hall.by_role(hall.light)
        False
        >>> hall = Hall((home.performer.Main, home.Performer, home.performer.Action))
        >>> hall.by_role(hall.light)
        False

        An appliance without performers has nothing to run:

        >>> hall.by_role(home.appliance.light.Appliance("cellar light", []))
        False
        """
        performers = self._performers_by_appliance[appliance]
        return bool(performers) and all(
            isinstance(p, _ROLES) for p in performers
        )

    def main_of(self, appliance):
        """
        The main performer of *appliance*, None when it has none.

        :param appliance: an :py:class:`Appliance` instance
        :return: a :py:class:`home.performer.Main`, or None

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        >>> from home.tests.test_process_by_role import Hall, ROLES, NO_ROLES
        >>> hall = Hall(ROLES)
        >>> hall.main_of(hall.light).name
        'hall light'

        Without roles, no performer is the main one:

        >>> hall = Hall(NO_ROLES)
        >>> print(hall.main_of(hall.light))
        None
        """
        for performer in self._performers_by_appliance[appliance]:
            if isinstance(performer, home.performer.Main):
                return performer
        return None

    def reached(self, performers):
        """
        The performers a schedule sending to *performers* delivers to: an
        appliance whose performers have roles is reached once, through its
        main performer (or the first of them it reaches, when it has no
        main), and each of its action performers on its own. The others
        are reached as they are.

        :param performers: the performers a schedule sends to, in order
        :return: list of performers, in order, without repetitions

        The hall of ``home.tests.test_process_by_role``: a light whose main
        performer drives two relays, at 1/1/1 and 1/1/2; a wall switch, an input
        at 1/1/1, the first relay's address (on forces the light on, off forces it
        off); and a bell, an action whose button at 1/1/9 changes nothing in the
        light, and which chimes at 9/9/9 whenever it runs. ``Hall(ROLES)`` gives
        them their roles, ``Hall(NO_ROLES)`` none.

        The schedule "night" sends to the group of the hall light's main
        performer and its switch: with roles, it reaches the light once,
        through its main performer; the bell, an action, on its own:

        >>> from home.tests.test_process_by_role import Hall, ROLES, NO_ROLES
        >>> hall = Hall(ROLES)
        >>> light, switch, bell = hall.performers
        >>> [p.name for p in hall.reached([switch, light])]
        ['hall light']
        >>> [p.name for p in hall.reached([switch, bell])]
        ['hall light', 'hall bell']

        An appliance with roles but no main performer is reached through
        the first of its performers the schedule names:

        >>> hall = Hall((home.performer.Input, home.performer.Input,
        ...              home.performer.Action))
        >>> light, switch, bell = hall.performers
        >>> [p.name for p in hall.reached([switch, light, bell])]
        ['hall switch', 'hall bell']

        Without roles, each performer is reached as it is:

        >>> hall = Hall(NO_ROLES)
        >>> light, switch, bell = hall.performers
        >>> [p.name for p in hall.reached([switch, light, switch])]
        ['hall switch', 'hall light']
        """
        found = []
        for performer in performers:
            appliance = performer.appliance
            if self.by_role(appliance) and not isinstance(
                performer, home.performer.Action
            ):
                performer = self.main_of(appliance) or next(
                    p
                    for p in performers
                    if p.appliance is appliance
                    and not isinstance(p, home.performer.Action)
                )
            if performer not in found:
                found.append(performer)
        return found

    def find_performers_by_trigger(self, trigger):
        """
        Return all performers that listen to the given protocol *trigger*.

        :param trigger: a protocol trigger instance
        :return: list of matching performers (may be empty)
        """
        return self._performers_by_trigger[trigger]

    def find_performers_by_appliance(self, appliance):
        """
        Return all performers associated with *appliance*.

        :param appliance: an :py:class:`Appliance` instance
        :return: list of matching performers (may be empty)
        """
        return self._performers_by_appliance[appliance]

    def find_performers_by_scheduler_trigger(self, scheduler_trigger):
        """
        Return all performers registered for the given *scheduler_trigger*.

        :param scheduler_trigger: a scheduler trigger instance
        :return: list of matching performers (may be empty)
        """
        return self._performers_by_scheduler_trigger[scheduler_trigger]
