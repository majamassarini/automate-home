# SPDX-FileCopyrightText: 2021 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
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
