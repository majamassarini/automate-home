# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.scheduler.trigger.state.entering import Trigger as Parent
from home.scheduler.delivery import Action


class Trigger(Parent):
    """
    Disables ``disable events`` on the appliance when it enters the state
    ``when appliance state became``: the appliance ignores them until they are
    enabled again, usually by a ``state.entering.delay.enable_events``.

    Together they filter echoes. When a Sonos player is told to play, it
    answers with a *stop* that arrives as ``forced.Event.Off`` and would take
    the player straight back out of the state it has just entered. Disabling
    ``forced.Event.Off`` on entering the state, and enabling it 8 seconds
    later, ignores the echo and still lets a real *stop* through afterwards.

    Example::

        kind: schedule
        name: "ignore the stop echo on fading in"
        type: state.entering.disable_events
        for performers: ["bathroom player triggers"]
        disable events:
          - !home.appliance.sound.player.event.forced.Event.Off
        when appliance state became: "Fade In"
    """

    ACTION = Action.DISABLE
