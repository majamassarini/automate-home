# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.callable import Callable


class Scene(Callable):
    def run(self, event, state):
        if home.event.scene.Event.Untriggered == event:
            state = self.get_new_state(state, "untriggered")
        return state
