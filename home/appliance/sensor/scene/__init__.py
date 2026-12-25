# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.sensor.scene import state
from home.appliance import Appliance as Parent


class Appliance(Parent):
    """
    A scene button: Triggered when it is pressed, Untriggered a few seconds
    later or when the scene ends. A scene usually starts on the change from
    Untriggered to Triggered.

    Default state: **Untriggered**.

    >>> import home
    >>> s  = home.appliance.sensor.scene.Appliance("a scene", [])
    >>> old, new = s.notify(home.event.scene.Event.Triggered)
    >>> old.compute()
    'Untriggered'
    >>> new.compute()
    'Triggered'
    """

    def _init_state(self):
        return state.untriggered.State()
