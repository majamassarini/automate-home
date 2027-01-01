# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.scheduler.trigger.state.entering import Trigger as Parent
from home.scheduler.delivery import Action


class Trigger(Parent):
    """
    Enables ``enable events`` on the appliance as soon as it enters the
    state ``when appliance state became``: events a
    ``state.entering.disable_events`` disabled reach it again. To lift an
    echo filter a few seconds later, use
    ``state.entering.delay.enable_events``.

    Example::

        kind: schedule
        name: "accept stops again when off"
        type: state.entering.enable_events
        for performers: ["bathroom player triggers"]
        enable events:
          - !home.appliance.sound.player.event.forced.Event.Off
        when appliance state became: "Off"
    """

    ACTION = Action.ENABLE
