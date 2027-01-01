# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl create, add|remove performer and the list commands (join,
leave, publish, unpublish, target, untarget)."""

from home import configuration
from home.tests.cli.test_apply import COMMENTED
from home.tests.cli.test_get import Command


class Enrich(Command):
    FILES = COMMENTED

    def read(self, name):
        return (self.directory.root / name).read_text(encoding="utf-8")

    def loaded(self):
        return configuration.load(self.directory.root)


class TestCreate(Enrich):
    def test_an_appliance_goes_to_its_collection(self):
        status, out, err = self.homectl(
            "create",
            "appliance",
            "luce cucina",
            "--type",
            "light",
            "--collection",
            "Lights",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            "---\n- kind: appliance\n  name: luce cucina\n  type: light\n"
            "  collection: Lights\n",
            self.read("appliances/Lights/luce cucina.yaml"),
        )
        self.assertTrue(
            out.startswith(
                "source: wrote appliances/Lights/luce cucina.yaml (1 added)\n"
            )
        )

    def test_a_group_with_its_description(self):
        self.homectl(
            "create",
            "group",
            "luci",
            "--description",
            "every light",
            "--into",
            "gruppi.yaml",
        )
        self.assertEqual(
            "---\n- kind: group\n  name: luci\n  description: every light\n",
            self.read("gruppi.yaml"),
        )

    def test_a_schedule_goes_next_to_its_group(self):
        status, _, err = self.homectl(
            "create",
            "schedule",
            "sera",
            "--type",
            "cron",
            "--group",
            "sound players commands for wakeup bath",
            "--set",
            "hour=20",
            "--set",
            "notify events=[ !sound.player.Event.FadeIn ]",
        )
        self.assertEqual((0, ""), (status, err))
        schedule = self.loaded().schedule("sera")
        self.assertEqual("sonos/bagno.yaml", schedule.source.path)
        self.assertEqual(20, schedule.fields["hour"])
        self.assertEqual(
            ["sound players commands for wakeup bath"], schedule.for_groups
        )

    def test_a_state_named_off_stays_a_name(self):
        status, _, err = self.homectl(
            "create",
            "schedule",
            "dopo lo spegnimento",
            "--type",
            "state.entering.delay",
            "--group",
            "sound players commands for wakeup bath",
            "--set",
            "when appliance state became=Off",
            "--set",
            "and timeout expires=90",
            "--set",
            "notify events=- !home.event.elapsed.Event.On",
        )
        self.assertEqual((0, ""), (status, err))
        fields = self.loaded().schedule("dopo lo spegnimento").fields
        self.assertEqual("Off", fields["when appliance state became"])
        self.assertIn(
            "when appliance state became: 'Off'", self.read("sonos/bagno.yaml")
        )

    def test_a_name_taken_is_refused(self):
        status, _, err = self.homectl(
            "create", "group", "sound players commands for wakeup bath"
        )
        self.assertEqual(1, status)
        self.assertIn("exists: homectl edit or homectl apply change it", err)

    def test_a_setting_that_isnt_field_value(self):
        status, _, err = self.homectl(
            "create", "schedule", "sera", "--type", "cron", "--set", "hour"
        )
        self.assertEqual(
            (1, "error: 'hour' isn't FIELD=VALUE\n"), (status, err)
        )

    def test_events_against_a_bracket_say_how_to_write_them(self):
        status, _, err = self.homectl(
            "create",
            "schedule",
            "sera",
            "--type",
            "cron",
            "--set",
            "notify events=[!sound.player.Event.FadeIn]",
        )
        self.assertEqual(1, status)
        self.assertIn("--set 'notify events=…': the value isn't YAML", err)
        self.assertIn("'- !switch.Event.Off'", err)
        self.assertNotIn("Traceback", err)

    def test_an_unknown_type_writes_nothing(self):
        status, _, err = self.homectl(
            "create",
            "appliance",
            "radio",
            "--type",
            "radio",
            "--collection",
            "Sound",
        )
        self.assertEqual(1, status)
        self.assertIn("[appliance-type]", err)
        self.assertFalse((self.directory.root / "appliances").exists())


class TestPerformer(Enrich):
    def test_add_goes_to_the_appliances_file(self):
        status, _, err = self.homectl(
            "add",
            "performer",
            "luce bagno",
            "pulsante luce bagno",
            "--role",
            "input",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertTrue(
            self.read("appliances.yaml").endswith(
                "\n- kind: performer\n"
                "  name: pulsante luce bagno\n"
                "  role: input\n"
                "  for appliance: luce bagno\n"
                "  triggers: []\n"
                "  commands: []\n"
            )
        )

    def test_add_needs_the_appliance(self):
        status, _, err = self.homectl(
            "add", "performer", "radio", "x", "--role", "main"
        )
        self.assertEqual(
            (1, "error: appliance 'radio' not found\n"), (status, err)
        )

    def test_remove_deletes_it(self):
        self.homectl(
            "add", "performer", "luce bagno", "pulsante", "--role", "input"
        )
        status, _, err = self.homectl(
            "remove", "performer", "luce bagno", "pulsante"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertIsNone(self.loaded().performer("pulsante"))

    def test_remove_only_the_appliances_own(self):
        status, _, err = self.homectl(
            "remove", "performer", "luce bagno", "sonos commands bath"
        )
        self.assertEqual(
            (
                1,
                "error: appliance 'luce bagno' has no performer 'sonos"
                " commands bath'\n",
            ),
            (status, err),
        )

    def test_remove_refuses_what_is_referred_to(self):
        status, _, err = self.homectl(
            "remove", "performer", "Sonos Bagno", "sonos triggers bath"
        )
        self.assertEqual(1, status)
        self.assertIn("is referred to, nothing was deleted", err)


class TestLists(Enrich):
    def test_join_adds_the_field(self):
        self.homectl("create", "group", "luci", "--into", "gruppi.yaml")
        status, out, err = self.homectl("join", "sonos triggers bath", "luci")
        self.assertEqual((0, ""), (status, err))
        self.assertIn(
            "  commands: []\n  in groups: [luci]\n",
            self.read("sonos/bagno.yaml"),
        )
        self.assertTrue(
            out.startswith("source: wrote sonos/bagno.yaml (1 changed)\n")
        )

    def test_join_a_flow_list(self):
        self.homectl("create", "group", "luci", "--into", "gruppi.yaml")
        self.homectl("join", "sonos commands bath", "luci")
        self.assertIn(
            "  in groups: [sound players commands for wakeup bath, luci]\n",
            self.read("sonos/bagno.yaml"),
        )

    def test_join_twice_changes_nothing(self):
        status, out, _ = self.homectl(
            "join",
            "sonos commands bath",
            "sound players commands for wakeup bath",
        )
        self.assertEqual((0, "source: nothing to change\n"), (status, out))

    def test_join_needs_the_group(self):
        status, _, err = self.homectl("join", "sonos commands bath", "luci")
        self.assertEqual((1, "error: group 'luci' not found\n"), (status, err))

    def test_leave_the_last_group_takes_the_field_out(self):
        status, _, err = self.homectl(
            "leave",
            "sonos commands bath",
            "sound players commands for wakeup bath",
        )
        self.assertEqual(0, status)
        self.assertIn("has no performers [empty-group]", err)
        self.assertEqual(
            [], self.loaded().performer("sonos commands bath").in_groups
        )
        self.assertNotIn("in groups", self.read("sonos/bagno.yaml"))

    def test_leave_a_group_its_not_in(self):
        status, _, err = self.homectl("leave", "sonos triggers bath", "luci")
        self.assertEqual(
            (
                1,
                "error: 'luci' isn't in the 'in groups' of performer"
                " 'sonos triggers bath'\n",
            ),
            (status, err),
        )

    def test_publish_and_target(self):
        self.homectl("create", "group", "luci", "--into", "gruppi.yaml")
        self.homectl("publish", "wake up", "luci")
        self.homectl("target", "wake up", "sonos triggers bath")
        schedule = self.loaded().schedule("wake up")
        self.assertEqual(
            ["sound players commands for wakeup bath", "luci"],
            schedule.for_groups,
        )
        self.assertEqual(["sonos triggers bath"], schedule.for_performers)

    def test_unpublish_the_last_target_warns(self):
        status, _, err = self.homectl(
            "unpublish", "wake up", "sound players commands for wakeup bath"
        )
        self.assertEqual(0, status)
        self.assertIn("warning: schedule 'wake up' sends to nobody now\n", err)
        self.assertEqual([], self.loaded().schedule("wake up").for_groups)

    def test_untarget_keeps_the_other_targets(self):
        self.homectl("target", "wake up", "sonos triggers bath")
        status, _, err = self.homectl(
            "untarget", "wake up", "sonos triggers bath"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual([], self.loaded().schedule("wake up").for_performers)

    def test_dry_run_writes_nothing(self):
        before = self.read("sonos/wakeup.yaml")
        status, out, _ = self.homectl(
            "target", "wake up", "sonos triggers bath", "--dry-run"
        )
        self.assertEqual(0, status)
        self.assertIn("+  for performers: [sonos triggers bath]\n", out)
        self.assertEqual(before, self.read("sonos/wakeup.yaml"))


class TestErrors(Enrich):
    """What each command does when it can't do what it's asked."""

    def without_configuration(self, *argv):
        missing = str(self.directory.root / "missing")
        return self.homectl("--config", missing, *argv, config=False)

    def test_a_missing_configuration(self):
        for argv in (
            ("create", "group", "luci"),
            ("add", "performer", "luce bagno", "x", "--role", "action"),
            ("remove", "performer", "luce bagno", "x"),
            ("join", "x", "luci"),
        ):
            status, _, err = self.without_configuration(*argv)
            self.assertEqual(1, status, argv)
            self.assertTrue(err.startswith("error: "), (argv, err))

    def test_a_file_that_isnt_yaml(self):
        (self.directory.root / "broken.yaml").write_text("a: [\n")
        self.homectl("create", "group", "luci", "--into", "gruppi.yaml")
        for argv in (
            ("create", "group", "altre luci"),
            ("add", "performer", "luce bagno", "x", "--role", "action"),
            (
                "join",
                "sonos commands bath",
                "sound players commands for wakeup bath x",
            ),
            ("target", "wake up", "sonos triggers bath"),
        ):
            status, _, err = self.homectl(*argv)
            self.assertEqual(1, status, argv)
            self.assertIn("error: ", err, argv)
        self.assertNotIn("broken", self.read("sonos/wakeup.yaml"))

    def test_a_performer_that_exists(self):
        status, _, err = self.homectl(
            "add",
            "performer",
            "Sonos Bagno",
            "sonos commands bath",
            "--role",
            "main",
        )
        self.assertEqual(
            (1, "error: performer 'sonos commands bath' exists\n"),
            (status, err),
        )

    def test_a_list_of_a_resource_that_doesnt_exist(self):
        status, _, err = self.homectl("publish", "sera", "luci")
        self.assertEqual(
            (1, "error: schedule 'sera' not found\n"), (status, err)
        )

    def test_into_outside_the_configuration(self):
        outside = str(self.directory.root.parent / "elsewhere.yaml")
        status, _, err = self.homectl(
            "create", "group", "luci", "--into", outside
        )
        self.assertEqual(1, status)
        self.assertIn("error: --into {} isn't in ".format(outside), err)

    def test_into_a_file_that_isnt_a_resource_file(self):
        for into in ("notes.txt", "addresses.yaml"):
            status, _, err = self.homectl(
                "create", "group", "luci", "--into", into
            )
            self.assertEqual(
                (1, "error: --into needs a resource file: *.yaml\n"),
                (status, err),
            )

    def test_into_inside_the_configuration_as_an_absolute_path(self):
        inside = str(self.directory.root / "gruppi.yaml")
        status, _, err = self.homectl(
            "create", "group", "luci", "--into", inside
        )
        self.assertEqual(0, status)
        self.assertIn("[unused-group]", err)
        self.assertIn("name: luci", self.read("gruppi.yaml"))


class TestBlockLists(Enrich):
    FILES = dict(
        COMMENTED,
        **{"sonos/wakeup.yaml": """\
                - kind: schedule
                  name: wake up
                  type: cron
                  for performers:
                    - sonos commands bath   # the player
                  hour: 7
                """},
    )

    def test_a_block_list_gets_a_line_like_its_last(self):
        status, _, err = self.homectl(
            "target", "wake up", "sonos triggers bath"
        )
        self.assertEqual((0, ""), (status, err))
        self.assertIn(
            "  for performers:\n"
            "    - sonos commands bath   # the player\n"
            "    - sonos triggers bath\n"
            "  hour: 7\n",
            self.read("sonos/wakeup.yaml"),
        )

    def test_a_schedule_created_with_performers(self):
        status, _, err = self.homectl(
            "create",
            "schedule",
            "sera",
            "--type",
            "cron",
            "--performer",
            "sonos commands bath",
            "--set",
            "hour=20",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            ["sonos commands bath"],
            self.loaded().schedule("sera").for_performers,
        )
