# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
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
- !switch.Event.Off ''
"""

from typing import Any, Dict

import yaml

from home.configuration.resource import Tagged


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data: Any) -> bool:
        return True


def _tagged(dumper: yaml.SafeDumper, value: Tagged) -> yaml.Node:
    node = dumper.represent_data(value.value)
    node.tag = "!" + value.tag
    return node


_Dumper.add_representer(Tagged, _tagged)


def dump(document: Dict[str, Any]) -> str:
    """The document as YAML, its fields in their order."""
    return yaml.dump(
        document,
        Dumper=_Dumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    )
