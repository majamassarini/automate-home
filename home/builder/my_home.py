# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from pathlib import Path

import home.configuration
from home.configuration.build import Home


class Yaml(Home):
    """The home in a configuration directory."""

    def __init__(self, yaml_dir):
        self._yaml_dir = yaml_dir
        super(Yaml, self).__init__(
            home.configuration.load(Path(yaml_dir)), Path(yaml_dir)
        )
