# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

import home
from home.appliance.callable import Callable


class Motion(Callable):
    def run(self, event, state):
        if home.event.motion.Event.Spotted == event:
            state = self.get_new_state(state, "spotted")
        return state
