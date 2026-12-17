# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

from pathlib import Path

import home.builder
import home.configuration
from home.configuration.build import Home


class Yaml(Home):
    """The home in a configuration directory, in either layout."""

    def __init__(self, yaml_dir):
        self._yaml_dir = yaml_dir
        super(Yaml, self).__init__(
            home.configuration.load(Path(yaml_dir)), Path(yaml_dir)
        )

    def dump_for_ws(self, filename):
        appliances = home.builder.appliances.Builder(self._yaml_dir).run()
        home.builder.performers.Builder(self._yaml_dir, appliances).dump(
            filename
        )
