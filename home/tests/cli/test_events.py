# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import json

import yaml

from home.configuration.loader import _Loader
from home.tests.cli import test_flow
from home.tests.cli.test_get import Command

MISSING_PLUGIN = {
    "missing.yaml": """\
        - kind: performer
          name: sensore lontano
          for appliance: luce bagno
          triggers:
            - !nosuch_plugin.trigger.On
              addresses: []
              events: []
          commands: []
        """
}


class TestEvents(Command):
    FILES = test_flow.FILES

    def test_every_sender_of_an_event(self):
        status, out, err = self.homectl("events", "forced.Off")
        self.assertEqual(0, status)
        self.assertEqual("", err)
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^source: ")
        self.assertEqual(
            "home.appliance.light.event.forced.Event.Off", lines[1]
        )
        self.assertEqual("  luce bagno (light)", lines[2])
        self.assertIn(
            "schedule 'sera' (cron, through 'luci'): forced.Off", lines[3]
        )

    def test_what_an_appliance_receives_starts_and_commands(self):
        status, out, _ = self.homectl("events", "--appliance", "sensore bagno")
        self.assertEqual(0, status)
        self.assertIn("Starts:\n", out)
        self.assertIn("schedule 'cortesia'", out.split("Starts:")[1])
        self.assertIn("-> luce bagno: courtesy.On", out)

    def test_a_finding_is_shown_with_its_sender(self):
        _, out, _ = self.homectl("events", "sleepiness.Awake")
        self.assertIn(
            "      ! light ignores sleepiness.Awake: no state reacts to it or keeps it",
            out.splitlines(),
        )

    def test_yaml_and_json(self):
        _, out, _ = self.homectl("events", "volume", "-o", "yaml")
        [document] = list(yaml.load_all(out, Loader=_Loader))
        [delivered] = document["deliveries"]
        self.assertEqual(8, delivered["value"])
        self.assertEqual(
            "another state's property", delivered["findings"][0]["kind"]
        )
        _, out, err = self.homectl("events", "volume", "-o", "json")
        self.assertEqual(
            "Sonos Bagno", json.loads(out)[0]["deliveries"][0]["appliance"]
        )
        self.assertRegex(err, r"^source: ")

    def test_an_event_nothing_sends(self):
        status, out, err = self.homectl("events", "alarm.armed.On")
        self.assertEqual((0, ""), (status, out))
        self.assertEqual(
            "nothing sends an event named 'alarm.armed.On'\n", err
        )

    def test_either_an_event_or_an_appliance(self):
        for argv in (("events",), ("events", "forced.On", "--appliance", "x")):
            status, _, err = self.homectl(*argv)
            self.assertEqual(1, status)
            self.assertEqual(
                "error: give either an EVENT or --appliance NAME\n", err
            )

    def test_an_appliance_that_doesnt_exist(self):
        status, _, err = self.homectl("events", "--appliance", "nobody")
        self.assertEqual(1, status)
        self.assertEqual("error: appliance 'nobody' not found\n", err)


class TestMissingPlugin(Command):
    FILES = dict(test_flow.FILES, **MISSING_PLUGIN)

    def test_a_plugin_that_cant_be_imported_is_a_warning(self):
        status, _, err = self.homectl("events", "forced.Off")
        self.assertEqual(0, status)
        self.assertIn(
            "warning: can't import nosuch_plugin (No module named 'nosuch_plugin'):"
            " the triggers and commands of 1 performer aren't built, and what"
            " they send and start is missing\n",
            err,
        )
