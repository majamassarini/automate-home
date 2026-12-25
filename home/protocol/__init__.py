# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from home.protocol import message
from home.protocol.gateway import Gateway, WrongMsg
from home.protocol.message import Description, Command, Trigger, Wait
from home.protocol import mean
