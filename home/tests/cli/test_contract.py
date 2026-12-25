# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""homectl contract check and accept, on the example of
:mod:`home.tests.cli.test_flow`: a light, a motion sensor and a sound
player."""

import yaml

import home
from home import configuration
from home.appliance import contract
from home.configuration import lock as lock_file
from home.tests.cli import test_flow
from home.tests.cli.test_get import Command

FORCED = test_flow.FORCED


class Contract(Command):
    FILES = dict(
        test_flow.FILES,
        **{
            "attesa.yaml": """\
- kind: schedule
  name: dopo la penombra
  type: state.entering
  for performers: [comando luce bagno]
  when appliance state became: Dimmed
  notify events: [ !{forced}Off ]
""".format(
                forced=FORCED
            )
        },
    )

    def contract(self, *argv):
        return self.homectl("contract", *argv)

    def lock(self):
        return lock_file.read(self.directory.root)


class TestCheck(Contract):
    def test_nothing_is_locked_at_first(self):
        status, out, err = self.contract("check")
        self.assertEqual((1, ""), (status, err))
        self.assertEqual(
            [
                "luce bagno (light): not locked: homectl contract accept"
                " 'luce bagno'",
                "sensore bagno (sensor.motion): not locked: homectl contract"
                " accept 'sensore bagno'",
                "Sonos Bagno (sound.player): not locked: homectl contract"
                " accept 'Sonos Bagno'",
                "3 appliances: 3 not locked",
            ],
            out.splitlines()[1:],
        )

    def test_once_accepted_nothing_changed(self):
        status, out, _ = self.contract("accept", "--all")
        self.assertEqual(0, status)
        self.assertRegex(
            out,
            r"^contracts.lock.yaml: accepted 3 appliances with automate-home"
            r" \S+; nothing else was written\n$",
        )
        status, out, _ = self.contract("check")
        self.assertEqual(0, status)
        self.assertEqual("3 appliances: 3 unchanged", out.splitlines()[-1])

    def test_the_lock_file_isnt_a_resource(self):
        self.contract("accept", "--all")
        loaded = configuration.load(self.directory.root)
        self.assertEqual([], loaded.problems)
        self.assertEqual(3, len(loaded.appliances))

    def test_a_changed_contract_and_the_wiring_it_affects(self):
        self.contract("accept", "--all")
        lock = self.lock()
        old = contract.of(home.appliance.light.Appliance).to_dict()
        old["states"]["Dimmed"] = old["states"]["On"]
        old["states"]["On"] = dict(
            old["states"]["On"],
            **{
                "reacts to": old["states"]["On"]["reacts to"]
                + ["home.event.sleepiness.Event"]
            },
        )
        del old["states"]["Forced Off"]
        old["transitions"] = [
            t for t in old["transitions"] if "Forced Off" not in (t[0], t[2])
        ] + [["On", "home.event.sleepiness.Event.Asleep", "Dimmed"]]
        lock.contracts["old"] = old
        lock.entries["luce bagno"] = lock_file.Entry("light", "0.8.0", "old")
        lock_file.write(self.directory.root, lock)

        status, out, _ = self.contract("check")
        self.assertEqual(1, status)
        lines = out.splitlines()
        self.assertEqual(
            "luce bagno (light): the contract changed since automate-home"
            " 0.8.0",
            lines[1],
        )
        self.assertIn("  state added: Forced Off, nothing waits for it", lines)
        self.assertIn("  state removed: Dimmed", lines)
        self.assertIn(
            "  event type no state uses any more: home.event.sleepiness.Event",
            lines,
        )
        self.assertIn(
            "  On no longer reacts to: home.event.sleepiness.Event", lines
        )
        self.assertIn(
            "  transition removed: On --home.event.sleepiness.Event.Asleep-->"
            " Dimmed",
            lines,
        )
        self.assertEqual(
            [
                "  affected: attesa.yaml:1: schedule 'dopo la penombra' waits"
                " for state 'Dimmed'",
                "  affected: bagno.yaml:37: schedule 'svegli' sends"
                " home.event.sleepiness.Event.Awake",
            ],
            [line for line in lines if line.startswith("  affected: ")],
        )
        self.assertEqual("3 appliances: 1 changed, 2 unchanged", lines[-1])

    def test_a_new_state_with_its_own_property(self):
        self.contract("accept", "--all")
        lock = self.lock()
        old = contract.of(home.appliance.sound.player.Appliance).to_dict()
        del old["states"]["Sleepy Forced On"]
        old["transitions"] = [
            t
            for t in old["transitions"]
            if "Sleepy Forced On" not in (t[0], t[2])
        ]
        lock.contracts["old"] = old
        lock.entries["Sonos Bagno"] = lock_file.Entry(
            "sound.player", "0.8.0", "old"
        )
        lock_file.write(self.directory.root, lock)

        lines = self.contract("check")[1].splitlines()
        # the example waits for it (sonos.yaml, volume assonnato)
        self.assertIn("  state added: Sleepy Forced On", lines)
        self.assertIn(
            "  property Sleepy Forced On: volume from"
            " sound.player.event.sleepy_volume.Event, its own: does this state"
            " need its own value?",
            lines,
        )

    def test_an_appliance_gone_from_the_configuration(self):
        self.contract("accept", "--all")
        lock = self.lock()
        lock.entries["luce cantina"] = lock.entries["luce bagno"]
        lock_file.write(self.directory.root, lock)
        status, out, _ = self.contract("check")
        self.assertEqual(1, status)
        self.assertIn(
            "luce cantina (light): locked, but no longer in the configuration:"
            " homectl contract accept --all",
            out.splitlines(),
        )
        self.contract("accept", "--all")
        self.assertNotIn("luce cantina", self.lock().entries)

    def test_yaml(self):
        self.contract("accept", "Sonos Bagno")
        status, out, _ = self.contract("check", "-o", "yaml")
        data = yaml.safe_load(out)
        self.assertEqual(1, status)
        self.assertEqual(1, data["unchanged"])
        self.assertEqual(
            ["not locked", "not locked"],
            [a["status"] for a in data["appliances"]],
        )


class TestAccept(Contract):
    def test_one_appliance(self):
        status, out, _ = self.contract("accept", "luce bagno")
        self.assertEqual(0, status)
        self.assertIn("accepted 1 appliance with", out)
        self.assertEqual(["luce bagno"], list(self.lock().entries))

    def test_a_type(self):
        self.contract("accept", "--type", "sound.player")
        self.assertEqual(["Sonos Bagno"], list(self.lock().entries))

    def test_each_appliance_keeps_its_own_entry(self):
        self.contract("accept", "--all")
        lock = self.lock()
        lock.entries["luce bagno"] = lock_file.Entry("light", "0.8.0", "old")
        lock.contracts["old"] = {"states": {}, "transitions": []}
        lock_file.write(self.directory.root, lock)
        self.contract("accept", "Sonos Bagno")
        self.assertEqual("old", self.lock().entries["luce bagno"].fingerprint)

    def test_errors(self):
        for argv, error in [
            ((), "error: give APPLIANCE..., --type TYPE or --all\n"),
            (
                ("luce bagno", "--all"),
                "error: give APPLIANCE..., --type TYPE or --all\n",
            ),
            (("nobody",), "error: appliance 'nobody' not found\n"),
            (("--type", "lamp"), "error: no appliance of type 'lamp'\n"),
        ]:
            status, out, err = self.contract("accept", *argv)
            self.assertEqual((1, "", error), (status, out, err), argv)
        self.assertEqual({}, self.lock().entries)
