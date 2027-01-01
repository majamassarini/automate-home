# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import home

import logging

from typing import Iterable, Any, Tuple


class Performer(object):
    """
    The entity which links together an Appliance,
    its protocol commands and
    its protocol triggers.

    Through a *Performer* the physical devices are linked with their abstract *Appliance*.
    A *Performer* keep synchronized physical devices states and *Appliance* states.
    """

    def __init__(
        self,
        name: str,
        appliance: home.Appliance,
        commands: Iterable[home.protocol.Command],
        triggers: Iterable[home.protocol.Trigger],
    ):
        self._name = name
        self._appliance = appliance
        self._commands = commands
        self._triggers = triggers

        for command in self._commands:
            command.label = "{}: {}".format(name, command.label)
        for trigger in self._triggers:
            trigger.label = "{}: {}".format(name, trigger.label)

        self._logger = logging.getLogger(__name__)

    def __str__(self):
        return self._name

    @property
    def name(self) -> str:
        return self._name

    @property
    def triggers(self) -> Iterable[home.protocol.Trigger]:
        return self._triggers

    @property
    def commands(self) -> Iterable[home.protocol.Command]:
        return self._commands

    @property
    def appliance(self) -> home.Appliance:
        return self._appliance

    def has(self, description: home.protocol.Description) -> bool:
        """
        The Performer has a trigger or command for the given
        protocol message description?

        :param description: A protocol message description
        :return: bool
        """
        return description in self.commands or description in self.triggers  # type: ignore[operator]

    def is_for(self, appliance: home.Appliance) -> bool:
        """
        The Performer is for the given Appliance?

        :param appliance: An Appliance to look for
        :return: bool
        """
        return self._appliance == appliance

    def execute(
        self, old_state: home.appliance.State, new_state: home.appliance.State
    ) -> Iterable[Any]:
        """
        For every command in Performer make them
        create messages given old and new Appliance State.

        :param old_state: the old Appliance State
        :param new_state: the new Appliance State
        :return: a list of protocol messages to be send through the Gateway
        """
        result = []
        for command in self._commands:
            result.extend(command.make_msgs_from(old_state, new_state))
        return result

    def notify(
        self, events: Iterable[home.Event]
    ) -> Tuple[Iterable[Any], home.appliance.State, "home.appliance.State"]:
        """
        Notify to the contained Appliance the given Events.
        Create the protocol messages with old and new Appliance state.

        :param events: Events to be notified to the Appliance
        :return: protocol messages to be sent through the Gateway, \
        old Appliance State and new Appliance State
        """
        msgs: list[Any] = []
        old_old_state = None
        new_state = None
        for event in events:
            old_state, new_state = self._appliance.notify(event)
            msgs.extend(self.execute(old_state, new_state))
            log = "Performer {} has been notified event {} (will send {})".format(
                self.name, event, msgs
            )
            if msgs:
                self._logger.info(log)
            else:
                self._logger.debug(log)
            if old_old_state is None:
                old_old_state = old_state
        return msgs, old_old_state, new_state

    def is_notified(self, event: home.Event) -> bool:
        """
        The given Event is already inside the Appliance State?

        :param event: an Event to look for
        :return: bool
        """
        return self._appliance.is_notified(event)

    def update_by(
        self, description: home.protocol.Description
    ) -> Tuple[home.appliance.State, "home.appliance.State"]:
        """
        Update the contained *Appliance State* through the given
        protocol message description.

        A trigger that fails is logged and skipped: the state changes
        made by the other triggers are kept and returned, so that the
        caller still saves and acts on them.

        :param description: a protocol message description
        :return: (old Appliance State, new Appliance State)
        """
        old_states = list()
        new_states = list()
        for trigger in self._triggers:
            try:
                triggered = trigger.is_triggered(description)
                if triggered:
                    old_state, new_state = self._appliance.update_by(
                        trigger, description
                    )
            except Exception:
                self._logger.exception(
                    "Performer {} not updated by Trigger {}".format(
                        self.name, trigger
                    )
                )
                continue
            if triggered:
                old_states.append(old_state)
                new_states.append(new_state)
                try:
                    self._logger.info(
                        "Performer {} updated by Trigger {}".format(
                            self.name, trigger.name  # type: ignore[attr-defined]
                        )
                    )
                except AttributeError:
                    self._logger.info(
                        "Performer {} updated by Trigger {}".format(
                            self.name, trigger
                        )
                    )
        if old_states and new_states:
            return old_states[0], new_states[-1]
        else:
            return None, None


class Input(Performer):
    """
    A performer with the role ``input`` (homino#91): its triggers turn
    device messages into events; it has no commands.

    >>> import home
    >>> sprinkler = home.appliance.sprinkler.Appliance("sprinkler", [])
    >>> button = Input("garden button", sprinkler, [], [])
    >>> isinstance(button, Performer), str(button)
    (True, 'garden button')
    """


class Main(Performer):
    """
    A performer with the role ``main`` (homino#91): the appliance's main
    behaviour, whose commands follow every change of its appliance,
    whatever caused it; it has no triggers.

    >>> import home
    >>> sprinkler = home.appliance.sprinkler.Appliance("sprinkler", [])
    >>> isinstance(Main("sprinkler commands", sprinkler, [], []), Performer)
    True
    """

    def execute_but_echo(
        self,
        old_state: home.appliance.State,
        new_state: home.appliance.State,
        description: home.protocol.Description,
    ) -> Iterable[Any]:
        """
        The messages of the commands for the change, except those of a
        command equal to the message that caused it (same protocol and
        address, as the plugin compares them): the device that sent it is
        already there.

        :param old_state: the old Appliance State
        :param new_state: the new Appliance State
        :param description: the protocol message that caused the change
        :return: a list of protocol messages to be sent through the Gateway

        >>> import home
        >>> class Switch:
        ...     label = "switch"
        ...     def __init__(self, address):
        ...         self.address = address
        ...     def __eq__(self, other):
        ...         return self.address == getattr(other, "address", None)
        ...     def make_msgs_from(self, old_state, new_state):
        ...         return ["on to " + self.address] if new_state.is_on else []
        >>> sprinkler = home.appliance.sprinkler.Appliance("sprinkler", [])
        >>> main = Main("sprinkler commands", sprinkler,
        ...             [Switch("1/1/1"), Switch("1/1/2")], [])
        >>> old_state, new_state = sprinkler.notify(
        ...     home.appliance.sprinkler.event.forced.Event.On)
        >>> main.execute_but_echo(old_state, new_state, Switch("1/1/1"))
        ['on to 1/1/2']

        A message from a device the performer has no command for: every
        command sends:

        >>> main.execute_but_echo(old_state, new_state, Switch("7/7/7"))
        ['on to 1/1/1', 'on to 1/1/2']
        """
        result = []
        for command in self._commands:
            if _is_echo(command, description):
                continue
            result.extend(command.make_msgs_from(old_state, new_state))
        return result


def _is_echo(command: Any, description: Any) -> bool:
    """
    Whether the command is for the device the message came from, as the
    plugin compares them. A plugin's comparison can assume both are its
    own: one that fails is no echo.

    >>> class Picky:
    ...     def __eq__(self, other):
    ...         return self.address == other.address
    >>> _is_echo(Picky(), object())
    False

    Same address, an echo; another address, none:

    >>> class Relay:
    ...     def __init__(self, address):
    ...         self.address = address
    ...     def __eq__(self, other):
    ...         return self.address == other.address
    >>> _is_echo(Relay("1/1/1"), Relay("1/1/1"))
    True
    >>> _is_echo(Relay("1/1/1"), Relay("1/1/2"))
    False
    """
    try:
        return bool(command == description)
    except Exception:  # a plugin's __eq__ can fail in many ways
        return False


class Action(Performer):
    """
    A performer with the role ``action`` (homino#91): its commands are
    sent only when its own triggers or schedules fire.

    >>> import home
    >>> sprinkler = home.appliance.sprinkler.Appliance("sprinkler", [])
    >>> isinstance(Action("sprinkler test", sprinkler, [], []), Performer)
    True
    """


class Performers(list):
    def __init__(self, performers):
        super(Performers, self).__init__(performers)
        self._commands = [
            command
            for performer in performers
            for command in performer.commands
        ]
        self._triggers = [
            trigger
            for performer in performers
            for trigger in performer.triggers
        ]
        self._performers = performers

    def __str__(self):
        s = "Group of performers [{}]".format(self._performers)
        return s

    @property
    def commands(self):
        return self._commands

    @property
    def triggers(self):
        return self._triggers
