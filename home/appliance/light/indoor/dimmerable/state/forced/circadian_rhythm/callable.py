# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.appliance.light.indoor.dimmerable.state.forced.on import callable


class Presence(callable.Presence):
    pass


class Brightness(callable.Brightness):
    pass


class Forced(callable.Forced):
    pass
