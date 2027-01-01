# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import io
import json
import unittest

import yaml

from home.cli import main, output
from home.configuration.resource import (
    Appliance,
    Performer,
    Role,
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
        status, _, err = self.homectl("describe", "things", "x")
        self.assertEqual(status, 1)
        self.assertIn(
            "can't describe 'things', choose one of: appliance,", err
        )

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
                Role.INPUT,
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


def configured():
    """The example, with a player whose own events set its volume and its
    shuffle."""
    configuration = example()
    configuration.add(
        Appliance(
            "Sonos Cucina",
            "sound.player",
            "Sound Players",
            [
                Tagged("sound.player.event.volume.Event", {"value": 25}),
                Tagged(
                    "home.appliance.sound.player.event.shuffle.Event.On", ""
                ),
            ],
            [],
            Source("appliances.yaml", 40),
        )
    )
    return configuration


class TestDescribeValuesTheApplianceSets(Command):
    CONFIGURATION = configured()

    def test_its_events_set_them(self):
        _, out, _ = self.homectl(
            "describe", "appliance", "Sonos Cucina", "-o", "json"
        )
        [description] = json.loads(out)
        forced_on = description["states"]["Forced On"]["properties"]
        [volume] = forced_on["volume"]["sent by"]
        self.assertEqual("the appliance's events: 25", volume["sender"])
        self.assertEqual(
            description["source"], volume["source"]
        )  # where the appliance is written
        self.assertEqual(
            ["the appliance's events: On"],
            [s["sender"] for s in forced_on["shuffle"]["sent by"]],
        )

    def test_a_value_nothing_sets_is_its_default(self):
        _, out, _ = self.homectl("describe", "appliance", "Sonos Cucina")
        self.assertIn(
            "    playlist: sound.player.event.playlist.Event\n"
            "      nothing here sets it: its default\n",
            out,
        )
        self.assertRegex(out, r"      \S+:\d+  the appliance's events: 25\n")


class TestDescribeAnAppliance(Command):
    CONFIGURATION = lonely()

    def test_nothing_sent_to_it(self):
        _, out, _ = self.homectl("describe", "appliance", "luce cantina")
        reacting = (
            "home.event.courtesy.Event, home.event.sun.brightness.Event,"
            " home.appliance.light.event.forced.Event"
        )
        self.assertIn(
            "  Off  is_on: false\n"
            "    reacts to: " + reacting + "\n"
            "    nothing here sends: " + reacting + "\n"
            "    nothing here changes its state (3 changes are possible)\n",
            out,
        )
        self.assertIn("Performers: -\n\nGroups: -\n\nSchedules: -\n", out)

    def test_what_each_state_reacts_to_and_keeps(self):
        _, out, _ = self.homectl(
            "describe", "appliance", "luce bagno", "-o", "json"
        )
        [description] = json.loads(out)
        off = description["states"]["Off"]
        self.assertEqual(
            [
                "home.event.presence.Event",
                "home.appliance.light.event.forced.Event",
            ],
            off["reacts to"],
        )
        self.assertEqual(["home.event.presence.Event"], off["never sent"])
        self.assertIn("home.appliance.light.event.forced.Event", off["keeps"])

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


class TestDescribePerformer(Command):
    def test_text(self):
        status, out, err = self.homectl(
            "describe", "performer", "sonos commands bath"
        )
        self.assertEqual((status, err), (0, ""))
        self.assertIn("Appliance:  Sonos Bagno (sound.player)\n", out)
        self.assertIn(
            "    home.appliance.light.event.forced.Event.On"
            "  ignored by sound.player: Sonos Bagno\n",
            out,
        )
        self.assertIn(
            "Triggers: -\nCommands:\n  soco_plugin.command.Play\n", out
        )

    def test_what_it_starts(self):
        _, out, _ = self.homectl(
            "describe", "performer", "sonos triggers bath", "-o", "json"
        )
        [description] = json.loads(out)
        self.assertEqual(
            [("turn sonos off after 1 hours", False), ("scene", True)],
            [
                (s["name"], s["passes on its events"])
                for s in description["starts"]
            ],
        )
        self.assertEqual(
            [
                {
                    "trigger": "knx_plugin.trigger.dpt_switch.On",
                    "events": [
                        {
                            "event": "home.appliance.sound.player.event"
                            ".forced.Event.On"
                        }
                    ],
                }
            ],
            description["triggers"],
        )

    def test_not_found(self):
        status, _, err = self.homectl("describe", "performer", "nobody")
        self.assertEqual(status, 1)
        self.assertEqual("error: performer 'nobody' not found\n", err)


class TestDescribeGroup(Command):
    def test_yaml(self):
        status, out, _ = self.homectl(
            "describe",
            "group",
            "sound players commands for wakeup bath",
            "-o",
            "yaml",
        )
        self.assertEqual(status, 0)
        description = yaml.safe_load(out)
        self.assertEqual(
            ["sonos commands bath"],
            [p["name"] for p in description["performers"]],
        )
        self.assertEqual(
            {
                "home.appliance.light.event.forced.Event.On": {
                    "sound.player": ["Sonos Bagno"]
                }
            },
            description["receives"][1]["ignored"],
        )
        self.assertEqual([], description["starts"])


class TestDescribeSchedule(Command):
    def test_text(self):
        status, out, _ = self.homectl(
            "describe", "schedule", "lights on by mistake"
        )
        self.assertEqual(status, 0)
        self.assertIn(
            "  Sonos Bagno  sound.player  sonos commands bath"
            "  sound players commands for wakeup bath"
            "  home.appliance.light.event.forced.Event.On\n",
            out,
        )
        self.assertIn("Started by: -\n", out)

    def test_the_fields_of_its_type(self):
        _, out, _ = self.homectl(
            "describe", "schedule", "turn sonos off after 1 hours"
        )
        self.assertIn(
            "Fields:  when triggered performers: sonos triggers bath,"
            " timeout seconds: 3600\n",
            out,
        )
        self.assertIn(
            "Started by:\n"
            "  PERFORMER            APPLIANCE    SOURCE\n"
            "  sonos triggers bath  Sonos Bagno  example.yaml:",
            out,
        )
        self.assertNotIn("Passes on", out)

    def test_a_timer_reaches_its_to_performers_later(self):
        _, out, _ = self.homectl("describe", "schedule", "scene", "-o", "json")
        [description] = json.loads(out)
        self.assertEqual(
            [
                ("luce bagno", "luce bagno commands"),
                ("Sonos Bagno", "sonos commands bath"),
            ],
            [(r["appliance"], r["through"]) for r in description["reaches"]],
        )
        self.assertEqual(
            ["sonos triggers bath"],
            [s["performer"] for s in description["started by"]],
        )

    def test_a_value_that_is_not_an_event(self):
        _, out, _ = self.homectl("describe", "schedule", "evening volume")
        self.assertIn(
            "  notify events: sound.player.event.volume.Event = 15,"
            " 30 (not an event)\n",
            out,
        )
        self.assertIn("  sonos commands bath  -\n", out)


def watching():
    """The example, with a schedule watching the player and switching the
    bathroom light on."""
    configuration = example()
    configuration.add(
        Schedule(
            "player on, light on",
            "state.entering.to",
            [],
            ["sonos commands bath"],
            {
                "when appliance state became": "Forced On",
                "and notify new events": [
                    Tagged("home.appliance.light.event.forced.Event.On", "")
                ],
                "to performers": "luce bagno commands",
            },
            Source("scenes.yaml", 20),
        )
    )
    configuration.check()
    return configuration


class TestDescribeAWatchingSchedule(Command):
    CONFIGURATION = watching()

    def test_it_reaches_only_its_to_performers(self):
        _, out, _ = self.homectl(
            "describe", "schedule", "player on, light on", "-o", "json"
        )
        [description] = json.loads(out)
        self.assertEqual(
            [("luce bagno", "luce bagno commands")],
            [(r["appliance"], r["through"]) for r in description["reaches"]],
        )


def acting():
    """The example, with an action sending the bathroom light its settings
    again 8 s after it is forced on, and on its own button."""
    configuration = example()
    configuration.add(
        Performer(
            "luce bagno again",
            "luce bagno",
            [],
            [],
            [
                Tagged(
                    "knx_plugin.command.dpt_switch.OnOff",
                    {"addresses": ["1/1/1"]},
                )
            ],
            Source("luci/bagno.yaml", 30),
            Role.ACTION,
        )
    )
    configuration.add(
        Schedule(
            "again after 8 s",
            "state.entering.delay",
            [],
            ["luce bagno again"],
            {
                "when appliance state became": "Forced On",
                "notify events": [
                    Tagged("home.appliance.light.event.forced.Event.On", "")
                ],
                "and timeout expires": 8,
            },
            Source("luci/bagno.yaml", 40),
        )
    )
    configuration.check()
    return configuration


class TestDescribeAnAction(Command):
    CONFIGURATION = acting()

    def test_it_says_what_runs_it(self):
        _, out, _ = self.homectl("describe", "performer", "luce bagno again")
        self.assertIn(
            "Runs:\n"
            "  WHEN                                                       BY"
            "                          SOURCE\n"
            "  8 s after entering 'Forced On', unless it leaves it first"
            "  schedule 'again after 8 s'  example.yaml:",
            out,
        )

    def test_the_data_has_it(self):
        _, out, _ = self.homectl(
            "describe", "performer", "luce bagno again", "-o", "json"
        )
        [description] = json.loads(out)
        self.assertEqual(
            [
                (
                    "8 s after entering 'Forced On', unless it leaves it first",
                    "schedule 'again after 8 s'",
                )
            ],
            [(r["when"], r["by"]) for r in description["runs"]],
        )

    def test_only_actions_say_it(self):
        _, out, _ = self.homectl(
            "describe", "performer", "sonos triggers bath"
        )
        self.assertNotIn("Runs", out)


class TestDescribeAutomateHome(unittest.TestCase):
    def homectl(self, *argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        status = main(list(argv), stdout, stderr)
        return status, stdout.getvalue(), stderr.getvalue()

    def test_a_type(self):
        status, out, _ = self.homectl("describe", "type", "sound.player")
        self.assertEqual(status, 0)
        self.assertTrue(out.startswith("source: automate-home "))
        self.assertIn(
            "  Sleepy Forced On  is_on: true  is_fading: false"
            "  is_circadian_rhythm: false\n",
            out,
        )
        self.assertIn(
            "    volume: sound.player.event.sleepy_volume.Event\n", out
        )

    def test_a_type_as_data(self):
        _, out, _ = self.homectl("describe", "type", "light", "-o", "yaml")
        description = yaml.safe_load(out)
        self.assertEqual("Off", description["initial"])
        self.assertEqual(64, len(description["fingerprint"]))
        self.assertEqual(
            [
                {
                    "event": "home.appliance.light.event.forced.Event.On",
                    "to": ["Forced On"],
                }
            ],
            [
                change
                for change in description["states"]["Off"]["changes"]
                if change["event"].endswith("forced.Event.On")
            ],
        )

    def test_an_event(self):
        status, out, _ = self.homectl(
            "describe", "event", "home.event.sleepiness.Event"
        )
        self.assertEqual(status, 0)
        self.assertIn("Values: Asleep, Awake, Sleepy\n", out)
        self.assertIn(
            "  sound.player\n    Off: home.event.sleepiness.Event.Awake -> Fade In\n",
            out,
        )
        self.assertNotIn("  curtain.outdoor\n", out)

    def test_an_event_nobody_uses(self):
        _, out, _ = self.homectl(
            "describe", "event", "home.event.holiday.Event"
        )
        self.assertIn("Used by: -\n", out)

    def test_not_found(self):
        for kind in ("type", "event"):
            status, _, err = self.homectl("describe", kind, "lamp")
            self.assertEqual(status, 1)
            self.assertEqual("error: {} 'lamp' not found\n".format(kind), err)


class TestTheDefaultsShortcut(unittest.TestCase):
    """describe event explores only the types whose initial state keeps
    the event among its DEFAULTS: no state of a type may react to or keep
    an event that isn't there."""

    def test_every_type(self):
        from home.cli import kinds
        from home.cli.describe.automate_home import _defaults
        from home.explain.contracts import used_by

        for name, klass in kinds.Types().items(kinds.Filters()):
            with self.subTest(name):
                self.assertLessEqual(used_by(name), set(_defaults(klass)))


class TestDescribeEdges(Command):
    CONFIGURATION = lonely()

    def test_a_group_or_schedule_that_does_not_exist(self):
        for kind in ("group", "schedule"):
            status, _, err = self.homectl("describe", kind, "nobody")
            self.assertEqual(status, 1)
            self.assertEqual(
                "error: {} 'nobody' not found\n".format(kind), err
            )

    def test_a_schedule_that_sends_nothing_of_its_own(self):
        _, out, _ = self.homectl("describe", "schedule", "strong wind trigger")
        self.assertIn(
            "Sends: -\n"
            "Passes on the events of: strong wind performer\n"
            "  home.event.wind.Event.Strong\n",
            out,
        )


class TestAutomateHomeText(unittest.TestCase):
    def test_an_incomplete_contract(self):
        from home.cli.describe.automate_home import Types

        text = Types().text(
            {
                "name": "big",
                "description": "",
                "initial": "Off",
                "complete": False,
                "fingerprint": "0123456789abcdef",
                "states": {},
            }
        )
        self.assertIn(
            "Fingerprint:  0123456789ab (incomplete: too many states to"
            " explore)\n",
            text,
        )

    def test_an_event_kept_by_some_states(self):
        from home.cli.describe.automate_home import Events

        text = Events().text(
            {
                "name": "e",
                "values": ["On"],
                "used by": [
                    {
                        "type": "t",
                        "changes": [],
                        "sets": {},
                        "kept by": ["Off"],
                        "kept by every state": False,
                    }
                ],
            }
        )
        self.assertIn("  t\n    kept by: Off\n", text)

    def test_a_type_that_does_not_use_an_event(self):
        from home.cli.describe.automate_home import _use

        self.assertIsNone(
            _use("light.presence", "home.event.sleepiness.Event")
        )
