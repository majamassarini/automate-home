# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.scheduler.trigger.state.entering import Trigger as Parent


class Trigger(Parent):
    """
    Meant to enable ``enable events`` on the appliance as soon as it enters
    the state ``when appliance state became``; today it **notifies** them
    instead (majamassarini/homino#174). To lift an echo filter, use
    ``state.entering.delay.enable_events``, which enables them.

    Example::

        kind: schedule
        name: "accept stops again when off"
        type: state.entering.enable_events
        for performers: ["bathroom player triggers"]
        enable events:
          - !home.appliance.sound.player.event.forced.Event.Off
        when appliance state became: "Off"
    """
