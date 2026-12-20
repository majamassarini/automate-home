# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl add trigger|command PERFORMER --message MESSAGE``: give a
performer a protocol trigger or command, a plugin's message, with its
fields: ``--address`` (repeatable) for its ``addresses``, ``--event``
(repeatable, triggers only) for the events it notifies, and ``--set
FIELD=VALUE`` for any other field. ``homectl explain MESSAGE`` says which
fields a message takes.

``homectl remove trigger|command PERFORMER`` takes one out: the one with
the ``--message``, ``--address`` and ``--event`` given.

An event can be given as the appliance's type names it,
``forced.Event.On``, or in full, ``home.appliance.light.event.forced.Event.On``.
"""

import argparse
import importlib
import inspect
import sys
from typing import Any, Dict, List, Optional, TextIO

import home
from home.cli import landing, target
from home.cli.create import field_values
from home.configuration import Configuration
from home.configuration.build import _attribute
from home.configuration.dumper import dump
from home.configuration.resource import Performer, Tagged
from home.configuration.writer import Changes, WriteError


class UnknownMessage(LookupError):
    """A message tag no plugin registers."""


def message_class(tag: str) -> type:
    """
    The class of a plugin's protocol message, its plugin imported.

    >>> message_class("home.protocol.Trigger")
    Traceback (most recent call last):
    ...
    home.cli.messages.UnknownMessage: no plugin has a message home.protocol.Trigger
    """
    module = tag.split(".")[0]
    try:
        importlib.import_module(module)
    except Exception as error:  # a plugin can fail in many ways
        raise UnknownMessage(
            "can't import {} ({})".format(module, error)
        ) from error
    if tag not in home.protocol.message.registry:
        raise UnknownMessage("no plugin has a message {}".format(tag))
    return _attribute(sys.modules, tag)


def fields_of(message: Any) -> List[inspect.Parameter]:
    """The fields a message is written with: its ``make_from_yaml``'s
    parameters."""
    return list(inspect.signature(message.make_from_yaml).parameters.values())


def event_tag(given: str, appliance_type: Optional[str]) -> str:
    """
    An event's full tag: as given, or found under the events of the
    appliance's type and of the packages above it, then of automate-home.

    >>> event_tag("forced.Event.On", "light.indoor.hue")
    'home.appliance.light.event.forced.Event.On'
    >>> event_tag("forced.Event.On", "light.indoor.dimmerable")
    'home.appliance.light.indoor.dimmerable.event.forced.Event.On'
    >>> event_tag("presence.Event.On", "light.indoor.dimmerable")
    'home.event.presence.Event.On'
    >>> event_tag("forced.Event.Up", "light")
    'forced.Event.Up'
    """
    if given in home.event.registry:
        return given
    parts = appliance_type.split(".") if appliance_type else []
    prefixes = [
        "home.appliance.{}.event.".format(".".join(parts[:n]))
        for n in range(len(parts), 0, -1)
    ]
    for prefix in prefixes + ["home.event."]:
        if prefix + given in home.event.registry:
            return prefix + given
    return given


class _Messages(object):
    """The protocol triggers or the commands of a performer."""

    WHAT = ""
    FIELD = ""
    BASE: type = object

    def add_parsers(
        self,
        add: Any,
        remove: Any,
        options: argparse.ArgumentParser,
    ) -> None:
        parser = add.add_parser(
            self.WHAT, parents=[options], help="a protocol " + self.WHAT
        )
        parser.add_argument("performer", metavar="PERFORMER")
        parser.add_argument(
            "--message",
            required=True,
            help="the plugin's message, e.g. knx_plugin.trigger.dpt_switch.On",
        )
        parser.add_argument(
            "--address",
            action="append",
            default=[],
            help="a name in addresses.yaml, for its addresses (repeatable)",
        )
        self.add_event_option(parser)
        parser.add_argument(
            "--set",
            action="append",
            default=[],
            metavar="FIELD=VALUE",
            help="any other field, the value as YAML (repeatable)",
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="show it, write nothing"
        )
        parser.set_defaults(run=self.run_add)

        parser = remove.add_parser(
            self.WHAT, parents=[options], help="one of its " + self.FIELD
        )
        parser.add_argument("performer", metavar="PERFORMER")
        parser.add_argument("--message", help="the one with this message")
        parser.add_argument(
            "--address", help="the one with this name in its addresses"
        )
        self.add_event_filter(parser)
        parser.add_argument(
            "--dry-run", action="store_true", help="show it, write nothing"
        )
        parser.set_defaults(run=self.run_remove)

    def add_event_option(self, parser: argparse.ArgumentParser) -> None:
        """--event, for a message that notifies events."""

    def add_event_filter(self, parser: argparse.ArgumentParser) -> None:
        """--event, to tell one message from the others."""

    def events(
        self, arguments: argparse.Namespace, appliance_type: Optional[str]
    ) -> List[Tagged]:
        """The events given, as written."""
        return []

    def entry(
        self, arguments: argparse.Namespace, appliance_type: Optional[str]
    ) -> Dict[str, Any]:
        """
        The message's fields, as written, from the options.

        :raises ValueError: for a field the message doesn't take, or one it
            needs and isn't given
        """
        fields: Dict[str, Any] = {}
        if arguments.address:
            fields["addresses"] = [
                Tagged("address", name) for name in arguments.address
            ]
        events = self.events(arguments, appliance_type)
        if events:
            fields["events"] = events
        fields.update(field_values(arguments.set))
        message = message_class(arguments.message)
        if not issubclass(message, self.BASE):
            raise ValueError(
                "{} isn't a protocol {}".format(arguments.message, self.WHAT)
            )
        parameters = fields_of(message)
        names = [p.name for p in parameters]
        if not any(p.kind is p.VAR_KEYWORD for p in parameters):
            unknown = [name for name in fields if name not in names]
            if unknown:
                raise ValueError(
                    "{} takes no {}: it takes {} (homectl explain {})".format(
                        arguments.message,
                        ", ".join(unknown),
                        ", ".join(names) or "nothing",
                        arguments.message,
                    )
                )
        missing = [
            p.name
            for p in parameters
            if p.default is p.empty
            and p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)
            and p.name not in fields
        ]
        if missing:
            raise ValueError(
                "{} needs {} (homectl explain {})".format(
                    arguments.message, ", ".join(missing), arguments.message
                )
            )
        return fields

    def run_add(
        self, arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
    ) -> int:
        found = _performer(arguments, stderr)
        if found is None:
            return 1
        configuration, root, performer = found
        try:
            fields = self.entry(arguments, _type_of(configuration, performer))
            changes = Changes.appending(
                root,
                "performer",
                performer.name,
                self.FIELD,
                dump(Tagged(arguments.message, fields)),
            )
        except (ValueError, LookupError, WriteError) as error:
            stderr.write("error: {}\n".format(error))
            return 1
        return landing.land(
            changes, configuration, root, arguments.dry_run, stdout, stderr
        )

    def matches(
        self,
        written: Any,
        arguments: argparse.Namespace,
        appliance_type: Optional[str],
    ) -> bool:
        """Whether a written message is the one the options describe."""
        if not isinstance(written, Tagged):
            return False
        if arguments.message and written.tag != arguments.message:
            return False
        value = written.value if isinstance(written.value, dict) else {}
        if arguments.address and Tagged(
            "address", arguments.address
        ) not in value.get("addresses", []):
            return False
        return True

    def run_remove(
        self, arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
    ) -> int:
        found = _performer(arguments, stderr)
        if found is None:
            return 1
        configuration, root, performer = found
        written = getattr(performer, self.FIELD)
        appliance_type = _type_of(configuration, performer)
        chosen = [
            index
            for index, message in enumerate(written)
            if self.matches(message, arguments, appliance_type)
        ]
        if len(chosen) != 1:
            stderr.write(
                "error: {} of the {} of performer {!r} match{}\n".format(
                    len(chosen) or "none",
                    self.FIELD,
                    performer.name,
                    "es" if len(chosen) < 2 else "",
                )
            )
            for index in chosen or range(len(written)):
                stderr.write("  {}\n".format(_summary(written[index])))
            return 1
        try:
            changes = Changes.removing(
                root, "performer", performer.name, self.FIELD, chosen[0]
            )
        except WriteError as error:
            stderr.write("error: {}\n".format(error))
            return 1
        return landing.land(
            changes, configuration, root, arguments.dry_run, stdout, stderr
        )


class Triggers(_Messages):
    WHAT = "trigger"
    FIELD = "triggers"
    BASE = home.protocol.Trigger

    def add_event_option(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--event",
            action="append",
            default=[],
            help="an event it notifies, e.g. forced.Event.On (repeatable)",
        )

    def add_event_filter(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--event", help="the one notifying this event")

    def events(
        self, arguments: argparse.Namespace, appliance_type: Optional[str]
    ) -> List[Tagged]:
        return [
            Tagged(event_tag(given, appliance_type), "")
            for given in arguments.event
        ]

    def matches(
        self,
        written: Any,
        arguments: argparse.Namespace,
        appliance_type: Optional[str],
    ) -> bool:
        if not super(Triggers, self).matches(
            written, arguments, appliance_type
        ):
            return False
        if not arguments.event:
            return True
        value = written.value if isinstance(written.value, dict) else {}
        wanted = event_tag(arguments.event, appliance_type)
        return any(
            isinstance(e, Tagged) and e.tag == wanted
            for e in value.get("events") or []
        )


class Commands(_Messages):
    WHAT = "command"
    FIELD = "commands"
    BASE = home.protocol.Command


MESSAGES = (Triggers(), Commands())


def _performer(arguments: argparse.Namespace, stderr: TextIO) -> Optional[Any]:
    """The configuration, its root and the performer named, or None."""
    found = target.load_root(arguments, stderr)
    if found is None:
        return None
    _, configuration, root = found
    performer = configuration.performer(arguments.performer)
    if performer is None:
        stderr.write(
            "error: performer {!r} not found\n".format(arguments.performer)
        )
        return None
    return configuration, root, performer


def _type_of(
    configuration: Configuration, performer: Performer
) -> Optional[str]:
    appliance = configuration.appliance(performer.for_appliance)
    return appliance.type if appliance is not None else None


def _summary(written: Any) -> str:
    """
    A message on one line, to tell it from the others.

    >>> print(_summary(Tagged("knx_plugin.trigger.dpt_switch.On", {
    ...     "addresses": [Tagged("address", "knx.luce")],
    ...     "events": [Tagged("home.event.presence.Event.On", "")]})))
    knx_plugin.trigger.dpt_switch.On addresses: knx.luce events: home.event.presence.Event.On
    """
    if not isinstance(written, Tagged):
        return repr(written)
    parts = [written.tag]
    value = written.value if isinstance(written.value, dict) else {}
    for name, field in value.items():
        entries = field if isinstance(field, list) else [field]
        parts.append(
            "{}: {}".format(
                name,
                ", ".join(
                    (
                        e.value
                        if isinstance(e, Tagged) and e.value
                        else e.tag if isinstance(e, Tagged) else str(e)
                    )
                    for e in entries
                ),
            )
        )
    return " ".join(parts)
