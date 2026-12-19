# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""Performers of one appliance with the same commands."""

from typing import Dict, Iterator, List, Tuple

from home.cli.duplication.base import Detector, Finding, short_tag
from home.configuration import Configuration
from home.configuration.resource import Performer


class IdenticalCommands(Detector):
    """Two or more performers of one appliance whose command lists are the
    same: they send the same messages, from different triggers or
    schedules."""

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
