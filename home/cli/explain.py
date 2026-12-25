# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl explain MESSAGE``: what a plugin's protocol message is, and the
fields it is written with, as its ``make_from_yaml`` takes them.

``homectl explain PLUGIN`` (or a module in it, ``knx_plugin.trigger``)
lists its messages.
"""

import argparse
import importlib
import inspect
from typing import Any, List, TextIO

import home
from home.cli import messages


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "explain",
        parents=[options],
        help="the fields of a protocol message",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument(
        "name",
        metavar="MESSAGE|PLUGIN",
        help="e.g. knx_plugin.trigger.dpt_switch.On, or knx_plugin",
    )
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    name = arguments.name
    try:
        importlib.import_module(name.split(".")[0])
    except Exception as error:  # a plugin can fail in many ways
        stderr.write("error: can't import {} ({})\n".format(name, error))
        return 1
    if name in home.protocol.message.registry:
        stdout.write(explanation(name))
        return 0
    listed = sorted(
        m for m in home.protocol.message.registry if m.startswith(name + ".")
    )
    if not listed:
        stderr.write(
            "error: no plugin has a message {}: give a message, or a plugin"
            " to list its messages\n".format(name)
        )
        return 1
    stdout.write(listing(listed))
    return 0


def listing(names: List[str]) -> str:
    """One line per message: its name, kind and summary."""
    width = max(len(name) for name in names)
    lines = []
    for name in names:
        message = messages.message_class(name)
        lines.append(
            "{}  {}  {}".format(
                name.ljust(width), kind(message).ljust(7), summary(message)
            ).rstrip()
        )
    return "\n".join(lines) + "\n"


def kind(message: type) -> str:
    """
    trigger, command, or description.

    >>> kind(home.protocol.Trigger), kind(home.protocol.Command)
    ('trigger', 'command')
    """
    if issubclass(message, home.protocol.Trigger):
        return "trigger"
    if issubclass(message, home.protocol.Command):
        return "command"
    return "description"


def description(message: type) -> List[str]:
    """
    The paragraphs of prose of the message's docstring, or of the nearest
    class it inherits one from, as written; examples are left out.

    >>> description(home.protocol.Trigger)
    ['An abstract Trigger for a protocol message.']
    """
    for documented in (inspect.getdoc(k) for k in message.__mro__):
        paragraphs = []
        for paragraph in (documented or "").split("\n\n"):
            lines = paragraph.split("\n")
            examples = [
                i for i, l in enumerate(lines) if l.lstrip().startswith(">>>")
            ]
            prose = "\n".join(lines[: examples[0]] if examples else lines)
            if prose.strip():
                paragraphs.append(prose.rstrip())
        while paragraphs and paragraphs[-1].endswith(":"):
            paragraphs.pop()  # it introduced the examples
        if paragraphs:
            return paragraphs
    return []


def summary(message: type) -> str:
    """
    The first paragraph of the message's description, on one line.

    >>> summary(home.protocol.Trigger)
    'An abstract Trigger for a protocol message.'
    """
    paragraphs = description(message)
    return " ".join(paragraphs[0].split()) if paragraphs else ""


def explanation(name: str) -> str:
    """
    A message's kind, what it is and its fields; for a trigger or a
    command, how to add it.
    """
    message = messages.message_class(name)
    what = kind(message)
    lines = ["{}: a protocol {}".format(name, what)]
    for paragraph in description(message):
        lines += [""] + ["  " + line for line in paragraph.split("\n")]
    lines += ["", "fields:"] + _fields(message)
    if what in ("trigger", "command"):
        lines += [
            "",
            "add it with:",
            "  homectl add {} PERFORMER {}".format(
                what, " ".join(_options(name, message, what))
            ),
        ]
    return "\n".join(lines) + "\n"


def _fields(message: type) -> List[str]:
    """A line per field: its name, required or its default, its type."""
    parameters = messages.fields_of(message)
    if not parameters:
        return ["  none"]
    needs = {
        p.name: (
            "required"
            if p.default is p.empty
            else "default {!r}".format(p.default)
        )
        for p in parameters
    }
    width = max(len(p.name) for p in parameters)
    needs_width = max(len(n) for n in needs.values())
    lines = []
    for parameter in parameters:
        if parameter.kind is parameter.VAR_KEYWORD:
            lines.append("  **{}: any other field".format(parameter.name))
            continue
        annotation = (
            ""
            if parameter.annotation is parameter.empty
            else str(parameter.annotation)
        )
        lines.append(
            "  {}  {}  {}".format(
                parameter.name.ljust(width),
                needs[parameter.name].ljust(needs_width),
                annotation,
            ).rstrip()
        )
    return lines


def _options(name: str, message: type, what: str) -> List[str]:
    """The options of homectl add for the message's fields."""
    options = ["--message", name]
    for parameter in messages.fields_of(message):
        if parameter.kind is parameter.VAR_KEYWORD:
            continue
        optional = parameter.default is not parameter.empty
        if parameter.name == "addresses":
            option = "--address ADDRESS"
        elif parameter.name == "events" and what == "trigger":
            option = "--event EVENT"
        else:
            option = "--set '{}=VALUE'".format(parameter.name)
        options.append("[{}]".format(option) if optional else option)
    return options
