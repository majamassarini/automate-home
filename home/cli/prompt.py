# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Asking for what a command needs and wasn't given.

On a terminal, the command asks, offering the choices it knows: the
appliance types, the collections, the messages of the plugins the
configuration uses, the addresses, the events the appliance accepts. A
number picks a choice; any other text is taken as written. The questions
go to stderr, so stdout stays the command's output.

Not on a terminal (a script, a pipe, CI) it never asks: the command fails
and says which option is missing.
"""

import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, TextIO


class Missing(ValueError):
    """An option that isn't given and can't be asked for."""

    def __init__(self, option: str):
        super().__init__(
            "{} is needed: give it, or run homectl on a terminal to be asked"
            " for it".format(option)
        )
        self.option = option


@dataclass(frozen=True)
class Choice:
    """Something to choose, with a note saying what it is."""

    value: str
    note: str = ""


class Asker(ABC):
    """Asks for the options a command needs."""

    @abstractmethod
    def one(self, option: str, question: str, choices: List[Choice]) -> str:
        """One value, of the choices or written."""

    @abstractmethod
    def some(
        self, option: str, question: str, choices: List[Choice], needed: bool
    ) -> List[str]:
        """Values of the choices or written, separated by commas; none
        when not needed."""


class Refusing(Asker):
    """Not on a terminal: never asks.

    >>> Refusing().one("--type", "type", [])
    Traceback (most recent call last):
    ...
    home.cli.prompt.Missing: --type is needed: give it, or run homectl on a terminal to be asked for it
    """

    def one(self, option: str, question: str, choices: List[Choice]) -> str:
        raise Missing(option)

    def some(
        self, option: str, question: str, choices: List[Choice], needed: bool
    ) -> List[str]:
        if needed:
            raise Missing(option)
        return []


class Terminal(Asker):
    """
    Asks on a terminal: the question, the choices numbered, and an answer
    read from stdin.

    >>> import io
    >>> asking = io.StringIO()
    >>> terminal = Terminal(io.StringIO("\\n2\\n"), asking)
    >>> terminal.one("--type", "the appliance's type", [
    ...     Choice("light", "a light"), Choice("light.zone")])
    'light.zone'
    >>> print(asking.getvalue().replace(": ", ":|"))
    the appliance's type (--type):
      1) light       a light
      2) light.zone
    a number, or a name:|a number, or a name:|
    >>> Terminal(io.StringIO("1, curtain\\n"), io.StringIO()).some(
    ...     "--event", "events", [Choice("forced.Event.On")], False)
    ['forced.Event.On', 'curtain']
    >>> Terminal(io.StringIO(""), io.StringIO()).one("--type", "type", [])
    Traceback (most recent call last):
    ...
    home.cli.prompt.Missing: --type is needed: give it, or run homectl on a terminal to be asked for it
    """

    def __init__(self, stdin: TextIO, stderr: TextIO):
        self.stdin = stdin
        self.stderr = stderr

    def one(self, option: str, question: str, choices: List[Choice]) -> str:
        self._show(option, question, choices)
        while True:
            answers = self._read(option, "a number, or a name: ", choices)
            if len(answers) == 1:
                return answers[0]

    def some(
        self, option: str, question: str, choices: List[Choice], needed: bool
    ) -> List[str]:
        self._show(option, question, choices)
        prompt = "numbers or names, separated by commas{}: ".format(
            "" if needed else " (none: just enter)"
        )
        while True:
            answers = self._read(option, prompt, choices)
            if answers or not needed:
                return answers

    def _show(self, option: str, question: str, choices: List[Choice]) -> None:
        self.stderr.write("{} ({}):\n".format(question, option))
        width = max([len(c.value) for c in choices] + [0])
        for number, choice in enumerate(choices, 1):
            self.stderr.write(
                "  {}) {}\n".format(
                    number,
                    (
                        "{}  {}".format(choice.value.ljust(width), choice.note)
                        if choice.note
                        else choice.value
                    ),
                )
            )

    def _read(
        self, option: str, prompt: str, choices: List[Choice]
    ) -> List[str]:
        """The answers to one prompt: a number names its choice, and one
        out of range is read again; with no choices, it is a value."""
        self.stderr.write(prompt)
        self.stderr.flush()
        line = self.stdin.readline()
        if not line:
            raise Missing(option)
        answers = []
        for answer in (a.strip() for a in line.split(",")):
            if not answer:
                continue
            if answer.isdigit() and choices:
                if not 1 <= int(answer) <= len(choices):
                    return []
                answer = choices[int(answer) - 1].value
            answers.append(answer)
        return answers


def asker(stderr: TextIO) -> Asker:
    """A terminal when stdin is one, otherwise an asker that never asks."""
    if sys.stdin is not None and sys.stdin.isatty():
        return Terminal(sys.stdin, stderr)
    return Refusing()
