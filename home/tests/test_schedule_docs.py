# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
SCHEDULES.md, the schedule reference, is generated from the schedule types
(:mod:`home.explain.schedules`), and every example in it is built as the
brain builds a schedule. Regenerate it with::

    python -m home.explain.schedules > SCHEDULES.md
"""

import tempfile
import unittest
from pathlib import Path

import home
from home.configuration.build import Resolver
from home.configuration.loader import load
from home.explain.schedules import Entry, Reference, type_names

ROOT = Path(__file__).parents[2]


class StandIn(home.protocol.Trigger):
    """A protocol trigger of a performer a schedule names: it never fires."""

    def is_triggered(self, another_description):
        return False


def stand_in(name: str) -> home.Performers:
    """A group of one performer, with one protocol trigger."""
    appliance = home.appliance.light.Appliance(name, [])
    trigger = StandIn(object)
    trigger.label = name
    return home.Performers([home.Performer(name, appliance, [], [trigger])])


def build(entry: Entry) -> list:
    """The triggers the brain builds from the type's example."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "example.yaml").write_text(entry.example())
        configuration = load(root)
        (schedule,) = configuration.schedules
        # An example is one schedule: the groups and performers it names
        # aren't there, and that is its only problem allowed.
        names = (
            schedule.for_groups
            + schedule.for_performers
            + schedule.performer_references()
        )
        others = [
            problem
            for problem in configuration.problems
            if not any(repr(name) in problem.message for name in names)
        ]
        assert not others, others
        assert schedule.type == entry.type_name, schedule.type
        mapping = dict(Resolver(root).resolve(schedule.fields))
        mapping["name"] = schedule.name
        groups = {
            name: stand_in(name) for name in schedule.performer_references()
        }
        return entry.builder()._run(mapping, groups)


class TestSchedules(unittest.TestCase):
    def test_it_is_the_generated_reference(self):
        self.assertEqual(
            (ROOT / "SCHEDULES.md").read_text(),
            Reference(type_names()).markdown(),
            "regenerate it with: python -m home.explain.schedules"
            " > SCHEDULES.md",
        )

    def test_every_type_is_described_with_an_example(self):
        for name in type_names():
            with self.subTest(name):
                self.assertTrue(Entry(name).description())
                self.assertTrue(Entry(name).example())

    def test_every_example_builds(self):
        for name in type_names():
            with self.subTest(name):
                entry = Entry(name)
                # a cancellable delay also builds its canceller
                self.assertTrue(
                    any(isinstance(t, entry.trigger) for t in build(entry))
                )


if __name__ == "__main__":
    unittest.main()
