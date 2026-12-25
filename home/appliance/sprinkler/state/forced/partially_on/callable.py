# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.sprinkler.state.forced.on import callable as forced_on


class SunPhase(forced_on.SunPhase):
    pass


class Forced(forced_on.Forced):
    pass
