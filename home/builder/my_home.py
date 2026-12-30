# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

from pathlib import Path

import home.configuration
from home.configuration.build import (
    Home,
    PublishedPlaceholderSecrets,
    PublishedResolver,
    Resolver,
)
from home.configuration.published import Published


class Yaml(Home):
    """The home in a configuration directory."""

    def __init__(self, yaml_dir):
        self._yaml_dir = yaml_dir
        super(Yaml, self).__init__(
            home.configuration.load(Path(yaml_dir)), Path(yaml_dir)
        )


class FromBrain(Home):
    """
    The home a node published in Redis
    (:class:`~home.configuration.published.Published`), with the secrets
    of a ``secrets.yaml``: secrets aren't published.

    A brain whose configuration has a light, its performer, and a
    schedule at sunrise (its latitude and longitude are secrets):

    >>> import datetime, tempfile
    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import (
    ...     Appliance, Performer, Role, Schedule, Source, Tagged)
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(Appliance(
    ...     "luce bagno", "light", "Lights", [], [], Source("luci.yaml", 1)))
    >>> configuration.add(Performer(
    ...     "comando luce bagno", "luce bagno", [], [], [],
    ...     Source("luci.yaml", 5), Role.MAIN))
    >>> configuration.add(Schedule(
    ...     "alba", "sun.sunrise", [], ["comando luce bagno"],
    ...     {"notify more events": [],
    ...      "latitude": Tagged("secret", "latitude"),
    ...      "longitude": Tagged("secret", "longitude"),
    ...      "elevation": 0},
    ...     Source("luci.yaml", 10)))
    >>> published = Published.of(
    ...     configuration, Path("/srv/my-home"), "brain",
    ...     datetime.datetime(2026, 12, 24, 8, tzinfo=datetime.timezone.utc))

    Built with the secrets of a directory, as the web server builds it
    to show the times of the sun:

    >>> secrets = Path(tempfile.mkdtemp())
    >>> _ = (secrets / "secrets.yaml").write_text(
    ...     "latitude: 45.5\\nlongitude: 9.2\\n")
    >>> brain = FromBrain(published, secrets)
    >>> brain.appliances.find("luce bagno").name
    'luce bagno'
    >>> (alba,) = brain.find_scheduler_triggers("alba")
    >>> str(alba._observer.lat), str(alba._observer.lon)
    ('45:30:00.0', '9:12:00.0')

    It is the configuration the brain published, with its sources:

    >>> brain.configuration.revision == published.revision
    True
    >>> str(brain.configuration.schedule("alba").source)
    'luci.yaml:10'

    Without the secrets file, the schedule can't be built:

    >>> import shutil
    >>> shutil.rmtree(secrets)
    >>> FromBrain(published, secrets)
    Traceback (most recent call last):
    ...
    home.configuration.build.BuildError: luci.yaml:10: !secret needs .../secrets.yaml, which doesn't exist
    """

    def __init__(self, published: Published, secrets: Path):
        """
        :param published: what the node published
        :param secrets: the directory holding ``secrets.yaml``
        """
        self._published = published
        self._secrets = secrets
        super(FromBrain, self).__init__(published.configuration(), secrets)

    def _resolver_for(self, root: Path) -> Resolver:
        return PublishedResolver(
            self._published.addresses, self._published.key, self._secrets
        )


class FromBrainWithoutSecrets(Home):
    """
    The home a node published in Redis, with a placeholder for every
    ``!secret``: built to be shown, not run (a sun trigger's times are
    wrong).

    The brain of :class:`FromBrain`'s example, without its secrets:

    >>> import datetime
    >>> from home.configuration import Configuration
    >>> from home.configuration.resource import Schedule, Source, Tagged
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(Schedule(
    ...     "alba", "sun.sunrise", [], [],
    ...     {"notify more events": [],
    ...      "latitude": Tagged("secret", "latitude"),
    ...      "longitude": Tagged("secret", "longitude"),
    ...      "elevation": 0},
    ...     Source("luci.yaml", 10)))
    >>> published = Published.of(
    ...     configuration, Path("/srv/my-home"), "brain",
    ...     datetime.datetime(2026, 12, 24, 8, tzinfo=datetime.timezone.utc))
    >>> (alba,) = FromBrainWithoutSecrets(published).find_scheduler_triggers(
    ...     "alba")
    >>> str(alba._observer.lat), str(alba._observer.lon)
    ('0:00:00.0', '0:00:00.0')
    """

    def __init__(self, published: Published):
        """
        :param published: what the node published
        """
        self._published = published
        super(FromBrainWithoutSecrets, self).__init__(
            published.configuration(), Path(published.directory)
        )

    def _resolver_for(self, root: Path) -> Resolver:
        return PublishedPlaceholderSecrets(
            self._published.addresses, self._published.key
        )
