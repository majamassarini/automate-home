# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The appliance catalogue, ``APPLIANCES.md``, generated from the appliance
types: each type's description from its docstring, its events and its
state diagram from its contract, and a link to its behave scenarios.
Nothing in it is written by hand, so it can't drift from the code.

Regenerate it with::

    python -m home.explain.catalogue > APPLIANCES.md
"""

import inspect
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import home
from home.cli.graph import StateGraph
from home.explain.contracts import appliance_type, contract_of, event_type
from home.explain.events import short

FAMILIES = (
    ("light", "Lights"),
    ("socket", "Sockets"),
    ("sprinkler", "Garden"),
    ("curtain", "Curtains"),
    ("thermostat", "Heating"),
    ("sound", "Sound"),
    ("sensor", "Sensors"),
)

SCENARIOS = (
    "https://automate-home.readthedocs.io/en/latest/features/"
    "features.{}.feature-file.html"
)

INTRODUCTION = """\
# Appliance reference

Every appliance type: what it is for, the events that change its state,
and its states. This file is generated from the types themselves
(`python -m home.explain.catalogue > APPLIANCES.md`): don't edit it by
hand, change the type's docstring instead.

Events are named as for that type: `forced.On` is the type's own forced
event. In a diagram, an arrow means that the event **can** lead from one
state to the other; whether it does depends on the other events the
appliance keeps, which the notes of each type explain. The events between
two states share one arrow.

Two mechanisms explain most of the arrows leaving a forced state:

- **Unforcing**: `forced.Not`, or the forced event that undoes the state
  (`forced.Off` in Forced On), recomputes the natural state from the
  events the appliance keeps, so it can land in any unforced state.
- **Auto-unlock**: in some forced states, some events make the appliance
  work out what the automation would do; if that is the forced state's
  own decision, the appliance moves to the unforced state, and automation
  takes over again.
"""


def type_names() -> List[str]:
    """
    Every appliance type automate-home has, by name.

    >>> "light.zone" in type_names(), "sensor.thermometer" in type_names()
    (True, True)
    """
    base = Path(home.appliance.__file__).parent
    names = (
        ".".join(path.relative_to(base).parent.parts)
        for path in base.rglob("__init__.py")
    )
    return sorted(
        name for name in names if name and contract_of(name) is not None
    )


@dataclass(frozen=True)
class Entry:
    """
    One appliance type in the catalogue.

    >>> entry = Entry("light")
    >>> entry.module
    'home.appliance.light.Appliance'
    """

    type_name: str

    @property
    def module(self) -> str:
        """
        The type's class.

        >>> Entry("sound.player").module
        'home.appliance.sound.player.Appliance'
        """
        return "home.appliance.{}.Appliance".format(self.type_name)

    @property
    def described(self) -> bool:
        """
        Whether the type has transitions to describe: a sensor with a
        single state only keeps its last value.

        >>> Entry("light").described, Entry("sensor.thermometer").described
        (True, False)
        """
        return bool(StateGraph.of(self.type_name).edges)

    def description(self) -> str:
        """
        The type's docstring, without its examples, in Markdown: a
        ``:class:`` reference to another type links to its entry.

        >>> print(Entry("sensor.motion").description())
        Follows a motion detector: Spotted or Missed.
        <BLANKLINE>
        Default state: **Missed**.
        >>> "[curtain.outdoor](#curtainoutdoor)" in Entry(
        ...     "curtain.outdoor.bedroom").description()
        True
        """
        text = inspect.cleandoc(appliance_type(self.type_name).__doc__)
        text = text.split("\n>>>")[0].replace("``", "`").strip()
        return re.sub(
            r":class:`home\.appliance\.([a-z_.]+)\.Appliance`",
            lambda m: "[{}](#{})".format(m[1], m[1].replace(".", "")),
            text,
        )

    def events(self) -> List[Tuple[str, str, List[str]]]:
        """
        The events that change the type's state: their name for this type,
        their tag, and their values. ``forced`` comes last.

        >>> for name, tag, values in Entry("light").events():
        ...     print(name, tag, values)
        courtesy home.event.courtesy.Event ['On', 'Off']
        sun.brightness home.event.sun.brightness.Event ['Bright', 'Dark', 'DeepDark']
        forced home.appliance.light.event.forced.Event ['On', 'Off', 'Not']
        """
        tags = {
            event_type(transition.event)
            for transition in contract_of(self.type_name).transitions
        }
        rows = []
        for tag in tags:
            values = [member.name for member in home.event.registry[tag]]
            name = short("{}.{}".format(tag, values[0]), self.type_name)
            rows.append((name.rpartition(".")[0], tag, values))
        return sorted(rows, key=lambda row: (row[0] == "forced", row[0]))

    def scenarios(self) -> str:
        """
        The page of the type's behave scenarios.

        >>> Entry("light.zone").scenarios()
        'https://automate-home.readthedocs.io/en/latest/features/features.light_zone.feature-file.html'
        """
        return SCENARIOS.format(self.type_name.replace(".", "_"))

    def markdown(self) -> str:
        """
        The type's entry.

        >>> print(Entry("sensor.scene").markdown())
        ## sensor.scene
        <BLANKLINE>
        `home.appliance.sensor.scene.Appliance`
        <BLANKLINE>
        A scene button: Triggered when it is pressed, Untriggered a few seconds
        later or when the scene ends. A scene usually starts on the change from
        Untriggered to Triggered.
        <BLANKLINE>
        Default state: **Untriggered**.
        <BLANKLINE>
        | Event | Tag | Values |
        |---|---|---|
        | `scene` | `home.event.scene.Event` | `Triggered`, `Untriggered` |
        <BLANKLINE>
        <!-- homectl graph type sensor.scene -o mermaid -->
        ```mermaid
        stateDiagram-v2
          state "Untriggered" as s1
          state "Triggered" as s2
          [*] --> s1
          s1 --> s2 : scene.Triggered
          s2 --> s1 : scene.Untriggered
        ```
        """
        rows = [
            "| `{}` | `{}` | {} |".format(
                name, tag, ", ".join("`{}`".format(v) for v in values)
            )
            for name, tag, values in self.events()
        ]
        lines = [
            "## " + self.type_name,
            "",
            "`{}`".format(self.module),
            "",
            self.description(),
            "",
            "| Event | Tag | Values |",
            "|---|---|---|",
        ] + rows
        lines += [
            "",
            "<!-- homectl graph type {} -o mermaid -->".format(self.type_name),
            "```mermaid",
            StateGraph.of(self.type_name).mermaid().rstrip("\n"),
            "```",
        ]
        if Path(self._feature()).exists():
            lines += [
                "",
                "Its behave scenarios: [{}]({}).".format(
                    self._feature().name, self.scenarios()
                ),
            ]
        return "\n".join(lines)

    def _feature(self) -> Path:
        """
        The type's behave feature file.

        >>> Entry("light.zone")._feature().name
        'light_zone.feature'
        """
        base = Path(home.__file__).parent / "features"
        return base / "{}.feature".format(self.type_name.replace(".", "_"))


@dataclass(frozen=True)
class Catalogue:
    """
    Every appliance type with transitions, grouped by family.

    >>> Catalogue(type_names()).entries()[0].type_name
    'light'
    """

    names: List[str]

    def entries(self) -> List[Entry]:
        """
        The described types, family by family, by name within a family.

        >>> [e.type_name for e in Catalogue(["sensor.motion", "light"]).entries()]
        ['light', 'sensor.motion']
        """
        found = [Entry(name) for name in self.names if Entry(name).described]
        order = [family for family, _ in FAMILIES]
        return sorted(
            found,
            key=lambda e: (
                order.index(e.type_name.split(".")[0]),
                e.type_name,
            ),
        )

    def single_state(self) -> List[str]:
        """
        The types without transitions, which only keep their last value.

        >>> Catalogue(["light", "sensor.thermometer"]).single_state()
        ['sensor.thermometer']
        """
        return [name for name in self.names if not Entry(name).described]

    def contents(self) -> str:
        """
        One line per family, linking its types.

        >>> print(Catalogue(["light", "light.zone"]).contents())
        - Lights: [light](#light), [light.zone](#lightzone)
        """
        lines = []
        for family, title in FAMILIES:
            names = [
                e.type_name
                for e in self.entries()
                if e.type_name.split(".")[0] == family
            ]
            if names:
                lines.append(
                    "- {}: {}".format(
                        title,
                        ", ".join(
                            "[{}](#{})".format(n, n.replace(".", ""))
                            for n in names
                        ),
                    )
                )
        return "\n".join(lines)

    def markdown(self) -> str:
        """
        The whole catalogue.

        >>> text = Catalogue(type_names()).markdown()
        >>> text.startswith("# Appliance reference"), "## sound.player" in text
        (True, True)
        """
        sensors = ", ".join("`{}`".format(n) for n in self.single_state())
        parts = [
            INTRODUCTION,
            "Sensors with a single state ({}) only keep their last value,"
            " and aren't described here.".format(sensors),
            "",
            "## Contents",
            "",
            self.contents(),
            "",
        ]
        for entry in self.entries():
            parts += ["---", "", entry.markdown(), ""]
        return "\n".join(parts)


if __name__ == "__main__":
    sys.stdout.write(Catalogue(type_names()).markdown())
