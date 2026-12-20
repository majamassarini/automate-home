# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What the prompts offer (:mod:`home.cli.prompt`): what automate-home, the
plugins and the configuration have, never a list kept by hand.
"""

import enum
import importlib
import sys
from pathlib import Path
from typing import Any, Dict, List

import yaml

import home
from home.builder.scheduler.trigger import registry as trigger_registry
from home.builder.values import ADDRESSES_FILE_NAME
from home.cli import built, explain, kinds
from home.cli.describe.common import contract_of
from home.cli.prompt import Choice
from home.configuration import Configuration
from home.configuration.build import _attribute


def appliance_types() -> List[Choice]:
    """
    Every appliance type, with what it is.

    >>> [c for c in appliance_types() if c.value == "sound.player"][0].note
    "A music player that follows the household's sleep."
    """
    types = kinds.Types()
    return [
        Choice(types.name(item), types.row(item)[1])
        for item in types.items(kinds.Filters())
    ]


def collections(configuration: Configuration) -> List[Choice]:
    """The collections the configuration's appliances are in."""
    return [
        Choice(name)
        for name in sorted({a.collection for a in configuration.appliances})
    ]


def schedule_types() -> List[Choice]:
    """
    Every scheduler trigger type, as a schedule's ``type`` names it.

    >>> names = [c.value for c in schedule_types()]
    >>> "cron" in names, "protocol.mean.GreaterThan" in names
    (True, True)
    """
    names = (
        tag[: -len(".Trigger")] if tag.endswith(".Trigger") else tag
        for tag in trigger_registry
    )
    return [Choice(name) for name in sorted(set(names))]


def messages(configuration: Configuration, kind: str) -> List[Choice]:
    """
    The protocol triggers or commands (``kind``) of the plugins the
    configuration uses, with what each is; a plugin that can't be imported
    offers none.
    """
    found = []
    for plugin in sorted(built.plugins(configuration)):
        try:
            importlib.import_module(plugin)
        except Exception:  # a plugin can fail in many ways
            continue
        for name in sorted(home.protocol.message.registry):
            if not name.startswith(plugin + "."):
                continue
            message = _attribute(sys.modules, name)
            if explain.kind(message) == kind:
                found.append(Choice(name, explain.summary(message)))
    return found


def addresses(root: Path, message: str) -> List[Choice]:
    """
    The names in addresses.yaml, those of the message's protocol first
    (``knx.`` for ``knx_plugin``), the values as notes.

    >>> import tempfile
    >>> root = Path(tempfile.mkdtemp())
    >>> _ = (root / "addresses.yaml").write_text(
    ...     "knx:\\n  luce: 0x0E39\\nsonos:\\n  bagno: 192.168.1.4\\n")
    >>> addresses(root, "soco_plugin.command.Play")
    [Choice(value='knx.luce', note='3641'), Choice(value='sonos.bagno', note='192.168.1.4')]
    >>> [c.value for c in addresses(root, "knx_plugin.trigger.dpt_switch.On")]
    ['knx.luce', 'sonos.bagno']
    """
    path = root / ADDRESSES_FILE_NAME
    if not path.exists():
        return []
    written = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    found = [Choice(name, str(value)) for name, value in _leaves(written, "")]
    protocol = message.split(".")[0].replace("_plugin", "") + "."
    return sorted(
        found, key=lambda c: (not c.value.startswith(protocol), c.value)
    )


def _leaves(mapping: Dict[str, Any], prefix: str) -> List[Any]:
    found = []
    for key, value in mapping.items():
        if isinstance(value, dict):
            found += _leaves(value, prefix + str(key) + ".")
        else:
            found.append((prefix + str(key), value))
    return found


def events(appliance_type: str) -> List[Choice]:
    """
    The events of the appliance's type that a protocol trigger notifies:
    the members of every event type some state reacts to, with the states
    reacting to it. Events with a value (a volume, a brightness) aren't
    here: protocol triggers don't send them.

    >>> found = {c.value: c.note for c in events("curtain.outdoor")}
    >>> found["forced.Event.Opened"]
    'Opened, Closed, Forced Closed, Forced Opened'
    >>> "presence.Event.On" in found
    False
    """
    found_contract = contract_of(appliance_type)
    if found_contract is None:
        return []
    states: Dict[str, List[str]] = {}
    for state in found_contract.states.values():
        for name in state.reacts_to:
            states.setdefault(name, []).append(state.name)
    choices = []
    for name, reacting in states.items():
        try:
            event_type = _attribute(sys.modules, name)
        except (AttributeError, KeyError):
            continue
        if not isinstance(event_type, enum.EnumMeta):
            continue
        short = _short(name, appliance_type)
        for member in event_type:  # type: ignore[var-annotated]
            choices.append(
                Choice("{}.{}".format(short, member.name), ", ".join(reacting))
            )
    return choices


def _short(name: str, appliance_type: str) -> str:
    """
    An event type's name as ``--event`` takes it for the appliance.

    >>> _short("home.appliance.light.event.forced.Event", "light.zone")
    'forced.Event'
    >>> _short("home.event.presence.Event", "light.zone")
    'presence.Event'
    """
    parts = appliance_type.split(".")
    for n in range(len(parts), 0, -1):
        prefix = "home.appliance.{}.event.".format(".".join(parts[:n]))
        if name.startswith(prefix):
            return name[len(prefix) :]
    if name.startswith("home.event."):
        return name[len("home.event.") :]
    return name
