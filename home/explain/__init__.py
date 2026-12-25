# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
What the configuration makes the home do, as data: for ``homectl`` to say
in English and for the web UI to show with its translations.

- :mod:`home.explain.contracts`: what an appliance type does with events,
  by name;
- :mod:`home.explain.events`: events by name, shortened for the type
  receiving them;
- :mod:`home.explain.appliance`: an appliance, state by state, with who
  sends what;
- :mod:`home.explain.flow`: who sends which event to whom, when, and what
  is wrong with it.

Nothing here is in words: :mod:`home.cli` renders it.
"""
