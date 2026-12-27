# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.scheduler.trigger.state.entering import Trigger as Parent


class Trigger(Parent):
    """
    Enables ``enable events`` on the appliance as soon as it enters the state
    ``when appliance state became``.

    Example::

        kind: schedule
        name: "accept stops again when off"
        type: state.entering.enable_events
        for performers: ["bathroom player triggers"]
        enable events:
          - !home.appliance.sound.player.event.forced.Event.Off
        when appliance state became: "Off"
    """
