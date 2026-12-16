# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
The resources of a configuration directory, read as data: what they are,
where they are written and how they refer to each other::

    configuration = home.configuration.load(Path("my-home"))
    configuration.problems  # duplicates, dangling references
    configuration.performers_of("Sonos Bagno")
    configuration.revision  # equal for the same configuration

Reading needs no plugin and creates no device object: tagged values stay
:class:`Tagged`. Building appliances and performers is the builders' job.
"""

from home.configuration.resource import (  # noqa: F401
    Appliance,
    Group,
    Performer,
    Schedule,
    Source,
    Tagged,
)
from home.configuration.configuration import (  # noqa: F401
    Configuration,
    Problem,
)
from home.configuration.loader import (  # noqa: F401
    LegacyLayout,
    Manifests,
    load,
)
