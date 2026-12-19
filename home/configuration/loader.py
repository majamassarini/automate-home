# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
Read a configuration directory into a :class:`Configuration`.

Two layouts are read:

- :class:`Manifests`: resources with a ``kind`` and a ``name``, in any
  ``*.yaml`` file (CONFIGURATION_FORMAT.md);
- :class:`LegacyLayout`: ``appliances.yaml``, ``performer/``,
  ``performers/``, ``scheduler_triggers/`` and ``scheduler/``.

Both give the same resources, so the same configuration has the same
revision in either layout.
"""

from collections import defaultdict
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


class _Reader(object):
    """Reads the YAML files of a configuration directory."""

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


class Manifests(_Reader):
    """A configuration of resources with a ``kind`` and a ``name``."""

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


class LegacyLayout(_Reader):
    """
    A configuration in fixed places:

    - ``appliances.yaml``: ``!Appliances``, a mapping from collection to
      appliances tagged with their type, e.g. ``!sound.player.Appliance``;
    - ``performer/``: lists of ``!Performer``;
    - ``performers/``: mappings from group name to performer names;
    - ``scheduler_triggers/``: lists of scheduler triggers tagged with their
      type, e.g. ``!cron.Trigger``;
    - ``scheduler/``: lists of ``!schedule`` pairing a scheduler trigger
      with a group or with a performer.

    Group membership is moved to the performers (``in groups``) and every
    ``!schedule`` to its schedule (``for groups`` or ``for performers``).

    >>> import tempfile, textwrap
    >>> root = Path(tempfile.mkdtemp())
    >>> def write(name, content):
    ...     path = root / name
    ...     path.parent.mkdir(parents=True, exist_ok=True)
    ...     _ = path.write_text(textwrap.dedent(content))
    >>> write("appliances.yaml", '''
    ...     !Appliances
    ...     Sound Players:
    ...       - !sound.player.Appliance {name: Sonos Bagno, events: [ ]}
    ... ''')
    >>> write("performer/sonos.yaml", '''
    ...     - !Performer
    ...       name: sonos commands bath
    ...       for appliance: Sonos Bagno
    ...       triggers: [ ]
    ...       commands: [ ]
    ... ''')
    >>> write("performers/sonos.yaml", '''
    ...     wakeup players: [sonos commands bath, sonos commands kitchen]
    ... ''')
    >>> write("scheduler_triggers/wakeup.yaml", '''
    ...     - !cron.Trigger {name: wake up, hour: 7}
    ... ''')
    >>> write("scheduler/wakeup.yaml", '''
    ...     - !schedule {trigger: wake up, for performers: wakeup players}
    ... ''')

    :func:`load` recognises the layout from ``appliances.yaml``:

    >>> LegacyLayout.is_used_by(root)
    True
    >>> configuration = load(root)
    >>> configuration.performer("sonos commands bath").in_groups
    ['wakeup players']
    >>> wake_up = configuration.schedule("wake up")
    >>> wake_up.type, wake_up.for_groups, wake_up.fields
    ('cron', ['wakeup players'], {'hour': 7})

    A group member that doesn't exist is a problem:

    >>> for problem in configuration.problems:
    ...     print(textwrap.fill(str(problem), 70))
    performers/sonos.yaml:2: group 'wakeup players' lists performer 'sonos
    commands kitchen', which doesn't exist
    >>> import shutil
    >>> shutil.rmtree(root)
    """

    APPLIANCES_FILE_NAME = "appliances.yaml"

    @classmethod
    def is_used_by(cls, root: Path) -> bool:
        """Whether root's ``appliances.yaml`` is an ``!Appliances``."""
        path = root / cls.APPLIANCES_FILE_NAME
        if not path.exists():
            return False
        with open(path, mode="r", encoding="utf-8") as stream:
            for event in yaml.parse(stream):
                if isinstance(event, yaml.MappingStartEvent):
                    return event.tag == "!Appliances"
                if isinstance(event, yaml.SequenceStartEvent):
                    return False
        return False

    def load(self) -> Configuration:
        configuration = Configuration(self._addresses())
        self._appliances(configuration)
        self._performers(configuration)
        members = self._groups(configuration)
        self._schedules(configuration)
        self._schedule_targets(configuration)
        for group, (source, performers) in members.items():
            for name in performers:
                performer = configuration.performer(name)
                if performer:
                    performer.in_groups.append(group)
                else:
                    configuration.problem(
                        source,
                        "group {!r} lists performer {!r}, which doesn't"
                        " exist".format(group, name),
                    )
        configuration.check()
        return configuration

    def _items(
        self,
        configuration: Configuration,
        loader: _Loader,
        path: Path,
        node: yaml.Node,
        required: Tuple[str, ...],
    ) -> Iterator[Tuple[Source, str, Dict[str, Any]]]:
        """Each item of a list as its source, its tag and its data. An item
        that isn't a mapping with the required fields is a problem."""
        if not isinstance(node, yaml.SequenceNode):
            configuration.problem(self._source(path, node), "not a list")
            return
        for item in node.value:
            source = self._source(path, item)
            if not isinstance(item, yaml.MappingNode):
                configuration.problem(source, "not a mapping")
                continue
            data: Dict[str, Any] = dict(
                loader.construct_mapping(item, deep=True)  # type: ignore
            )
            missing = [field for field in required if field not in data]
            for field in missing:
                configuration.problem(source, "needs {!r}".format(field))
            if not missing:
                yield source, item.tag, data

    def _appliances(self, configuration: Configuration) -> None:
        path = self._root / self.APPLIANCES_FILE_NAME
        for loader, node in self._documents(path, configuration):
            if not isinstance(node, yaml.MappingNode):
                configuration.problem(
                    self._source(path, node), "not a mapping"
                )
                continue
            for key, appliances in node.value:
                collection = loader.construct_object(key)
                for source, tag, data in self._items(
                    configuration, loader, path, appliances, ("name",)
                ):
                    configuration.add(
                        Appliance(
                            data["name"],
                            _type(tag, ".Appliance"),
                            collection,
                            data.get("events", []),
                            data.get("events_disabled", []),
                            source,
                        )
                    )

    def _performers(self, configuration: Configuration) -> None:
        for path in self._files(self._root / "performer"):
            for loader, node in self._documents(path, configuration):
                for source, _, data in self._items(
                    configuration,
                    loader,
                    path,
                    node,
                    ("name", "for appliance"),
                ):
                    configuration.add(
                        Performer(
                            data["name"],
                            data["for appliance"],
                            [],
                            data.get("triggers", []),
                            data.get("commands", []),
                            source,
                        )
                    )

    def _groups(self, configuration: Configuration) -> Dict[str, Any]:
        """Declare every group and return its members, by group."""
        members: Dict[str, Any] = {}
        for path in self._files(self._root / "performers"):
            for loader, node in self._documents(path, configuration):
                if not isinstance(node, yaml.MappingNode):
                    configuration.problem(
                        self._source(path, node), "not a mapping"
                    )
                    continue
                for key, value in node.value:
                    name = loader.construct_object(key)
                    source = self._source(path, key)
                    configuration.add(Group(name, None, source))
                    members[name] = (
                        source,
                        loader.construct_object(value, deep=True) or [],
                    )
        return members

    def _schedules(self, configuration: Configuration) -> None:
        for path in self._files(self._root / "scheduler_triggers"):
            for loader, node in self._documents(path, configuration):
                for source, tag, data in self._items(
                    configuration, loader, path, node, ("name",)
                ):
                    name = data.pop("name")
                    configuration.add(
                        Schedule(
                            name, _type(tag, ".Trigger"), [], [], data, source
                        )
                    )

    def _schedule_targets(self, configuration: Configuration) -> None:
        """Move each ``!schedule`` to its schedule: a group goes to
        ``for groups``, anything else to ``for performers``."""
        targets: Dict[str, List[Tuple[Source, str]]] = defaultdict(list)
        for path in self._files(self._root / "scheduler"):
            for loader, node in self._documents(path, configuration):
                for source, _, data in self._items(
                    configuration,
                    loader,
                    path,
                    node,
                    ("trigger", "for performers"),
                ):
                    targets[data["trigger"]].append(
                        (source, data["for performers"])
                    )
        for trigger, pairs in targets.items():
            schedule = configuration.schedule(trigger)
            for source, target in pairs:
                if schedule is None:
                    configuration.problem(
                        source,
                        "!schedule names scheduler trigger {!r}, which"
                        " doesn't exist".format(trigger),
                    )
                elif configuration.group(target):
                    schedule.for_groups.append(target)
                else:
                    schedule.for_performers.append(target)


def _type(tag: str, suffix: str) -> str:
    """The type in a tag.

    >>> _type("!sound.player.Appliance", ".Appliance")
    'sound.player'
    >>> _type("!protocol.delay.own_events.Trigger", ".Trigger")
    'protocol.delay.own_events'
    """
    tag = tag[1:]
    return tag[: -len(suffix)] if tag.endswith(suffix) else tag


def load(root: Path) -> Configuration:
    """Read the configuration in root, in whichever layout it is."""
    if LegacyLayout.is_used_by(root):
        return LegacyLayout(root).load()
    return Manifests(root).load()
