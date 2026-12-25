# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The resources of a configuration directory, read as data: what they are,
where they are written and how they refer to each other.

Reading needs no plugin and creates no device object: tagged values stay
:class:`Tagged`. Building appliances and performers is the builders' job.

A Sonos player in the bathroom, a performer sending it commands, and a
schedule waking it up at 7 through a group; the second schedule names a
group that isn't declared:

>>> import tempfile, textwrap
>>> from pathlib import Path
>>> root = Path(tempfile.mkdtemp())
>>> _ = (root / "bagno.yaml").write_text(textwrap.dedent('''
...     - kind: appliance
...       name: Sonos Bagno
...       type: sound.player
...       collection: Sound Players
...     - kind: performer
...       name: sonos commands bath
...       for appliance: Sonos Bagno
...       in groups: [wakeup players]
...       triggers: []
...       commands:
...         - !soco_plugin.command.Play {addresses: [bagno]}
...     - kind: group
...       name: wakeup players
...     - kind: schedule
...       name: wake up
...       type: cron
...       for groups: [wakeup players]
...       hour: 7
...       minute: 0
...       notify events: [ !sound.player.Event.FadeIn ]
...     - kind: schedule
...       name: sleep
...       type: cron
...       for groups: [sleep players]
...       hour: 23
...       notify events: [ !switch.Event.Off ]
... '''))

Every problem is collected, with the file and line it is at:

>>> from home import configuration
>>> loaded = configuration.load(root)
>>> for problem in loaded.problems:
...     print(problem)
bagno.yaml:22: 'sleep' names group 'sleep players', which isn't declared

The resources and how they refer to each other:

>>> [p.name for p in loaded.performers_of("Sonos Bagno")]
['sonos commands bath']
>>> [s.name for s in loaded.schedules_for("sonos commands bath")]
['wake up']
>>> loaded.performer("sonos commands bath").source
Source(path='bagno.yaml', line=6)

Tagged values are kept as they are written:

>>> loaded.schedule("wake up").fields["notify events"]
[!sound.player.Event.FadeIn '']

The revision is the same each time the configuration is read, and changes
with it:

>>> revision = loaded.revision
>>> configuration.load(root).revision == revision
True
>>> _ = (root / "bagno.yaml").write_text(
...     (root / "bagno.yaml").read_text().replace("hour: 7", "hour: 8")
... )
>>> configuration.load(root).revision == revision
False
>>> import shutil
>>> shutil.rmtree(root)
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
    Manifests,
    load,
)
