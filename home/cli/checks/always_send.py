# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""Commands sent on every web UI change."""

from typing import Any, Iterator, List

from home.cli.checks.base import Check, Checked, Finding
from home.cli.checks.base import Level
from home.configuration.resource import Role


class AlwaysSendingCommand(Check):
    """A main performer, or one without a role and without triggers, with
    a command that sends even when the state doesn't change: it runs, and
    sends, on every change of its appliance, the web UI's too (homino#91).
    Input and action performers don't run on the appliance's changes."""

    ID = "always-send"
    LEVEL = Level.WARNING

    def findings(self, checked: Checked) -> Iterator[Finding]:
        if checked.home is None:
            return
        for performer in checked.home.performers:
            written = checked.configuration.performer(performer.name)
            if written is None or written.triggers:
                continue
            if written.role in (Role.INPUT, Role.ACTION):
                continue
            state = performer.appliance.state
            for command, tag in zip(
                performer.commands, _tags(written.commands)
            ):
                if _sends_on_no_change(command, state):
                    yield self.finding(
                        written.source,
                        "performer {!r} has no triggers, and its command {}"
                        " sends even when the state doesn't change: it is"
                        " sent on every web UI change of {!r}".format(
                            performer.name,
                            tag,
                            written.for_appliance,
                        ),
                    )


def _tags(written: List[Any]) -> List[str]:
    """The tags of commands as written, in their order."""
    return [getattr(item, "tag", type(item).__name__) for item in written]


def _sends_on_no_change(command: Any, state: Any) -> bool:
    try:
        return bool(command.make_msgs_from(state, state))
    except Exception:  # a plugin's command can fail in many ways
        return False
