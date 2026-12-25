# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Asking for what homectl create and add trigger|command need, on a
terminal, and never elsewhere."""

import io
from unittest import mock

import home
from home.cli import choices, prompt
from home.configuration import Tagged
from home.tests.cli.test_enrich import Enrich
from home.tests.cli.test_messages import COMMAND, FILES, TRIGGER, Messages
from home.tests.configuration.test_build import OFF
from home.tests.configuration.test_build import Command as Built

MISSING = (
    "error: {} is needed: give it, or run homectl on a terminal to be asked"
    " for it\n"
)


class Scene(home.protocol.Command):
    """Recalls a scene."""

    @classmethod
    def make_from_yaml(cls, addresses, scene):
        return Built(addresses)

    def execute(self):
        """Not used: the tests send nothing."""

    def make_msgs_from(self, old_state, new_state):
        """Not used: the tests send nothing."""


SCENE = __name__ + ".Scene"


class Answering(object):
    """Runs homectl as on a terminal answering with the lines given."""

    def answering(self, lines, *argv):
        self.asked = io.StringIO()

        def terminal(stderr):
            return prompt.Terminal(io.StringIO(lines), self.asked)

        with mock.patch("home.cli.prompt.asker", terminal):
            return self.homectl(*argv)


class TestCreate(Answering, Enrich):
    def test_not_on_a_terminal_nothing_is_asked(self):
        status, _, err = self.homectl("create", "appliance", "luce cucina")
        self.assertEqual((1, MISSING.format("--type")), (status, err))
        status, _, err = self.homectl("create", "schedule", "sera")
        self.assertEqual((1, MISSING.format("--type")), (status, err))

    def test_an_appliance_by_name_and_number(self):
        collections = [c.value for c in choices.collections(self.loaded())]
        number = collections.index("Lights") + 1
        status, _, err = self.answering(
            "light\n{}\n".format(number), "create", "appliance", "luce cucina"
        )
        self.assertEqual((0, ""), (status, err))
        appliance = self.loaded().appliance("luce cucina")
        self.assertEqual(
            ("light", "Lights"), (appliance.type, appliance.collection)
        )
        self.assertIn(
            "the appliance's type (--type):\n", self.asked.getvalue()
        )
        self.assertIn(
            "its collection, one of these or a new one (--collection):\n",
            self.asked.getvalue(),
        )

    def test_a_new_collection(self):
        status, _, err = self.answering(
            "Kitchen\n",
            "create",
            "appliance",
            "luce cucina",
            "--type",
            "light",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            "Kitchen", self.loaded().appliance("luce cucina").collection
        )
        self.assertNotIn("(--type)", self.asked.getvalue())

    def test_a_schedule_type_by_number(self):
        types = [c.value for c in choices.schedule_types()]
        status, _, err = self.answering(
            "{}\n".format(types.index("cron") + 1),
            "create",
            "schedule",
            "sera",
            "--performer",
            "sonos commands bath",
            "--set",
            "hour=20",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual("cron", self.loaded().schedule("sera").type)

    def test_no_answer(self):
        status, _, err = self.answering(
            "", "create", "appliance", "luce cucina"
        )
        self.assertEqual((1, MISSING.format("--type")), (status, err))


class TestAddMessages(Answering, Messages):
    FILES = FILES

    def test_not_on_a_terminal_nothing_is_asked(self):
        status, _, err = self.homectl("add", "command", "comando luce bagno")
        self.assertEqual((1, MISSING.format("--message")), (status, err))
        status, _, err = self.homectl(
            "add", "command", "comando luce bagno", "--message", COMMAND
        )
        self.assertEqual((1, MISSING.format("--address")), (status, err))

    def test_a_trigger_from_its_message_on(self):
        events = [c.value for c in choices.events("light")]
        status, _, err = self.answering(
            "{}\n1\n{}\n".format(
                TRIGGER, events.index("forced.Event.Off") + 1
            ),
            "add",
            "trigger",
            "comando luce bagno",
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(
            [
                Tagged(
                    TRIGGER,
                    {
                        "addresses": [Tagged("address", "test.switch")],
                        "events": [Tagged(OFF, "")],
                    },
                )
            ],
            self.performer("comando luce bagno").triggers,
        )
        asked = self.asked.getvalue()
        self.assertIn("the plugin's trigger (--message):\n", asked)
        self.assertIn(
            "its addresses, names in addresses.yaml (--address):\n"
            "  1) test.switch  3641\n",
            asked,
        )
        self.assertIn("the events it notifies (--event):\n", asked)
        self.assertRegex(
            asked, r"\) forced\.Event\.Off +Off, Forced On, On, Forced Off\n"
        )

    def test_a_field_as_yaml(self):
        status, _, err = self.answering(
            "3\n",
            "add",
            "command",
            "comando luce bagno",
            "--message",
            SCENE,
            "--address",
            "test.switch",
        )
        self.assertEqual((0, ""), (status, err))
        _, scene = self.performer("comando luce bagno").commands
        self.assertEqual(3, scene.value["scene"])
        self.assertIn(
            "its scene, as YAML (--set 'scene=VALUE'):\n",
            self.asked.getvalue(),
        )

    def test_a_number_out_of_range_is_asked_again(self):
        status, _, err = self.answering(
            "9\n1\n",
            "add",
            "command",
            "comando luce bagno",
            "--message",
            COMMAND,
        )
        self.assertEqual((0, ""), (status, err))
        self.assertEqual(2, len(self.performer("comando luce bagno").commands))


class TestChoices(Messages):
    FILES = FILES

    def test_the_messages_of_the_plugins_used(self):
        from home.tests.configuration.test_configuration import (
            ConfigurationDirectory,
            MANIFESTS,
        )
        from home import configuration

        directory = ConfigurationDirectory(MANIFESTS)
        self.addCleanup(directory.cleanup)
        loaded = configuration.load(directory.root)
        with mock.patch(
            "home.cli.choices.built.plugins",
            return_value={"home": ["x"], "no_such_plugin": ["y"]},
        ):
            found = [c.value for c in choices.messages(loaded, "command")]
        self.assertIn(SCENE, found)
        self.assertIn(COMMAND, found)
        self.assertNotIn(TRIGGER, found)

    def test_no_addresses_file(self):
        (self.directory.root / "addresses.yaml").unlink()
        self.assertEqual([], choices.addresses(self.directory.root, COMMAND))

    def test_an_appliance_type_that_doesnt_exist(self):
        self.assertEqual([], choices.events("lamp"))
