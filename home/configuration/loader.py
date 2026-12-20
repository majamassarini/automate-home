# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: GPL-3.0-only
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
        data = loader.construct_object(node, deep=True)
        if not isinstance(data, dict):
            configuration.problem(source, "not a resource: no kind and name")
            return
        kind, name = data.pop("kind", None), data.pop("name", None)
        if not isinstance(name, str):
            configuration.problem(source, "a resource needs a name")
            return
        readers = {
            Appliance.KIND: self._appliance,
            Performer.KIND: self._performer,
            Group.KIND: self._group,
            Schedule.KIND: self._schedule,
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
        self,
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
            configuration.problem(
                source, "{!r} needs {!r}".format(name, field)
            )
        for field in unknown:
            configuration.problem(
                source, "{!r} has an unknown field {!r}".format(name, field)
            )
        return not missing and not unknown

    def _appliance(
        self,
        configuration: Configuration,
        source: Source,
        name: str,
        data: Dict[str, Any],
    ) -> None:
        if self._fields(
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
        self,
        configuration: Configuration,
        source: Source,
        name: str,
        data: Dict[str, Any],
    ) -> None:
        if self._fields(
            configuration,
            source,
            name,
            data,
            ("for appliance", "triggers", "commands"),
            ("in groups",),
        ):
            configuration.add(
                Performer(
                    name,
                    data["for appliance"],
                    list(data.get("in groups", [])),
                    data["triggers"],
                    data["commands"],
                    source,
                )
            )

    def _group(
        self,
        configuration: Configuration,
        source: Source,
        name: str,
        data: Dict[str, Any],
    ) -> None:
        if self._fields(
            configuration, source, name, data, (), ("description",)
        ):
            configuration.add(Group(name, data.get("description"), source))

    def _schedule(
        self,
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
