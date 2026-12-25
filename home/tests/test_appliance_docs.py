# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The appliance documentation draws each type's states with the diagram
``homectl graph type TYPE -o mermaid`` generates:

- APPLIANCES.md (rendered by GitHub) holds a copy: when a type changes,
  regenerate its diagram;
- docs/source/appliances.rst (rendered by Read the Docs) has an
  ``appliance-states`` directive per type, which makes the diagram when
  the documentation is built.

Both must describe every appliance type.
"""

import re
import unittest
from pathlib import Path
from typing import List

from home.cli.graph import StateGraph

ROOT = Path(__file__).resolve().parents[2]
APPLIANCES_MD = ROOT / "APPLIANCES.md"
APPLIANCES_RST = ROOT / "docs" / "source" / "appliances.rst"

DIAGRAM = re.compile(
    r"<!-- homectl graph type (?P<type>\S+) -o mermaid -->\n"
    r"```mermaid\n(?P<diagram>.*?)```",
    re.DOTALL,
)


def appliance_types() -> List[str]:
    """Every appliance type: a package of home/appliance with a
    contract."""
    base = ROOT / "home" / "appliance"
    names = (
        ".".join(path.relative_to(base).parent.parts)
        for path in base.rglob("__init__.py")
    )
    return sorted(name for name in names if name and StateGraph.of(name))


def with_transitions() -> List[str]:
    return [name for name in appliance_types() if StateGraph.of(name).edges]


class TestAppliancesMd(unittest.TestCase):
    def test_every_diagram_is_the_generated_one(self):
        found = list(DIAGRAM.finditer(APPLIANCES_MD.read_text()))
        self.assertGreater(len(found), 0)
        for match in found:
            with self.subTest(type=match["type"]):
                self.assertEqual(
                    StateGraph.of(match["type"]).mermaid(),
                    match["diagram"],
                    "regenerate it with: homectl graph type {} -o mermaid".format(
                        match["type"]
                    ),
                )

    def test_every_type_with_transitions_is_described(self):
        described = {
            m["type"] for m in DIAGRAM.finditer(APPLIANCES_MD.read_text())
        }
        self.assertEqual(
            [], [name for name in with_transitions() if name not in described]
        )


class TestAppliancesRst(unittest.TestCase):
    def test_every_type_is_described(self):
        text = APPLIANCES_RST.read_text()
        self.assertEqual(
            [],
            [
                name
                for name in appliance_types()
                if ".. autoclass:: home.appliance.{}.Appliance\n".format(name)
                not in text
            ],
        )

    def test_every_type_with_transitions_has_its_diagram(self):
        text = APPLIANCES_RST.read_text()
        self.assertEqual(
            [],
            [
                name
                for name in with_transitions()
                if ".. appliance-states:: {}\n".format(name) not in text
            ],
        )
