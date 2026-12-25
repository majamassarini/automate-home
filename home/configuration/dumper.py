# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
A resource as YAML text, with its tags as the configuration writes them,
so it can be pasted back into a configuration file.

>>> from home.configuration.resource import Tagged
>>> print(dump({"kind": "group", "name": "luci",
...             "events": [Tagged("switch.Event.Off", "")]}), end="")
kind: group
name: luci
events:
  - !switch.Event.Off
"""

from typing import Any

import yaml

from home.configuration.resource import Tagged


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data: Any) -> bool:
        return True

    def increase_indent(
        self, flow: bool = False, indentless: bool = False
    ) -> None:
        """A block list indented under its field, as the configuration
        writes it."""
        return super().increase_indent(flow, False)

    def choose_scalar_style(self) -> str:
        """
        A tagged scalar plain where YAML allows it, as the configuration
        writes it: ``!address knx.luce``, and an event alone at the end of
        its line, ``- !home.event.presence.Event.On``. Its tag says what
        it is, so it needn't be quoted to stay a string. PyYAML quotes
        every value with a tag of its own.
        """
        event: Any = self.event
        if (
            not event.style
            and event.tag
            and event.tag.startswith("!")
            and not self.simple_key_context
        ):
            if self.analysis is None:
                self.analysis = self.analyze_scalar(event.value)
            if self.analysis.empty:
                if not self.flow_level:
                    return ""
            elif (
                self.analysis.allow_flow_plain
                if self.flow_level
                else self.analysis.allow_block_plain
            ):
                return ""
        return super().choose_scalar_style()


def _tagged(dumper: yaml.SafeDumper, value: Tagged) -> yaml.Node:
    node = dumper.represent_data(value.value)
    node.tag = "!" + value.tag
    return node


_Dumper.add_representer(Tagged, _tagged)


def dump(document: Any) -> str:
    """The document as YAML, its fields in their order."""
    return yaml.dump(
        document,
        Dumper=_Dumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    )
