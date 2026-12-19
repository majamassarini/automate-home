# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""homectl apply, on the resources example of
:mod:`home.tests.configuration.test_configuration`."""

import io
import textwrap
from unittest import mock

from home import configuration
from home.tests.cli.test_get import Command
from home.tests.configuration.test_configuration import LEGACY, MANIFESTS

COMMENTED = dict(
    MANIFESTS,
    **{
        "appliances.yaml": """\
            # every appliance
            - kind: appliance
              name: Sonos Bagno
              type: sound.player
              collection: Sound Players  # as in the web UI
            # the bathroom light
            - kind: appliance
              name: luce bagno
              type: light
              collection: Lights
              # off when the home starts
              events: [ !switch.Event.Off ]
              events_disabled: [ !presence.Event.On ]
            """,
    },
)


class Apply(Command):
    FILES = COMMENTED

    def apply(self, given, *argv):
        path = self.directory.root.parent / "given.yaml"
        path.write_text(textwrap.dedent(given), encoding="utf-8")
        self.addCleanup(path.unlink)
        return self.homectl("apply", "-f", str(path), *argv)

    def read(self, name):
        return (self.directory.root / name).read_text(encoding="utf-8")


class TestChange(Apply):
    def test_only_the_changed_field_is_rewritten(self):
        before = self.read("appliances.yaml")
        status, out, err = self.apply(
            """\
            kind: appliance
            name: luce bagno
            type: light
            collection: Bathroom
            events: [ !switch.Event.Off ]
            events_disabled: [ !presence.Event.On ]
            """
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            before.replace("collection: Lights", "collection: Bathroom"),
            self.read("appliances.yaml"),
        )
        self.assertRegex(
            out,
            r"^source: wrote appliances.yaml \(1 changed\)\n"
            r"source: revision [0-9a-f]{12} -> [0-9a-f]{12}\n$",
        )

    def test_a_field_left_out_goes_with_its_comments(self):
        self.apply(
            """\
            kind: appliance
            name: luce bagno
            type: light
            collection: Lights
            events_disabled: [ !presence.Event.On ]
            """
        )
        text = self.read("appliances.yaml")
        self.assertNotIn("off when the home starts", text)
        self.assertNotIn("!switch.Event.Off", text)
        self.assertIn("# the bathroom light\n", text)

    def test_a_new_field_keeps_its_text(self):
        self.apply(
            """\
            kind: appliance
            name: Sonos Bagno
            type: sound.player
            collection: Sound Players
            events:   # the bathroom is loud
              - !sound.player.event.volume.Event { value: 15 }
            """
        )
        self.assertIn(
            "  collection: Sound Players  # as in the web UI\n"
            "  events:   # the bathroom is loud\n"
            "    - !sound.player.event.volume.Event { value: 15 }\n"
            "# the bathroom light\n",
            self.read("appliances.yaml"),
        )

    def test_the_same_resource_changes_nothing(self):
        before = self.read("appliances.yaml")
        status, out, _ = self.apply(
            """\
            kind: appliance
            name: Sonos Bagno
            type: sound.player
            collection: Sound Players
            events: []
            """
        )
        self.assertEqual((0, "source: nothing to change\n"), (status, out))
        self.assertEqual(before, self.read("appliances.yaml"))

    def test_dry_run_writes_nothing(self):
        before = self.read("appliances.yaml")
        status, out, _ = self.apply(
            """\
            kind: appliance
            name: luce bagno
            type: light
            collection: Bathroom
            events: [ !switch.Event.Off ]
            events_disabled: [ !presence.Event.On ]
            """,
            "--dry-run",
        )
        self.assertEqual(0, status)
        self.assertIn("-  collection: Lights\n+  collection: Bathroom\n", out)
        self.assertTrue(
            out.endswith("source: would write appliances.yaml (1 changed)\n")
        )
        self.assertEqual(before, self.read("appliances.yaml"))


class TestPlacement(Apply):
    def test_a_performer_goes_to_its_appliance(self):
        self.apply(
            """\
            - kind: performer
              name: pulsante luce bagno
              for appliance: luce bagno
              triggers: []
              commands: []
            """
        )
        self.assertTrue(
            self.read("appliances.yaml").endswith(
                "\n- kind: performer\n"
                "  name: pulsante luce bagno\n"
                "  for appliance: luce bagno\n"
                "  triggers: []\n"
                "  commands: []\n"
            )
        )

    def test_a_schedule_goes_to_its_group(self):
        # the group is declared in sonos/bagno.yaml, whose last document is
        # a list: the schedule joins it
        status, _, err = self.apply(
            """\
            kind: schedule
            name: sera
            type: cron
            for groups: [sound players commands for wakeup bath]
            hour: 20
            notify events: [ !sound.player.Event.FadeIn ]
            """
        )
        self.assertEqual((0, ""), (status, err))
        self.assertTrue(
            self.read("sonos/bagno.yaml").endswith(
                "  commands: []\n"
                "\n"
                "- kind: schedule\n"
                "  name: sera\n"
                "  type: cron\n"
                "  for groups: [sound players commands for wakeup bath]\n"
                "  hour: 20\n"
                "  notify events: [ !sound.player.Event.FadeIn ]\n"
            )
        )
        self.assertEqual([], configuration.load(self.directory.root).problems)

    def test_a_document_that_isnt_a_list_gets_a_new_one(self):
        path = self.directory.root / "gruppi.yaml"
        path.write_text("kind: group\nname: luci\n", encoding="utf-8")
        status, _, err = self.apply(
            "kind: group\nname: luci forti\n", "--into", "gruppi.yaml"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            "kind: group\nname: luci\n---\n- kind: group\n  name: luci forti\n",
            self.read("gruppi.yaml"),
        )

    def test_an_appliance_goes_to_its_collection(self):
        self.apply(
            """\
            kind: appliance
            name: luce cucina
            type: light
            collection: Lights
            """
        )
        self.assertEqual(
            "---\n"
            "- kind: appliance\n"
            "  name: luce cucina\n"
            "  type: light\n"
            "  collection: Lights\n",
            self.read("appliances/Lights/luce cucina.yaml"),
        )

    def test_into(self):
        status, out, _ = self.apply(
            """\
            kind: group
            name: luci
            """,
            "--into",
            "gruppi.yaml",
        )
        self.assertEqual(0, status)
        self.assertEqual(
            "---\n- kind: group\n  name: luci\n", self.read("gruppi.yaml")
        )
        self.assertTrue(
            out.startswith("source: wrote gruppi.yaml (1 added)\n")
        )

    def test_an_existing_resource_stays_where_it_is(self):
        self.apply(
            """\
            kind: appliance
            name: luce bagno
            type: light
            collection: Bathroom
            """,
            "--into",
            "gruppi.yaml",
        )
        self.assertFalse((self.directory.root / "gruppi.yaml").exists())
        self.assertIn("collection: Bathroom", self.read("appliances.yaml"))

    def test_standard_input(self):
        given = "kind: group\nname: luci\n"
        with mock.patch("sys.stdin", io.StringIO(given)):
            status, out, _ = self.homectl("apply", "-f", "-")
        self.assertEqual(0, status)
        self.assertEqual(
            "---\n- kind: group\n  name: luci\n", self.read("shared/luci.yaml")
        )


class TestRefused(Apply):
    def test_nothing_is_written_when_it_adds_an_error(self):
        before = self.read("appliances.yaml")
        status, out, err = self.apply(
            """\
            - kind: appliance
              name: luce bagno
              type: light
              collection: Bathroom
            - kind: performer
              name: pulsante cantina
              for appliance: luce cantina
              triggers: []
              commands: []
            """
        )
        self.assertEqual((1, ""), (status, out))
        self.assertIn(
            "error: the change adds 1 error, nothing was written:\n", err
        )
        self.assertIn("'luce cantina'", err)
        self.assertEqual(before, self.read("appliances.yaml"))
        self.assertFalse((self.directory.root / "shared").exists())

    def test_a_resource_given_twice(self):
        status, _, err = self.apply(
            """\
            - {kind: group, name: luci}
            - {kind: group, name: luci}
            """
        )
        self.assertEqual(
            (1, "error: group 'luci' is given twice\n"), (status, err)
        )

    def test_not_a_resource(self):
        status, _, err = self.apply("- {name: luci}\n")
        self.assertEqual(1, status)
        self.assertIn("a resource needs a kind", err)


class TestLegacy(Apply):
    FILES = LEGACY

    def test_the_legacy_layout_is_refused(self):
        status, _, err = self.apply("kind: group\nname: luci\n")
        self.assertEqual(1, status)
        self.assertIn("is in the legacy layout", err)
