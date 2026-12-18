# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
The output formats of ``homectl get``: ``table``, ``yaml``, ``json`` and
``names``.

A YAML document keeps the tags as the configuration writes them, so it can
be pasted back into a configuration file:

>>> from home.configuration.resource import Tagged
>>> print(yaml_documents([
...     ("performers/sonos.yaml:3", {
...         "kind": "performer",
...         "name": "sonos bagno",
...         "triggers": [Tagged("switch.Event.Off", "")],
...         "commands": [Tagged("address", "knx.bagno")],
...     }),
... ]), end="")
# performers/sonos.yaml:3
kind: performer
name: sonos bagno
triggers:
- !switch.Event.Off ''
commands:
- !address 'knx.bagno'
"""

import json
from typing import Any, List, Optional, Sequence, Tuple

import yaml

from home.configuration.configuration import _plain
from home.configuration.resource import Tagged


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data: Any) -> bool:
        return True


def _tagged(dumper: yaml.SafeDumper, value: Tagged) -> yaml.Node:
    node = dumper.represent_data(value.value)
    node.tag = "!" + value.tag
    return node


_Dumper.add_representer(Tagged, _tagged)


def table(columns: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """
    Rows under their columns' names, each column as wide as its longest
    cell.

    >>> print(table(["NAME", "TYPE"], [["luce 34", "light"], ["sonos", "sound.player"]]))
    NAME     TYPE
    luce 34  light
    sonos    sound.player
    """
    widths = [
        max([len(column)] + [len(row[number]) for row in rows])
        for number, column in enumerate(columns)
    ]
    lines = []
    for row in [list(columns)] + [list(row) for row in rows]:
        cells = [cell.ljust(width) for cell, width in zip(row, widths)]
        lines.append("  ".join(cells).rstrip())
    return "\n".join(lines)


def yaml_documents(documents: List[Tuple[Optional[str], Any]]) -> str:
    """Documents as a YAML stream, each after a comment naming its source
    (when it has one)."""
    parts = []
    for source, document in documents:
        text = yaml.dump(
            document,
            Dumper=_Dumper,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
        )
        if source:
            text = "# {}\n{}".format(source, text)
        parts.append(text)
    return "---\n".join(parts)


def json_documents(documents: List[Any]) -> str:
    """
    The documents as a JSON list. A tagged value is a one-key mapping from
    its tag.

    >>> print(json_documents([{"kind": "group", "name": "sonos",
    ...     "events": [Tagged("switch.Event.Off", "")]}]))
    [
      {
        "kind": "group",
        "name": "sonos",
        "events": [
          {
            "!switch.Event.Off": ""
          }
        ]
      }
    ]
    """
    return json.dumps(_plain(documents), indent=2, ensure_ascii=False)
