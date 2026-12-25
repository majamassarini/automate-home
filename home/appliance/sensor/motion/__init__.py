# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance import Appliance as Parent
from home.appliance.sensor.motion import state


class Appliance(Parent):
    """
    Follows a motion detector: Spotted or Missed.

    Default state: **Missed**.

    >>> import home
    >>> a  = home.appliance.sensor.motion.Appliance("a motion sensor", [])
    >>> str(a)
    'Appliance a motion sensor in Missed (computed from events: home.event.motion.Event.Missed) and disabled events set()'
    """

    def _init_state(self):
        return state.missed.State()
