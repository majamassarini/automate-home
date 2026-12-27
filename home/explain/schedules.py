# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The schedule reference, ``SCHEDULES.md``, generated from the schedule
types: each type's description and example come from the docstring of
its trigger class. Nothing in it is written by hand, so a new type can't
be left out.

Regenerate it with::

    python -m home.explain.schedules > SCHEDULES.md
"""

import importlib
import inspect
import pkgutil
import re
import sys
from dataclasses import dataclass
from typing import List, Type

import home.builder.scheduler.trigger as builders

FAMILIES = (
    (
        "time",
        "At given times",
        ("cron", "date", "interval", "circadian_rhythm"),
    ),
    ("sun", "With the sun", ("sun.",)),
    ("protocol", "When a device sends a message", ("protocol",)),
    ("state", "When an appliance changes state", ("state.",)),
    ("forecast", "From a weather forecast", ("crawler.",)),
)

INTRODUCTION = """\
# Schedule reference

Every schedule type: what it delivers, when, and an example. A schedule
delivers its events to the performers of its `for groups` and `for
performers`; its `type` and the type's own fields say when, and which
events. [Wiring](https://automate-home.readthedocs.io/en/latest/concepts/wiring.html)
explains schedules, performers and groups.

This file is generated from the schedule types themselves (`python -m
home.explain.schedules > SCHEDULES.md`): don't edit it by hand, change the
docstring of the type's trigger class instead. Every example is built by
the tests, as the brain builds it.

The events of one delivery reach each performer in the order given here,
and the last one wins: a `protocol.delay` started by a button carrying
`forced.Event.On`, with `notify more events: [forced.Event.Off]`, delivers
`Off` then `On`, and the appliance ends up on.
"""


def type_names() -> List[str]:
    """
    Every schedule type automate-home has, by the name a schedule's
    ``type`` gives.

    >>> "cron" in type_names(), "protocol.mean.InBetween" in type_names()
    (True, True)
    >>> "state" in type_names()
    False
    """
    for module in pkgutil.walk_packages(
        builders.__path__, builders.__name__ + "."
    ):
        importlib.import_module(module.name)
    return sorted(
        re.sub(r"\.Trigger$", "", tag)
        for tag, (_, builder) in builders.registry.items()
        if not inspect.isabstract(builder)
    )


@dataclass(frozen=True)
class Entry:
    """
    One schedule type in the reference.

    >>> Entry("cron").module
    'home.scheduler.trigger.cron.Trigger'
    """

    type_name: str

    @property
    def builder(self) -> Type:
        """
        The builder that makes the type's triggers from a schedule.

        >>> Entry("protocol.mean.InBetween").builder.__module__
        'home.builder.scheduler.trigger.protocol.mean.in_between'
        """
        type_names()
        found = builders.registry.get(self.type_name + ".Trigger")
        return (found or builders.registry[self.type_name])[1]

    @property
    def trigger(self) -> Type:
        """
        The type's trigger class.

        >>> Entry("state.entering").trigger.__name__
        'Trigger'
        """
        return self.builder().trigger

    @property
    def module(self) -> str:
        """
        The trigger class, by its full name.

        >>> Entry("protocol.mean.LesserThan").module
        'home.scheduler.trigger.protocol.mean.LesserThan'
        """
        return "{}.{}".format(self.trigger.__module__, self.trigger.__name__)

    def _docstring(self) -> str:
        """
        The trigger class's docstring, without its doctests.

        >>> Entry("date")._docstring().startswith("Delivers")
        True
        """
        text = inspect.cleandoc(self.trigger.__doc__ or "")
        return text.split("\n>>>")[0].strip()

    def description(self) -> str:
        """
        The docstring before its example, in Markdown.

        A link becomes a Markdown link:

        >>> "[OSMER FVG](https://www.meteo.fvg.it)" in Entry(
        ...     "crawler.osmer_fvg.will_rain.on").description()
        True
        >>> print(Entry("date").description())
        Delivers `notify events` once, at `run_date`: a date, or a date and a
        time, with an optional `timezone`.
        """
        text = self._docstring().split("Example::")[0].strip()
        text = text.replace("``", "`")
        return re.sub(r"`([^`<]+?)\s+<([^>]+)>`_", r"[\1](\2)", text)

    def example(self) -> str:
        """
        The YAML example of the docstring, or nothing.

        >>> print(Entry("date").example())
        kind: schedule
        name: "christmas morning"
        type: date
        for groups: ["curtain commands"]
        notify events:
          - !home.event.sleepiness.Event.Awake
        run_date: 2026-12-25 08:00:00
        """
        _, _, example = self._docstring().partition("Example::")
        return inspect.cleandoc(example.strip("\n"))

    def markdown(self) -> str:
        """
        The type's entry.

        >>> text = Entry("state.exiting").markdown()
        >>> text.splitlines()[0], "```yaml" in text
        ('## state.exiting', True)
        """
        return "\n".join(
            [
                "## " + self.type_name,
                "",
                "`{}`".format(self.module),
                "",
                self.description(),
                "",
                "```yaml",
                self.example(),
                "```",
            ]
        )


def family(type_name: str) -> str:
    """
    The family a schedule type belongs to.

    >>> family("cron"), family("sun.sunhit"), family("protocol.delay")
    ('time', 'sun', 'protocol')

    A type no family takes is an error, so it can't be left out:

    >>> family("tide.high")
    Traceback (most recent call last):
    ...
    LookupError: tide.high
    """
    for name, _, prefixes in FAMILIES:
        if any(
            type_name == prefix or type_name.startswith(prefix)
            for prefix in prefixes
        ):
            return name
    raise LookupError(type_name)


def anchor(type_name: str) -> str:
    """
    The anchor of a type's heading, as GitHub and Sphinx make it.

    >>> anchor("protocol.mean.InBetween")
    'protocolmeaninbetween'
    >>> anchor("circadian_rhythm")
    'circadian_rhythm'
    """
    return type_name.replace(".", "").lower()


@dataclass(frozen=True)
class Reference:
    """
    Every schedule type, grouped by family.

    >>> Reference(type_names()).entries()[0].type_name
    'cron'
    """

    names: List[str]

    def entries(self) -> List[Entry]:
        """
        The types family by family; within a family, the time types in
        the order of ``FAMILIES``, the others by name.

        >>> [e.type_name for e in Reference(["state.exiting", "date",
        ...     "cron"]).entries()]
        ['cron', 'date', 'state.exiting']
        """
        order = [name for name, _, _ in FAMILIES]
        time = FAMILIES[0][2]

        def key(name: str):
            within = time.index(name) if name in time else 0
            return (order.index(family(name)), within, name)

        return [Entry(name) for name in sorted(self.names, key=key)]

    def contents(self) -> str:
        """
        One line per family, linking its types.

        >>> print(Reference(["date", "sun.sunset"]).contents())
        - At given times: [date](#date)
        - With the sun: [sun.sunset](#sunsunset)
        """
        lines = []
        for name, title, _ in FAMILIES:
            found = [
                e.type_name
                for e in self.entries()
                if family(e.type_name) == name
            ]
            if found:
                lines.append(
                    "- {}: {}".format(
                        title,
                        ", ".join(
                            "[{}](#{})".format(n, anchor(n)) for n in found
                        ),
                    )
                )
        return "\n".join(lines)

    def markdown(self) -> str:
        """
        The whole reference.

        >>> text = Reference(type_names()).markdown()
        >>> text.startswith("# Schedule reference"), "## protocol.timer" in text
        (True, True)
        """
        parts = [INTRODUCTION, "## Contents", "", self.contents(), ""]
        for entry in self.entries():
            parts += ["---", "", entry.markdown(), ""]
        return "\n".join(parts)


if __name__ == "__main__":
    sys.stdout.write(Reference(type_names()).markdown())
