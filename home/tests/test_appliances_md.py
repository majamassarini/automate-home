# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""APPLIANCES.md draws each appliance type's states with the diagram
``homectl graph type TYPE -o mermaid`` generates: when a type changes,
regenerate its diagram."""

import re
import unittest
from pathlib import Path

from home.cli.graph import StateGraph

APPLIANCES_MD = Path(__file__).resolve().parents[2] / "APPLIANCES.md"

DIAGRAM = re.compile(
    r"<!-- homectl graph type (?P<type>\S+) -o mermaid -->\n"
    r"```mermaid\n(?P<diagram>.*?)```",
    re.DOTALL,
)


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
        missing = []
        for name in (
            path.relative_to(Path(__file__).resolve().parents[1] / "appliance")
            for path in (
                Path(__file__).resolve().parents[1] / "appliance"
            ).rglob("__init__.py")
        ):
            type_name = ".".join(name.parent.parts)
            found = StateGraph.of(type_name) if type_name else None
            if (
                found is not None
                and found.edges
                and type_name not in described
            ):
                missing.append(type_name)
        self.assertEqual([], sorted(missing))
