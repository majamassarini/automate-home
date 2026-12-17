# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

import tempfile
import textwrap
import unittest
from pathlib import Path

from home import configuration
from home.configuration import (
    LegacyLayout,
    Source,
    Tagged,
)

ADDRESSES = """\
knx:
  sonos_bagno_switch: 0x0E39
"""

SECRETS = """\
latitude: 45.0
"""

# One configuration, written in today's layout ...
LEGACY = {
    "appliances.yaml": """\
        !Appliances
        Sound Players:
          - !sound.player.Appliance
            name: "Sonos Bagno"
            events: []
        Lights:
          - !light.Appliance
            name: "luce bagno"
            events: [ !switch.Event.Off ]
            events_disabled: [ !presence.Event.On ]
        """,
    "performer/sonos.yaml": """\
        - !Performer
          name: "sonos commands bath"
          for appliance: "Sonos Bagno"
          triggers: []
          commands:
            - !soco_plugin.command.Play {addresses: [bagno]}
        - !Performer
          name: "sonos triggers bath"
          for appliance: "Sonos Bagno"
          triggers:
            - !knx_plugin.trigger.dpt_switch.On
              addresses: [!address knx.sonos_bagno_switch]
              events: [ !forced.Event.On ]
          commands: []
        """,
    "performers/sonos.yaml": """\
        sound players commands for wakeup bath:
          - "sonos commands bath"
        """,
    "scheduler_triggers/wakeup.yaml": """\
        - !cron.Trigger
          name: "wake up"
          hour: 7
          minute: 0
          notify events: [ !sound.player.Event.FadeIn ]
        - !protocol.delay.own_events.Trigger
          name: "turn sonos off after 1 hours"
          when triggered performers: "sonos triggers bath"
          timeout seconds: 3600
          notify events: [ !switch.Event.Off ]
        """,
    "scheduler/wakeup.yaml": """\
        - !schedule
          trigger: "wake up"
          for performers: "sound players commands for wakeup bath"
        - !schedule
          trigger: "turn sonos off after 1 hours"
          for performers: "sonos commands bath"
        """,
}

# ... and in resources with a kind and a name.
MANIFESTS = {
    "appliances.yaml": """\
        - kind: appliance
          name: Sonos Bagno
          type: sound.player
          collection: Sound Players
        - kind: appliance
          name: luce bagno
          type: light
          collection: Lights
          events: [ !switch.Event.Off ]
          events_disabled: [ !presence.Event.On ]
        """,
    "sonos/bagno.yaml": """\
        kind: group
        name: sound players commands for wakeup bath
        ---
        - kind: performer
          name: sonos commands bath
          for appliance: Sonos Bagno
          in groups: [sound players commands for wakeup bath]
          triggers: []
          commands:
            - !soco_plugin.command.Play {addresses: [bagno]}
        - kind: performer
          name: sonos triggers bath
          for appliance: Sonos Bagno
          triggers:
            - !knx_plugin.trigger.dpt_switch.On
              addresses: [!address knx.sonos_bagno_switch]
              events: [ !forced.Event.On ]
          commands: []
        """,
    "sonos/wakeup.yaml": """\
        - kind: schedule
          name: wake up
          type: cron
          for groups: [sound players commands for wakeup bath]
          hour: 7
          minute: 0
          notify events: [ !sound.player.Event.FadeIn ]
        - kind: schedule
          name: turn sonos off after 1 hours
          type: protocol.delay.own_events
          for performers: [sonos commands bath]
          when triggered performers: sonos triggers bath
          timeout seconds: 3600
          notify events: [ !switch.Event.Off ]
        """,
}


class ConfigurationDirectory(object):
    """A temporary configuration directory with the given files."""

    def __init__(self, files):
        self._directory = tempfile.TemporaryDirectory()
        self.root = Path(self._directory.name)
        files = dict(files)
        files.setdefault("addresses.yaml", ADDRESSES)
        files.setdefault("secrets.yaml", SECRETS)
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(content), encoding="utf-8")

    def cleanup(self):
        self._directory.cleanup()


class TestBothLayouts(unittest.TestCase):
    def setUp(self):
        self.legacy = ConfigurationDirectory(LEGACY)
        self.manifests = ConfigurationDirectory(MANIFESTS)
        self.addCleanup(self.legacy.cleanup)
        self.addCleanup(self.manifests.cleanup)

    def test_each_layout_is_recognised(self):
        self.assertTrue(LegacyLayout.is_used_by(self.legacy.root))
        self.assertFalse(LegacyLayout.is_used_by(self.manifests.root))

    def test_they_give_the_same_resources(self):
        legacy = configuration.load(self.legacy.root)
        manifests = configuration.load(self.manifests.root)
        self.assertEqual([], legacy.problems)
        self.assertEqual([], manifests.problems)
        self.assertEqual(manifests.dump(), legacy.dump())
        self.assertEqual(manifests.revision, legacy.revision)

    def test_the_revision_is_stable(self):
        self.assertEqual(
            configuration.load(self.manifests.root).revision,
            configuration.load(self.manifests.root).revision,
        )

    def test_the_legacy_layout_moves_groups_and_targets(self):
        loaded = configuration.load(self.legacy.root)
        self.assertEqual(
            ["sound players commands for wakeup bath"],
            loaded.performer("sonos commands bath").in_groups,
        )
        self.assertEqual(
            ["sound players commands for wakeup bath"],
            loaded.schedule("wake up").for_groups,
        )
        self.assertEqual(
            ["sonos commands bath"],
            loaded.schedule("turn sonos off after 1 hours").for_performers,
        )

    def test_disabled_events_are_kept(self):
        for root in (self.legacy.root, self.manifests.root):
            self.assertEqual(
                [Tagged("presence.Event.On", "")],
                configuration.load(root)
                .appliance("luce bagno")
                .events_disabled,
            )

    def test_the_type_is_the_tag_without_its_class(self):
        loaded = configuration.load(self.legacy.root)
        self.assertEqual("sound.player", loaded.appliance("Sonos Bagno").type)
        self.assertEqual(
            "protocol.delay.own_events",
            loaded.schedule("turn sonos off after 1 hours").type,
        )

    def test_tagged_values_are_kept_unbuilt(self):
        trigger = (
            configuration.load(self.manifests.root)
            .performer("sonos triggers bath")
            .triggers[0]
        )
        self.assertEqual("knx_plugin.trigger.dpt_switch.On", trigger.tag)
        self.assertEqual(
            [Tagged("address", "knx.sonos_bagno_switch")],
            trigger.value["addresses"],
        )

    def test_where_each_resource_is_written(self):
        legacy = configuration.load(self.legacy.root)
        manifests = configuration.load(self.manifests.root)
        self.assertEqual(
            Source("performer/sonos.yaml", 7),
            legacy.performer("sonos triggers bath").source,
        )
        self.assertEqual(
            Source("sonos/bagno.yaml", 11),
            manifests.performer("sonos triggers bath").source,
        )
        self.assertEqual(
            Source("sonos/bagno.yaml", 1),
            manifests.group("sound players commands for wakeup bath").source,
        )


class TestQueries(unittest.TestCase):
    def setUp(self):
        directory = ConfigurationDirectory(MANIFESTS)
        self.addCleanup(directory.cleanup)
        self.configuration = configuration.load(directory.root)

    def names(self, resources):
        return sorted(resource.name for resource in resources)

    def test_performers_of_an_appliance(self):
        self.assertEqual(
            ["sonos commands bath", "sonos triggers bath"],
            self.names(self.configuration.performers_of("Sonos Bagno")),
        )

    def test_performers_in_a_group(self):
        self.assertEqual(
            ["sonos commands bath"],
            self.names(
                self.configuration.performers_in(
                    "sound players commands for wakeup bath"
                )
            ),
        )

    def test_schedules_for_a_performer_directly_or_through_a_group(self):
        self.assertEqual(
            ["turn sonos off after 1 hours", "wake up"],
            self.names(
                self.configuration.schedules_for("sonos commands bath")
            ),
        )

    def test_schedules_a_performer_starts(self):
        self.assertEqual(
            ["turn sonos off after 1 hours"],
            self.names(
                self.configuration.schedules_started_by("sonos triggers bath")
            ),
        )


class TestChanges(unittest.TestCase):
    def load(self, files):
        directory = ConfigurationDirectory(files)
        self.addCleanup(directory.cleanup)
        return configuration.load(directory.root)

    def test_the_revision_follows_a_change(self):
        files = dict(MANIFESTS)
        files["sonos/wakeup.yaml"] = files["sonos/wakeup.yaml"].replace(
            "hour: 7", "hour: 8"
        )
        self.assertNotEqual(
            self.load(MANIFESTS).revision, self.load(files).revision
        )

    def test_the_revision_follows_an_address(self):
        files = dict(MANIFESTS)
        files["addresses.yaml"] = ADDRESSES.replace("0x0E39", "0x0E40")
        self.assertNotEqual(
            self.load(MANIFESTS).revision, self.load(files).revision
        )

    def test_the_revision_ignores_secrets_and_layout(self):
        files = dict(MANIFESTS)
        files["secrets.yaml"] = "latitude: 46.0\n"
        files["all.yaml"] = (
            textwrap.dedent(files.pop("sonos/wakeup.yaml"))
            + "---\n"
            + textwrap.dedent(files.pop("sonos/bagno.yaml"))
        )
        self.assertEqual(
            self.load(MANIFESTS).revision, self.load(files).revision
        )


class TestProblems(unittest.TestCase):
    def problems(self, files):
        directory = ConfigurationDirectory(files)
        self.addCleanup(directory.cleanup)
        return [str(p) for p in configuration.load(directory.root).problems]

    def test_a_duplicate_name(self):
        files = dict(MANIFESTS)
        files[
            "more.yaml"
        ] = """\
            kind: appliance
            name: Sonos Bagno
            type: sound.player
            collection: Sound Players
            """
        self.assertEqual(
            [
                "more.yaml:1: appliance 'Sonos Bagno' is already defined at"
                " appliances.yaml:1"
            ],
            self.problems(files),
        )

    def test_a_dangling_reference(self):
        files = dict(MANIFESTS)
        files["sonos/wakeup.yaml"] = (
            files["sonos/wakeup.yaml"]
            .replace("for groups: [sound", "for groups: [no")
            .replace("for performers: [sonos", "for performers: [no")
            .replace("performers: sonos triggers", "performers: no triggers")
        )
        self.assertEqual(
            [
                "sonos/wakeup.yaml:1: 'wake up' names group 'no players"
                " commands for wakeup bath', which isn't declared",
                "sonos/wakeup.yaml:8: schedule 'turn sonos off after 1 hours'"
                " sends to performer 'no commands bath', which doesn't exist",
                "sonos/wakeup.yaml:8: schedule 'turn sonos off after 1 hours'"
                " names 'no triggers bath', which is neither a group nor a"
                " performer",
            ],
            self.problems(files),
        )

    def test_a_performer_for_a_missing_appliance(self):
        files = dict(MANIFESTS)
        files["sonos/bagno.yaml"] = files["sonos/bagno.yaml"].replace(
            "for appliance: Sonos Bagno", "for appliance: Sonos Cucina", 1
        )
        self.assertEqual(
            [
                "sonos/bagno.yaml:4: performer 'sonos commands bath' is for"
                " appliance 'Sonos Cucina', which doesn't exist"
            ],
            self.problems(files),
        )

    def test_an_unknown_kind_and_fields(self):
        self.assertEqual(
            [
                "a.yaml:1: 'x' has kind 'switch', which isn't one of"
                " appliance, group, performer, schedule",
                "a.yaml:2: 'y' needs 'collection'",
                "a.yaml:2: 'y' has an unknown field 'colection'",
            ],
            self.problems(
                {
                    "a.yaml": """\
                        - {kind: switch, name: x}
                        - kind: appliance
                          name: y
                          type: light
                          colection: Lights
                        """
                }
            ),
        )

    def test_a_file_that_isnt_yaml(self):
        problems = self.problems({"a.yaml": "a: [b\n"})
        self.assertEqual(1, len(problems))
        self.assertTrue(problems[0].startswith("a.yaml:2: "), problems[0])

    def test_values_files_are_not_resources(self):
        self.assertEqual([], self.problems({}))

    def test_a_resource_that_isnt_a_mapping_or_has_no_name(self):
        self.assertEqual(
            [
                "a.yaml:1: not a resource: no kind and name",
                "a.yaml:2: a resource needs a name",
                "a.yaml:3: 'z' needs 'type'",
            ],
            self.problems(
                {
                    "a.yaml": """\
                        - just a string
                        - {kind: group}
                        - {kind: schedule, name: z, hour: 7}
                        """
                }
            ),
        )

    def test_a_tagged_list_is_kept(self):
        directory = ConfigurationDirectory(
            {
                "a.yaml": """\
                    kind: schedule
                    name: z
                    type: cron
                    notify events: !sequence [a, b]
                    """
            }
        )
        self.addCleanup(directory.cleanup)
        self.assertEqual(
            Tagged("sequence", ["a", "b"]),
            configuration.load(directory.root)
            .schedule("z")
            .fields["notify events"],
        )


class TestLegacyProblems(unittest.TestCase):
    APPLIANCES = """\
        !Appliances
        Sound Players:
          - !sound.player.Appliance {name: "Sonos Bagno", events: [ ]}
        """

    def problems(self, files):
        files = dict(files)
        files.setdefault("appliances.yaml", self.APPLIANCES)
        directory = ConfigurationDirectory(files)
        self.addCleanup(directory.cleanup)
        return [str(p) for p in LegacyLayout(directory.root).load().problems]

    def test_a_file_that_isnt_a_list(self):
        self.assertEqual(
            ["performer/a.yaml:1: not a list"],
            self.problems({"performer/a.yaml": "name: x\n"}),
        )

    def test_an_item_that_isnt_a_mapping_or_misses_a_field(self):
        self.assertEqual(
            [
                "performer/a.yaml:1: not a mapping",
                "performer/a.yaml:2: needs 'for appliance'",
            ],
            self.problems(
                {"performer/a.yaml": "- x\n- !Performer {name: y}\n"}
            ),
        )

    def test_appliances_and_groups_that_arent_mappings(self):
        self.assertEqual(
            [
                "appliances.yaml:1: not a mapping",
                "performers/a.yaml:1: not a mapping",
            ],
            self.problems(
                {
                    "appliances.yaml": "- Sonos Bagno\n",
                    "performers/a.yaml": "- a group\n",
                }
            ),
        )

    def test_a_schedule_for_a_trigger_that_doesnt_exist(self):
        self.assertEqual(
            [
                "scheduler/a.yaml:1: !schedule names scheduler trigger"
                " 'wake up', which doesn't exist"
            ],
            self.problems(
                {
                    "scheduler/a.yaml": """\
                        - !schedule
                          trigger: wake up
                          for performers: sonos commands bath
                        """
                }
            ),
        )

    def test_the_layout_needs_an_appliances_mapping(self):
        for appliances in (None, "", "- Sonos Bagno\n", "Lights: []\n"):
            files = {} if appliances is None else {"a.yaml": ""}
            directory = ConfigurationDirectory(files)
            self.addCleanup(directory.cleanup)
            if appliances is not None:
                (directory.root / "appliances.yaml").write_text(appliances)
            self.assertFalse(
                LegacyLayout.is_used_by(directory.root), repr(appliances)
            )
