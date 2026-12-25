# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices


class Event:
    """
    Base class for all events in the system.

    There are two concrete families:
    - Enum-based events (home.event.Enum subclasses): carry no numeric value,
      e.g. presence.Event.On, sleepiness.Event.Sleepy
    - Value-based events (home.appliance.event.Int/Float/Str subclasses): carry
      a numeric or string payload, e.g. brightness.Event(80), volume.Event(50)
    """

    pass
