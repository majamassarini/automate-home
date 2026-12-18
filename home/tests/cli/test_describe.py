# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

import io
import json
import unittest

import yaml

from home.cli import main, output
from home.configuration.resource import (
    Appliance,
    Performer,
    Schedule,
    Source,
    Tagged,
)
from home.tests.configuration.test_configuration import ConfigurationDirectory
from home.tests.configuration.test_wiring import EXAMPLE, example


def manifests(configuration):
    """The configuration's resources as one manifest file."""
    documents = []
    for kind in ("appliances", "groups", "performers", "schedules"):
        for resource in getattr(configuration, kind):
            documents.append(
                (
                    None,
                    dict(
                        kind=resource.KIND,
                        name=resource.name,
                        **resource.spec(),
                    ),
                )
            )
    return {"example.yaml": output.yaml_documents(documents)}


class AnyTag(yaml.SafeLoader):
    """Reads any tag, without building what it tags."""


AnyTag.add_multi_constructor("!", lambda loader, suffix, node: None)


class Command(unittest.TestCase):
    CONFIGURATION = EXAMPLE

    def setUp(self):
        self.directory = ConfigurationDirectory(manifests(self.CONFIGURATION))
        self.addCleanup(self.directory.cleanup)

    def homectl(self, *argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        status = main(
            list(argv) + ["--config", str(self.directory.root)], stdout, stderr
        )
        return status, stdout.getvalue(), stderr.getvalue()


class TestDescribeAppliance(Command):
    def test_text(self):
        status, out, err = self.homectl("describe", "appliance", "Sonos Bagno")
        self.assertEqual((status, err), (0, ""))
        lines = out.splitlines()
        self.assertRegex(lines[0], r"^source: .+ \(revision [0-9a-f]{12}\)$")
        self.assertEqual("Name:        Sonos Bagno", lines[1])
        self.assertIn("States (initial Off):", lines)
        self.assertIn(
            "  Sleepy Forced On  is_on: true  is_fading: false"
            "  is_circadian_rhythm: false",
            lines,
        )
        self.assertIn("Sent, but its type uses none of them:", lines)

    def test_a_property_shows_who_sets_it_in_each_state(self):
        _, out, _ = self.homectl("describe", "appliance", "Sonos Bagno")
        off = out.split("\n  Off")[1].split("\n  Fade In")[0]
        self.assertIn("volume: sound.player.event.volume.Event", off)
        self.assertIn("schedule 'evening volume'", off)
        sleepy = out.split("\n  Sleepy Forced On")[1].split("\n  Forced")[0]
        self.assertIn("volume: sound.player.event.sleepy_volume.Event", sleepy)
        self.assertIn("nothing here sets it: its default", sleepy)
        self.assertNotIn("evening volume", sleepy)

    def test_yaml(self):
        status, out, _ = self.homectl(
            "describe", "appliance", "Sonos Bagno", "-o", "yaml"
        )
        self.assertEqual(status, 0)
        self.assertTrue(out.startswith("# source: "))
        description = yaml.safe_load(out)
        self.assertEqual("sound.player", description["type"])
        self.assertEqual(
            ["Fade In"],
            [
                change["to"]
                for change in description["states"]["Off"]["changes"]
                if change["event"] == "home.event.sleepiness.Event.Awake"
            ][0],
        )

    def test_json(self):
        status, out, err = self.homectl(
            "describe", "appliance", "luce bagno", "-o", "json"
        )
        self.assertEqual(status, 0)
        self.assertTrue(err.startswith("source: "))
        [description] = json.loads(out)
        self.assertEqual(
            ["light off", "scene"],
            [schedule["name"] for schedule in description["schedules"]],
        )

    def test_not_found(self):
        status, out, err = self.homectl("describe", "appliance", "nobody")
        self.assertEqual((status, out), (1, ""))
        self.assertEqual("error: appliance 'nobody' not found\n", err)

    def test_a_kind_it_cannot_describe(self):
        status, _, err = self.homectl("describe", "group", "x")
        self.assertEqual(status, 1)
        self.assertIn("can't describe 'group'", err)

    def test_a_configuration_that_cannot_be_read(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        status = main(
            ["describe", "appliance", "x", "--config", "/nonexistent"],
            stdout,
            stderr,
        )
        self.assertEqual(status, 1)
        self.assertIn("is not a directory", stderr.getvalue())


def lonely():
    """The example, with an appliance nothing sends anything to, and one
    of a type automate-home doesn't have."""
    configuration = example()
    configuration.add(
        Appliance(
            "luce cantina", "light", "Lights", [], [], Source("x.yaml", 1)
        )
    )
    configuration.add(
        Appliance("lampada", "lamp", "Lights", [], [], Source("x.yaml", 4))
    )
    configuration.add(
        Appliance(
            "anemometro",
            "sensor.anemometer",
            "Sensors",
            [],
            [],
            Source("x.yaml", 7),
        )
    )
    for name, event in (
        ("strong wind performer", "Strong"),
        ("weak wind performer", "Weak"),
    ):
        configuration.add(
            Performer(
                name,
                "anemometro",
                [],
                [
                    Tagged(
                        "home_assistant_plugin.trigger.Threshold",
                        {
                            "events": [
                                Tagged("home.event.wind.Event." + event, "")
                            ]
                        },
                    )
                ],
                [],
                Source("x.yaml", 10),
            )
        )
    configuration.add(
        Schedule(
            "strong wind trigger",
            "protocol",
            [],
            ["luce bagno commands"],
            {"when triggered performers": "strong wind performer"},
            Source("x.yaml", 20),
        )
    )
    return configuration


class TestDescribeAnAppliance(Command):
    CONFIGURATION = lonely()

    def test_nothing_sent_to_it(self):
        _, out, _ = self.homectl("describe", "appliance", "luce cantina")
        self.assertIn(
            "  Off  is_on: false\n"
            "    nothing here changes its state (3 changes are possible)\n",
            out,
        )
        self.assertIn("Performers: -\n\nGroups: -\n\nSchedules: -\n", out)

    def test_the_events_a_schedule_passes_on_are_used(self):
        status, out, _ = self.homectl(
            "describe", "appliance", "anemometro", "-o", "json"
        )
        [description] = json.loads(out)
        self.assertEqual(
            ["home.event.wind.Event.Weak"],
            [e["event"] for e in description["not used by its type"]],
        )

    def test_an_unknown_type(self):
        status, out, _ = self.homectl("describe", "appliance", "lampada")
        self.assertEqual(status, 0)
        self.assertIn("States: unknown, automate-home has no type 'lamp'", out)


class TestRelated(Command):
    def test_yaml(self):
        status, out, _ = self.homectl(
            "get", "appliance", "Sonos Bagno", "--related", "-o", "yaml"
        )
        self.assertEqual(status, 0)
        documents = list(yaml.load_all(out, Loader=AnyTag))
        self.assertEqual(
            [
                ("appliance", "Sonos Bagno"),
                ("performer", "sonos commands bath"),
                ("performer", "sonos triggers bath"),
                ("group", "sound players commands for wakeup bath"),
                ("schedule", "wake up"),
                ("schedule", "turn sonos off after 1 hours"),
                ("schedule", "evening volume"),
                ("schedule", "lights on by mistake"),
                ("schedule", "scene"),
            ],
            [(d["kind"], d["name"]) for d in documents],
        )
        self.assertIn("# example.yaml:", out)

    def test_names(self):
        status, out, _ = self.homectl(
            "get", "appliance", "luce bagno", "--related", "-o", "names"
        )
        self.assertEqual(status, 0)
        self.assertEqual(
            "appliance/luce bagno\n"
            "performer/luce bagno commands\n"
            "schedule/light off\n"
            "schedule/scene\n",
            out,
        )

    def test_json(self):
        _, out, _ = self.homectl(
            "get", "appliance", "luce bagno", "--related", "-o", "json"
        )
        self.assertEqual(4, len(json.loads(out)))

    def test_needs_one_appliance_and_not_a_table(self):
        for argv in (
            ("get", "appliances", "--related", "-o", "yaml"),
            ("get", "performer", "x", "--related", "-o", "yaml"),
            ("get", "appliance", "luce bagno", "--related"),
        ):
            status, _, err = self.homectl(*argv)
            self.assertEqual(status, 1, argv)
            self.assertIn("--related needs one appliance", err)
