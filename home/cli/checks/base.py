# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""What every check shares: the configuration checked, and what a
check finds."""

import enum
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from home.cli import built
from home.explain import flow
from home.configuration import Configuration
from home.configuration.build import BuildError, HomeRecordingFailures
from home.configuration.resource import Performer, Schedule, Source


class Level(enum.Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    """
    Something wrong, where it is written.

    >>> print(Finding(Source("a.yaml", 3), Level.ERROR, "duplicate", "x"))
    a.yaml:3: error: x [duplicate]
    """

    source: Source
    level: Level
    check: str
    message: str

    def __str__(self) -> str:
        return "{}: {}: {} [{}]".format(
            self.source, self.level.value, self.message, self.check
        )


class Checked:
    """
    A configuration with what the checks need: its directory, and the home
    it builds, unless it can't be built.
    """

    def __init__(self, configuration: Configuration, root: Path):
        self.configuration = configuration
        self.root = root
        self.unimportable = built.import_plugins(configuration)
        self.home: Optional[HomeRecordingFailures] = None
        self.graph: Optional[flow.Graph] = None
        self.not_built: Optional[BuildError] = None
        try:
            self.home = built.build_to_check(configuration, root)
        except BuildError as error:
            self.not_built = error
        else:
            self.graph = flow.Graph(self.home)

    def reached(self, schedule: Schedule) -> List[Tuple[str, Performer]]:
        """The performers the schedule sends to, each with the group or
        performer field it is reached through."""
        found = []
        for performer in self.configuration.performers:
            for group in schedule.for_groups:
                if group in performer.in_groups:
                    found.append((group, performer))
            if performer.name in schedule.for_performers:
                found.append((performer.name, performer))
        return found


class Check:
    ID = ""
    LEVEL = Level.ERROR

    def findings(self, checked: Checked) -> Iterator[Finding]:
        raise NotImplementedError

    def finding(self, source: Source, message: str) -> Finding:
        return Finding(source, self.LEVEL, self.ID, message)


def source_of(sender: flow.Sending) -> Source:
    """Where a sender is written: its performer, or its schedule."""
    if isinstance(sender, flow.ProtocolSending):
        return sender.performer.source
    return sender.schedule.source
