# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Performers of one appliance with the same commands."""

from typing import Dict, Iterator, List, Tuple

from home.cli.duplication.base import Detector, Finding, short_tag
from home.configuration import Configuration
from home.configuration.resource import Performer


class IdenticalCommands(Detector):
    """
    Two or more performers of one appliance whose command lists are the
    same: they send the same messages, from different triggers or
    schedules.

    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import Performer, Role, Source, Tagged
    >>> switch = [Tagged("knx_plugin.command.dpt_switch.OnOff",
    ...     {"addresses": [Tagged("address", "knx.luce")]})]
    >>> home = Configuration({})
    >>> home.add(Performer("comando luce", "luce", [], [], switch,
    ...     Source("luce.yaml", 1), Role.MAIN))
    >>> home.add(Performer("pulsante luce", "luce", [], [], switch,
    ...     Source("luce.yaml", 7), Role.ACTION))
    >>> [found] = IdenticalCommands().findings(home)
    >>> print(found)
    luce.yaml:1: 2 performers of 'luce' send the same commands: knx_plugin.command.dpt_switch.OnOff [identical-commands]
        PERFORMER      SOURCE
        comando luce   luce.yaml:1
        pulsante luce  luce.yaml:7

    The same commands for two appliances are two devices, not a
    repetition:

    >>> home = Configuration({})
    >>> home.add(Performer("comando luce", "luce", [], [], switch,
    ...     Source("luce.yaml", 1), Role.MAIN))
    >>> home.add(Performer("comando lampada", "lampada", [], [], switch,
    ...     Source("lampada.yaml", 1), Role.MAIN))
    >>> list(IdenticalCommands().findings(home))
    []
    """

    ID = "identical-commands"

    def findings(self, configuration: Configuration) -> Iterator[Finding]:
        found: Dict[Tuple[str, str], List[Performer]] = {}
        for performer in configuration.performers:
            if performer.commands:
                key = (performer.for_appliance, repr(performer.commands))
                found.setdefault(key, []).append(performer)
        for (appliance, _), performers in found.items():
            if len(performers) < 2:
                continue
            yield self.finding(
                performers[0].source,
                "{} performers of {!r} send the same commands: {}".format(
                    len(performers),
                    appliance,
                    ", ".join(
                        short_tag(getattr(c, "tag", type(c).__name__))
                        for c in performers[0].commands
                    ),
                ),
                ["PERFORMER", "SOURCE"],
                [[p.name, str(p.source)] for p in performers],
                [appliance],
            )
