# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
The configuration a node loaded, as it publishes it in Redis: what runs,
next to what is written (the source).

At startup the brain writes it under ``config:<node>`` and sends its
revision on the channel of the same name. It holds:

- the revision and the resources and addresses it was computed from
  (:meth:`Configuration.dump`), without secrets;
- the versions of automate-home and of the plugins it imported;
- the contract fingerprint of each appliance's type;
- when it was loaded, from which directory and which files, and the file
  and line of each resource.

From it, :meth:`Published.configuration` rebuilds the configuration the
node runs, with the same revision.

>>> from home.configuration.resource import Appliance, Source
>>> from home.configuration import Configuration
>>> configuration = Configuration(addresses={"knx": {"luce": 3641}})
>>> configuration.add(Appliance("luce", "light", "Lights", [], [],
...                             Source("luci.yaml", 1)))
>>> published = Published.of(configuration, Path("/srv/my-home"), "brain",
...     datetime.datetime(2026, 12, 23, 8, 0, tzinfo=datetime.timezone.utc))
>>> published.key, published.revision == configuration.revision
('config:brain', True)
>>> published.files, published.loaded_at
(['luci.yaml'], '2026-12-23T08:00:00+00:00')
>>> list(published.contracts) == ["luce"]
True
>>> published.sources
{'appliance/luce': ['luci.yaml', 1]}
>>> Published.from_json(published.to_json()) == published
True
>>> live = published.configuration()
>>> live.revision == published.revision, str(live.appliance("luce").source)
(True, 'luci.yaml:1')
"""

import datetime
import functools
import importlib.metadata
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import home
from home.appliance import contract
from home.configuration.build import _attribute
from home.configuration.configuration import Configuration
from home.configuration.loader import add_resource
from home.configuration.resource import Source, Tagged

#: the version of the published data's format
FORMAT = 2


def key(node: str) -> str:
    """The Redis key, and channel, of a node's configuration."""
    return "config:{}".format(node)


@dataclass
class Published:
    """The configuration a node loaded."""

    node: str
    revision: str
    resources: List[Dict[str, Any]]
    addresses: Dict[str, Any]
    versions: Dict[str, str]
    contracts: Dict[str, str]
    loaded_at: str
    directory: str
    files: List[str]
    sources: Dict[str, List[Any]]  # "kind/name": [path, line]
    format: int = field(default=FORMAT)

    @property
    def key(self) -> str:
        return key(self.node)

    @classmethod
    def of(
        cls,
        configuration: Configuration,
        root: Path,
        node: str,
        now: datetime.datetime,
    ) -> "Published":
        """
        :param configuration: the configuration the node loaded
        :param root: the directory it was loaded from
        :param node: the node's name (``my_node_name``)
        :param now: when it was loaded
        """
        resources = (
            configuration.appliances
            + configuration.performers
            + configuration.groups
            + configuration.schedules
        )
        return cls(
            node=node,
            revision=configuration.revision,
            resources=configuration.dump(),
            addresses=configuration.addresses,
            versions=versions(),
            contracts=fingerprints(configuration),
            loaded_at=now.isoformat(),
            directory=str(root),
            files=sorted({r.source.path for r in resources}),
            sources={
                "{}/{}".format(r.KIND, r.name): [r.source.path, r.source.line]
                for r in resources
            },
        )

    def configuration(self) -> Configuration:
        """
        The configuration the node loaded, rebuilt by the loader's own
        reader: its revision is the published one, unless the record
        was tampered with.

        The resources come in the order the node read them, file after
        file and line after line, as the loader gives them: an appliance's
        performers are listed as they are written.

        >>> from home.configuration.resource import Appliance, Performer, Role
        >>> configuration = Configuration(addresses={})
        >>> configuration.add(Appliance("luce", "light", "Lights", [], [],
        ...                             Source("luci.yaml", 1)))
        >>> for name, line, role in (("pulsante luce", 5, Role.INPUT),
        ...                          ("comando luce", 11, Role.MAIN)):
        ...     configuration.add(Performer(name, "luce", [], [], [],
        ...                                 Source("luci.yaml", line), role))
        >>> published = Published.of(configuration, Path("/srv/my-home"),
        ...     "brain", datetime.datetime(2026, 12, 24, 8,
        ...                                tzinfo=datetime.timezone.utc))
        >>> [r["name"] for r in published.resources if r["kind"] == "performer"]
        ['comando luce', 'pulsante luce']
        >>> [p.name for p in published.configuration().performers_of("luce")]
        ['pulsante luce', 'comando luce']
        """
        configuration = Configuration(_unplain(self.addresses))
        for source, resource in sorted(
            self._with_sources(), key=lambda item: _read_before(item[0])
        ):
            add_resource(
                configuration,
                source or Source(self.key, 0),
                _unplain(resource),
            )
        configuration.check()
        return configuration

    def _with_sources(self) -> List[Tuple[Optional[Source], Dict[str, Any]]]:
        """Each resource, with where the node read it, when it says."""
        found = []
        for resource in self.resources:
            where = self.sources.get(
                "{}/{}".format(resource["kind"], resource["name"])
            )
            found.append(
                (Source(where[0], where[1]) if where else None, resource)
            )
        return found

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, ensure_ascii=False)

    @classmethod
    def from_json(cls, text: str) -> "Published":
        """
        :raises ValueError: for data of another format
        """
        data = json.loads(text)
        if data.get("format") != FORMAT:
            raise ValueError(
                "published configuration of format {!r}, this automate-home"
                " reads format {}".format(data.get("format"), FORMAT)
            )
        return cls(**data)


def versions() -> Dict[str, str]:
    """
    The version of each distribution providing a module imported from
    automate-home or a plugin: automate-home itself, and every plugin
    the process imported.

    >>> "automate-home" in versions()
    True
    """
    found = {}
    providers = importlib.metadata.packages_distributions()
    for module in sorted({name.split(".")[0] for name in sys.modules}):
        if module != "home" and not module.endswith("_plugin"):
            continue
        for distribution in providers.get(module, []):
            try:
                found[distribution] = importlib.metadata.version(distribution)
            except importlib.metadata.PackageNotFoundError:
                continue
    return found


def fingerprints(configuration: Configuration) -> Dict[str, str]:
    """
    The contract fingerprint of each appliance's type, by appliance; an
    appliance of a type that doesn't exist has none.

    >>> from home.configuration.resource import Appliance, Source
    >>> configuration = Configuration(addresses={})
    >>> configuration.add(Appliance("lampada", "lamp", "Lights", [], [],
    ...                             Source("luci.yaml", 1)))
    >>> fingerprints(configuration)
    {}
    """
    found = {}
    for appliance in configuration.appliances:
        fingerprint = _fingerprint(appliance.type)
        if fingerprint is not None:
            found[appliance.name] = fingerprint
    return found


@functools.lru_cache(maxsize=None)
def _fingerprint(type_name: str) -> Optional[str]:
    """The fingerprint of an appliance type's contract, explored once: it
    takes a fraction of a second per type."""
    try:
        klass = _attribute(home.appliance, type_name + ".Appliance")
    except (AttributeError, KeyError, TypeError):
        return None
    return contract.of(klass).fingerprint


def _unplain(value: Any) -> Any:
    """
    The value :func:`~home.configuration.configuration._plain` made plain,
    back: a one-key mapping from a tag is the tagged value, from ``!!date``
    or ``!!datetime`` a date.

    >>> _unplain({"!switch.Event.On": "", "x": 1})
    {'!switch.Event.On': '', 'x': 1}
    >>> _unplain([{"!switch.Event.On": ""}, {"!!date": "2026-12-25"}])
    [!switch.Event.On '', datetime.date(2026, 12, 25)]
    """
    if isinstance(value, dict):
        if len(value) == 1:
            ((key, item),) = value.items()
            if key == "!!date":
                return datetime.date.fromisoformat(item)
            if key == "!!datetime":
                return datetime.datetime.fromisoformat(item)
            if key.startswith("!") and not key.startswith("!!"):
                return Tagged(key[1:], _unplain(item))
        return {key: _unplain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_unplain(item) for item in value]
    return value


def _read_before(source: Optional[Source]) -> Tuple[bool, str, int]:
    """The order the loader reads resources in: by file, then by line; one
    without a source last."""
    if source is None:
        return (True, "", 0)
    return (False, source.path, source.line)
