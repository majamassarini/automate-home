# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Property events of another state."""

from typing import Iterator

from home.explain.events import text
from home.cli.flow import finding_text, sender_text
from home.explain import flow
from home.cli.checks.base import Check, Checked, Finding, Level, source_of


class AnotherStatesProperty(Check):
    """A property event a state trigger sends while the appliance is in a
    state taking that property from another event (a ``volume`` in Sleepy
    Forced On, which plays at the ``sleepy_volume``)."""

    ID = "another-states-property"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.graph is None:
            return
        seen = set()
        for sent in checked.graph.flows:
            for event in sent.events:
                for found in checked.graph.findings(sent, event):
                    if not isinstance(found, flow.AnotherStatesProperty):
                        continue
                    message = "{} sends {} to {!r}: {}".format(
                        sender_text(sent.sender),
                        text(event, sent.appliance.type),
                        sent.appliance.name,
                        finding_text(found),
                    )
                    if message not in seen:
                        seen.add(message)
                        yield self.finding(source_of(sent.sender), message)
