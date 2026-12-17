# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
Build a home from a configuration directory.

:class:`home.builder.my_home.Yaml` is the home the brain runs; listeners
(the web server, the Prometheus exporter) use
:mod:`home.builder.listener`. Both read the configuration with
:mod:`home.configuration`; :mod:`home.builder.scheduler` builds each type
of scheduler trigger.
"""

from home.builder import values
from home.builder import scheduler
from home.builder import my_home
from home.builder import listener
