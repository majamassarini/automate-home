# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.tests.cli import test_flow
from home.tests.cli.test_get import Command


class TestGraph(Command):
    FILES = test_flow.FILES

    def test_text_is_a_tree_of_the_events(self):
        status, out, err = self.homectl("graph", "appliance", "luce bagno")
        self.assertEqual(0, status)
        self.assertEqual("", err)
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^source: ")
        self.assertEqual("luce bagno (light)", lines[1])
        self.assertIn(
            "  forced.Off: Forced On -> Off, Forced On -> On, On -> Forced Off",
            lines,
        )
        self.assertIn("    <- schedule 'sera' (cron, through 'luci')", lines)

    def test_text_shows_the_mistakes(self):
        _, out, _ = self.homectl("graph", "appliance", "luce bagno")
        self.assertIn(
            "       ! light ignores sleepiness.Awake: no state reacts to it or keeps it",
            out.splitlines(),
        )

    def test_text_shows_what_it_starts(self):
        _, out, _ = self.homectl("graph", "appliance", "sensore bagno")
        self.assertIn("  starts: schedule 'cortesia'", out)
        self.assertIn("-> luce bagno (light): courtesy.On", out)

    def test_mermaid(self):
        status, out, _ = self.homectl(
            "graph", "appliance", "luce bagno", "-o", "mermaid"
        )
        self.assertEqual(0, status)
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^%% source: ")
        self.assertEqual("flowchart LR", lines[1])
        self.assertIn('  a1[["luce bagno (light)"]]', lines)
        self.assertRegex(
            lines[-1], r"^  linkStyle [0-9,]+ stroke:red,color:red$"
        )

    def test_dot(self):
        status, out, _ = self.homectl(
            "graph", "appliance", "luce bagno", "-o", "dot"
        )
        self.assertEqual(0, status)
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^// source: ")
        self.assertEqual('digraph "luce bagno" {', lines[1])
        self.assertEqual("}", lines[-1])
        self.assertTrue(any("color=red" in line for line in lines))

    def test_an_unknown_appliance(self):
        status, out, err = self.homectl("graph", "appliance", "nessuna")
        self.assertEqual((1, ""), (status, out))
        self.assertEqual("error: appliance 'nessuna' not found\n", err)

    def test_an_unknown_kind(self):
        status, _, err = self.homectl("graph", "group", "luci")
        self.assertEqual(1, status)
        self.assertEqual(
            "error: can't graph 'group', choose one of: appliance, type\n", err
        )

    def test_a_type_needs_no_configuration(self):
        status, out, err = self.homectl(
            "graph", "type", "sensor.motion", config=False
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            "sensor.motion, initially Missed\n"
            "  Missed -> Spotted: motion.Spotted\n"
            "  Spotted -> Missed: motion.Missed\n",
            out,
        )

    def test_a_type_as_mermaid_and_dot(self):
        _, out, _ = self.homectl("graph", "type", "light", "-o", "mermaid")
        self.assertEqual("stateDiagram-v2", out.splitlines()[0])
        self.assertIn('  state "Forced On" as s2', out.splitlines())
        _, out, _ = self.homectl("graph", "type", "light", "-o", "dot")
        self.assertIn("  start -> s1;", out.splitlines())

    def test_an_unknown_type(self):
        status, out, err = self.homectl("graph", "type", "lamp")
        self.assertEqual((1, ""), (status, out))
        self.assertEqual("error: appliance type 'lamp' not found\n", err)
