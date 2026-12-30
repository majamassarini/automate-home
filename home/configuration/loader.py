# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Read a configuration directory into a :class:`Configuration`: resources
with a ``kind`` and a ``name``, in any ``*.yaml`` file
(CONFIGURATION_FORMAT.md).
"""

from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple

import yaml

from home.builder.values import ADDRESSES_FILE_NAME, SECRETS_FILE_NAME
from home.configuration.configuration import Configuration
from home.configuration.lock import LOCK_FILE_NAME
from home.configuration.resource import (
    Appliance,
    Group,
    Performer,
    Role,
    Schedule,
    Source,
    Tagged,
)

# The files of the configuration directory that aren't resources
NOT_RESOURCES = (ADDRESSES_FILE_NAME, SECRETS_FILE_NAME, LOCK_FILE_NAME)


class _Loader(yaml.SafeLoader):
    """Keeps every tagged value as :class:`Tagged`."""


def _tagged(loader: _Loader, suffix: str, node: yaml.Node) -> Tagged:
    value: Any
    if isinstance(node, yaml.MappingNode):
        value = loader.construct_mapping(node, deep=True)
    elif isinstance(node, yaml.SequenceNode):
        value = loader.construct_sequence(node, deep=True)
    else:
        assert isinstance(node, yaml.ScalarNode)
        value = loader.construct_scalar(node)
    return Tagged(suffix, value)


_Loader.add_multi_constructor("!", _tagged)


class Manifests(object):
    """A configuration of resources with a ``kind`` and a ``name``."""

    def __init__(self, root: Path):
        self._root = root

    def _source(self, path: Path, node: yaml.Node) -> Source:
        return Source(
            path.relative_to(self._root).as_posix(),
            node.start_mark.line + 1,
        )

    def _documents(
        self, path: Path, configuration: Configuration
    ) -> Iterator[Tuple[_Loader, yaml.Node]]:
        """Each document of the file, as a node, with the loader that
        constructs it. A file that isn't YAML is a problem."""
        with open(path, mode="r", encoding="utf-8") as stream:
            loader = _Loader(stream)
            try:
                while loader.check_node():
                    yield loader, loader.get_node()
            except yaml.YAMLError as error:
                mark = getattr(error, "problem_mark", None)
                configuration.problem(
                    Source(
                        path.relative_to(self._root).as_posix(),
                        mark.line + 1 if mark else 1,
                    ),
                    str(error).replace("\n", " "),
                )
            finally:
                loader.dispose()

    def _files(self, directory: Path) -> List[Path]:
        return sorted(directory.rglob("*.yaml")) if directory.is_dir() else []

    def _addresses(self) -> Dict[str, Any]:
        path = self._root / ADDRESSES_FILE_NAME
        if not path.exists():
            return {}
        with open(path, mode="r", encoding="utf-8") as stream:
            return yaml.safe_load(stream) or {}

    def load(self) -> Configuration:
        configuration = Configuration(self._addresses())
        for path in self._files(self._root):
            if path.parent == self._root and path.name in NOT_RESOURCES:
                continue
            for loader, node in self._documents(path, configuration):
                items = (
                    node.value
                    if isinstance(node, yaml.SequenceNode)
                    else [node]
                )
                for item in items:
                    self._resource(configuration, loader, path, item)
        configuration.check()
        return configuration

    def _resource(
        self,
        configuration: Configuration,
        loader: _Loader,
        path: Path,
        node: yaml.Node,
    ) -> None:
        source = self._source(path, node)
        add_resource(
            configuration, source, loader.construct_object(node, deep=True)
        )


def add_resource(
    configuration: Configuration, source: Source, data: Any
) -> None:
    """
    Add the resource data describes to the configuration, or a problem
    when it isn't one. data is a resource as written, with its ``kind``
    and ``name``; it is consumed.

    >>> configuration = Configuration(addresses={})
    >>> add_resource(configuration, Source("luci.yaml", 1), {
    ...     "kind": "appliance", "name": "luce", "type": "light",
    ...     "collection": "Lights"})
    >>> configuration.appliance("luce").collection
    'Lights'
    >>> add_resource(configuration, Source("luci.yaml", 5), {"name": "x"})
    >>> print(configuration.problems[0])
    luci.yaml:5: 'x' has kind None, which isn't one of appliance, group, performer, schedule
    """
    if not isinstance(data, dict):
        configuration.problem(source, "not a resource: no kind and name")
        return
    kind, name = data.pop("kind", None), data.pop("name", None)
    if not isinstance(name, str):
        configuration.problem(source, "a resource needs a name")
        return
    readers = {
        Appliance.KIND: _appliance,
        Performer.KIND: _performer,
        Group.KIND: _group,
        Schedule.KIND: _schedule,
    }
    if kind not in readers:
        configuration.problem(
            source,
            "{!r} has kind {!r}, which isn't one of {}".format(
                name, kind, ", ".join(sorted(readers))
            ),
        )
        return
    readers[kind](configuration, source, name, data)


def _fields(
    configuration: Configuration,
    source: Source,
    name: str,
    data: Dict[str, Any],
    required: Tuple[str, ...],
    optional: Tuple[str, ...],
) -> bool:
    """Whether data has the required fields and nothing else."""
    missing = [field for field in required if field not in data]
    unknown = [
        field
        for field in data
        if field not in required and field not in optional
    ]
    for field in missing:
        configuration.problem(source, "{!r} needs {!r}".format(name, field))
    for field in unknown:
        configuration.problem(
            source, "{!r} has an unknown field {!r}".format(name, field)
        )
    return not missing and not unknown


def _appliance(
    configuration: Configuration,
    source: Source,
    name: str,
    data: Dict[str, Any],
) -> None:
    if _fields(
        configuration,
        source,
        name,
        data,
        ("type", "collection"),
        ("events", "events_disabled"),
    ):
        configuration.add(
            Appliance(
                name,
                data["type"],
                data["collection"],
                data.get("events", []),
                data.get("events_disabled", []),
                source,
            )
        )


def _performer(
    configuration: Configuration,
    source: Source,
    name: str,
    data: Dict[str, Any],
) -> None:
    if _fields(
        configuration,
        source,
        name,
        data,
        ("for appliance", "triggers", "commands"),
        ("in groups", "role"),
    ) and _known_role(configuration, source, name, data):
        configuration.add(
            Performer(
                name,
                data["for appliance"],
                list(data.get("in groups", [])),
                data["triggers"],
                data["commands"],
                source,
                Role(data["role"]) if "role" in data else None,
            )
        )


def _known_role(
    configuration: Configuration,
    source: Source,
    name: str,
    data: Dict[str, Any],
) -> bool:
    """
    Whether the performer's role, if written, is one of :class:`Role`.

    >>> configuration = Configuration({})
    >>> _known_role(configuration, Source("a.yaml", 1), "p", {"role": "main"})
    True
    >>> _known_role(configuration, Source("a.yaml", 1), "p", {})
    True
    >>> _known_role(configuration, Source("a.yaml", 1), "p", {"role": "state"})
    False
    >>> print(configuration.problems[0])
    a.yaml:1: 'p' has an unknown role 'state': input, main, scenario or action
    """
    known = "role" not in data or data["role"] in [r.value for r in Role]
    if not known:
        configuration.problem(
            source,
            "{!r} has an unknown role {!r}: {}".format(
                name, data["role"], Role.described()
            ),
        )
    return known


def _group(
    configuration: Configuration,
    source: Source,
    name: str,
    data: Dict[str, Any],
) -> None:
    if _fields(configuration, source, name, data, (), ("description",)):
        configuration.add(Group(name, data.get("description"), source))


def _schedule(
    configuration: Configuration,
    source: Source,
    name: str,
    data: Dict[str, Any],
) -> None:
    if "type" not in data:
        configuration.problem(source, "{!r} needs 'type'".format(name))
        return
    type_ = data.pop("type")
    for_groups = list(data.pop("for groups", []))
    for_performers = list(data.pop("for performers", []))
    configuration.add(
        Schedule(name, type_, for_groups, for_performers, data, source)
    )


def load(root: Path) -> Configuration:
    """Read the configuration in root."""
    return Manifests(root).load()
