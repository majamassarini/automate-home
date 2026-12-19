# SPDX-License-Identifier: GPL-3.0-only
#
# automate home devices
#
# Copyright (C) 2021  Maja Massarini

"""
Move a configuration from the legacy layout
(:class:`~home.configuration.loader.LegacyLayout`) to resources
(:class:`~home.configuration.loader.Manifests`), keeping each resource's
text as it was written, comments included.

Each appliance gets a file of its own, ``appliances/<collection>/<name>.yaml``,
holding the appliance, its performers, and the groups and schedules that
reach it alone. The groups and schedules that reach several appliances go
to ``shared/``, in a file named after the one they came from.

Group membership moves onto the performers (``in groups``), and each
``!schedule`` onto its schedule (``for groups``, ``for performers``), with
the comments written above it.

>>> import tempfile, textwrap
>>> from home import configuration
>>> root = Path(tempfile.mkdtemp())
>>> def write(name, content):
...     path = root / name
...     path.parent.mkdir(parents=True, exist_ok=True)
...     _ = path.write_text(textwrap.dedent(content))
>>> write("appliances.yaml", '''
...     ---
...     !Appliances
...     Sound Players:
...       # the one in the bathroom
...       - !sound.player.Appliance
...         name: "Sonos Bagno"
...         events: []
...       - !sound.player.Appliance { name: "Sonos Cucina", events: [] }
... ''')
>>> write("performer/sonos.yaml", '''
...     - !Performer
...       name: "sonos commands bath"
...       for appliance: "Sonos Bagno"
...       commands: []
...     - !Performer # the kitchen
...       name: "sonos commands kitchen"
...       for appliance: "Sonos Cucina"
...       triggers: []
...       commands: []
... ''')
>>> write("performers/sonos.yaml", '''
...     # every player
...     sound players: [sonos commands bath, sonos commands kitchen]
...     bath players:
...       - sonos commands bath
...       # - sonos commands kitchen
... ''')
>>> write("scheduler_triggers/sonos.yaml", '''
...     - !cron.Trigger
...       name: "wake up"
...       hour: 7 # on time
...     - !cron.Trigger
...       name: "bath only"
...       hour: 8
... ''')
>>> write("scheduler/sonos.yaml", '''
...     # everyone wakes up
...     - !schedule
...       trigger: "wake up"
...       for performers: "sound players"
...     - !schedule
...       trigger: "bath only"
...       for performers: "bath players"
... ''')
>>> migration = Migration(configuration.load(root), root)
>>> sorted(migration.files())
['appliances/Sound Players/Sonos Bagno.yaml', 'appliances/Sound Players/Sonos Cucina.yaml', 'shared/sonos.yaml']
>>> print(migration.files()["appliances/Sound Players/Sonos Bagno.yaml"])
---
# the one in the bathroom
- kind: appliance
  name: "Sonos Bagno"
  type: sound.player
  collection: Sound Players
  events: []
<BLANKLINE>
- kind: performer
  name: "sonos commands bath"
  for appliance: "Sonos Bagno"
  in groups: [bath players, sound players]
  commands: []
  triggers: []
<BLANKLINE>
- kind: group
  name: bath players
  # - sonos commands kitchen
<BLANKLINE>
- kind: schedule
  name: "bath only"
  type: cron
  for groups: [bath players]
  hour: 8
<BLANKLINE>
>>> print(migration.files()["appliances/Sound Players/Sonos Cucina.yaml"])
---
- kind: appliance
  name: "Sonos Cucina"
  type: sound.player
  collection: Sound Players
  events: []
<BLANKLINE>
- kind: performer # the kitchen
  name: "sonos commands kitchen"
  for appliance: "Sonos Cucina"
  in groups: [sound players]
  triggers: []
  commands: []
<BLANKLINE>
>>> print(migration.files()["shared/sonos.yaml"])
---
# every player
- kind: group
  name: sound players
<BLANKLINE>
- kind: schedule
  name: "wake up"
  type: cron
  # everyone wakes up
  for groups: [sound players]
  hour: 7 # on time
<BLANKLINE>

The migrated configuration is the same configuration:

>>> new = Path(tempfile.mkdtemp())
>>> for name, text in migration.files().items():
...     path = new / name
...     path.parent.mkdir(parents=True, exist_ok=True)
...     _ = path.write_text(text)
>>> configuration.load(new).revision == configuration.load(root).revision
True
>>> import shutil
>>> shutil.rmtree(root)
>>> shutil.rmtree(new)
"""

import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Set, Tuple

import yaml

from home.configuration.configuration import Configuration
from home.configuration.resource import (
    Appliance,
    Group,
    Performer,
    Schedule,
    Source,
)

APPLIANCES_DIRECTORY = "appliances"
SHARED_DIRECTORY = "shared"

#: where each kind of resource was, in the legacy layout
LEGACY_DIRECTORIES = {
    Performer.KIND: "performer",
    Group.KIND: "performers",
    Schedule.KIND: "scheduler_triggers",
}
SCHEDULES_DIRECTORY = "scheduler"

_ORDER = {
    Appliance.KIND: 0,
    Performer.KIND: 1,
    Group.KIND: 2,
    Schedule.KIND: 3,
}


class MigrationError(Exception):
    """A legacy file this migration can't rewrite."""


@dataclass
class Block:
    """
    The text of one item of a legacy file: the comments written above it,
    its first line and the lines after it, dedented so that its fields are
    indented by two spaces.
    """

    node: yaml.Node
    comments: List[str]
    first: str
    body: List[str] = field(default_factory=list)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _is_comment(line: str) -> bool:
    return line.lstrip().startswith("#")


def _dedent(line: str, column: int) -> str:
    if line[:column].strip():
        raise MigrationError("a line out of its item: {!r}".format(line))
    return line[column:] if _indent(line) >= column else line.lstrip(" ")


def _comment(line: str, indent: int) -> str:
    return " " * indent + line.strip()


def _aligned(body: List[str]) -> List[str]:
    """
    The body with each comment indented as the line after it, or as written
    when nothing follows it.

    >>> _aligned(["  a: 1", "# about b", "  b: 2", "    # the end"])
    ['  a: 1', '  # about b', '  b: 2', '    # the end']
    """
    aligned = list(body)
    indent = None
    for index in reversed(range(len(aligned))):
        if not _is_comment(aligned[index]):
            indent = _indent(aligned[index])
        elif indent is not None:
            aligned[index] = _comment(aligned[index], indent)
    return aligned


def split(
    text: str, starts: List[Tuple[int, Optional[yaml.Node]]]
) -> List[Block]:
    """
    Split a file's text into blocks, one for each node of starts: the
    0-based line each item starts on, with its node. A start without a
    node (a collection of ``appliances.yaml``) only hands the comments
    around it to the next item.

    The comments after an item, as indented as its dash or less, are
    written above the next one; the ones indented more stay at its end.

    >>> text = '''---
    ... # first
    ... - a: 1
    ...   # still a
    ... # above b
    ...
    ... - b: 2
    ... # at the end
    ... '''
    >>> [(b.comments, b.first, b.body) for b in split(text, [(2, "a"), (6, "b")])]
    [(['# first'], '- a: 1', ['  # still a']), (['# above b'], '- b: 2', ['# at the end'])]
    """
    lines = text.splitlines()
    blocks: List[Block] = []
    pending: List[str] = [
        _comment(line, 0)
        for line in lines[: starts[0][0] if starts else len(lines)]
        if _is_comment(line)
    ]
    for index, (start, node) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        column = _indent(lines[start])
        content_end = end
        while content_end > start + 1 and (
            not lines[content_end - 1].strip()
            or (
                _is_comment(lines[content_end - 1])
                and _indent(lines[content_end - 1]) <= column
            )
        ):
            content_end -= 1
        after = [
            _comment(line, 0)
            for line in lines[content_end:end]
            if _is_comment(line)
        ]
        if node is None:
            pending += [
                _comment(line, 0)
                for line in lines[start + 1 : content_end]
                if _is_comment(line)
            ] + after
            continue
        blocks.append(
            Block(
                node,
                pending,
                _dedent(lines[start], column),
                _aligned(
                    [
                        _dedent(line, column)
                        for line in lines[start + 1 : content_end]
                        if line.strip()
                    ]
                ),
            )
        )
        pending = after
    if pending and blocks:
        blocks[-1].body += pending
    return blocks


def _scalar(value: object) -> str:
    """A value as a YAML flow scalar or list, quoted only when needed."""
    dumped = yaml.safe_dump(
        [value], default_flow_style=True, allow_unicode=True, width=10**6
    ).strip()
    return dumped[1:-1]


#: the longest line a generated list is written on, as a flow sequence
WIDTH = 100


def _field(name: str, values: List[str]) -> List[str]:
    """
    A field holding a list of names: on one line when it fits, one name a
    line otherwise.

    >>> _field("in groups", ["a", "b"])
    ['  in groups: [a, b]']
    >>> _field("in groups", ["a" * 50, "b" * 50])  # doctest: +ELLIPSIS
    ['  in groups:', '    - aaa...', '    - bbb...']
    """
    line = "  {}: {}".format(name, _scalar(sorted(values)))
    if len(line) <= WIDTH:
        return [line]
    return ["  {}:".format(name)] + [
        "    - {}".format(_scalar(value)) for value in sorted(values)
    ]


def _flow_body(text: str, node: yaml.MappingNode) -> List[str]:
    """A flow mapping's fields as block lines, as written."""
    return [
        "  {}: {}".format(
            text[key.start_mark.index : key.end_mark.index],
            text[value.start_mark.index : value.end_mark.index],
        )
        for key, value in node.value
    ]


_FIRST = re.compile(r"^- (!\S+)\s*(#.*)?$")
_FLOW = re.compile(r"^- (!\S+)\s*\{.*\}\s*(#.*)?$")


def _item(text: str, block: Block) -> Tuple[str, str, List[str]]:
    """The tag of a tagged item, the comment on its first line, its body."""
    first = _FIRST.match(block.first)
    if first:
        return first.group(1), first.group(2) or "", block.body
    flow = _FLOW.match(block.first)
    if flow and isinstance(block.node, yaml.MappingNode):
        return (
            flow.group(1),
            flow.group(2) or "",
            _flow_body(text, block.node) + block.body,
        )
    raise MigrationError(
        "an item this migration can't read: {!r}".format(block.first)
    )


def _insert(body: List[str], after: str, lines: List[str]) -> List[str]:
    """body with lines after its field named after, or after its name."""
    for name in (after, "name"):
        for index, line in enumerate(body):
            if line.startswith("  {}:".format(name)):
                return body[: index + 1] + lines + body[index + 1 :]
    return lines + body


def _has(body: List[str], name: str) -> bool:
    return any(line.startswith("  {}:".format(name)) for line in body)


def _file_name(name: str) -> str:
    return name.replace("/", "-").strip()


def _documents(path: Path) -> Iterator[yaml.Node]:
    with open(path, mode="r", encoding="utf-8") as stream:
        loader = yaml.SafeLoader(stream)
        try:
            while loader.check_node():
                yield loader.get_node()
        finally:
            loader.dispose()


class Migration:
    """
    The files of a configuration in the legacy layout, as resources. Read
    it with :func:`home.configuration.load` first: the configuration says
    where each resource is, and which appliances it reaches.
    """

    def __init__(self, configuration: Configuration, root: Path):
        self._configuration = configuration
        self._root = root
        self._texts: Dict[str, str] = {}
        self._blocks: Dict[Tuple[str, int], Block] = {}
        self._targets: Dict[str, List[str]] = defaultdict(list)
        self._read()

    def _text(self, path: str) -> str:
        if path not in self._texts:
            self._texts[path] = (self._root / path).read_text(encoding="utf-8")
        return self._texts[path]

    def _add(
        self, path: str, starts: List[Tuple[int, Optional[yaml.Node]]]
    ) -> None:
        for block in split(self._text(path), starts):
            self._blocks[(path, block.node.start_mark.line + 1)] = block

    def _read(self) -> None:
        self._appliances()
        for directory in LEGACY_DIRECTORIES.values():
            for path in sorted((self._root / directory).rglob("*.yaml")):
                self._legacy(path.relative_to(self._root).as_posix())
        for path in sorted((self._root / SCHEDULES_DIRECTORY).rglob("*.yaml")):
            self._schedule_comments(path.relative_to(self._root).as_posix())

    def _appliances(self) -> None:
        path = "appliances.yaml"
        starts: List[Tuple[int, Optional[yaml.Node]]] = []
        for node in _documents(self._root / path):
            for key, items in node.value:
                starts.append((key.start_mark.line, None))
                starts += [
                    (item.start_mark.line, item) for item in items.value
                ]
        self._add(path, starts)

    def _legacy(self, path: str) -> None:
        starts: List[Tuple[int, Optional[yaml.Node]]] = []
        for node in _documents(self._root / path):
            if isinstance(node, yaml.SequenceNode):
                starts += [(item.start_mark.line, item) for item in node.value]
            elif isinstance(node, yaml.MappingNode):
                starts += [(key.start_mark.line, key) for key, _ in node.value]
        self._add(path, starts)

    def _schedule_comments(self, path: str) -> None:
        """The comments of each ``!schedule``, by scheduler trigger."""
        starts: List[Tuple[int, Optional[yaml.Node]]] = []
        for node in _documents(self._root / path):
            if isinstance(node, yaml.SequenceNode):
                starts += [(item.start_mark.line, item) for item in node.value]
        for block in split(self._text(path), starts):
            trigger = next(
                (
                    value.value
                    for key, value in block.node.value
                    if key.value == "trigger"
                ),
                None,
            )
            comments = block.comments + [
                line for line in block.body if _is_comment(line)
            ]
            if trigger is not None and comments:
                self._targets[trigger] += [_comment(c, 2) for c in comments]

    def _block(self, source: Source) -> Block:
        block = self._blocks.get((source.path, source.line))
        if block is None:
            raise MigrationError("no item at {}".format(source))
        return block

    def _appliance_file(self, name: str) -> Optional[str]:
        appliance = self._configuration.appliance(name)
        if appliance is None:
            return None
        return "{}/{}/{}.yaml".format(
            APPLIANCES_DIRECTORY,
            _file_name(str(appliance.collection)),
            _file_name(appliance.name),
        )

    def _shared_file(self, kind: str, source: Source) -> str:
        legacy = LEGACY_DIRECTORIES[kind] + "/"
        path = (
            source.path[len(legacy) :]
            if source.path.startswith(legacy)
            else source.path
        )
        return "{}/{}".format(SHARED_DIRECTORY, path)

    def _reached(self, performers: Set[str]) -> Optional[str]:
        """The file of the one appliance the performers are for, if one."""
        appliances = set()
        for name in performers:
            performer = self._configuration.performer(name)
            if performer is not None:
                appliances.add(performer.for_appliance)
        if len(appliances) == 1:
            return self._appliance_file(appliances.pop())
        return None

    def _members(self, group: str) -> Set[str]:
        return {p.name for p in self._configuration.performers_in(group)}

    def _where(self, kind: str, resource: Any) -> str:
        if kind == Appliance.KIND:
            return self._appliance_file(resource.name) or ""
        if kind == Performer.KIND:
            found = self._appliance_file(resource.for_appliance)
        elif kind == Group.KIND:
            found = self._reached(self._members(resource.name))
        else:
            performers = set(resource.for_performers)
            for group in resource.for_groups:
                performers |= self._members(group)
            found = self._reached(performers)
        return found or self._shared_file(kind, resource.source)

    def _appliance(self, resource: Appliance) -> List[str]:
        block = self._block(resource.source)
        tag, comment, body = _item(self._text(resource.source.path), block)
        return self._head(block, Appliance.KIND, comment) + _insert(
            body,
            "name",
            [
                "  type: {}".format(_scalar(resource.type)),
                "  collection: {}".format(_scalar(resource.collection)),
            ],
        )

    def _performer(self, resource: Performer) -> List[str]:
        block = self._block(resource.source)
        _, comment, body = _item(self._text(resource.source.path), block)
        if resource.in_groups:
            body = _insert(
                body, "for appliance", _field("in groups", resource.in_groups)
            )
        for required in ("triggers", "commands"):
            if not _has(body, required):
                body = body + ["  {}: []".format(required)]
        return self._head(block, Performer.KIND, comment) + body

    def _group(self, resource: Group) -> List[str]:
        block = self._block(resource.source)
        text = self._text(resource.source.path)
        key = block.node
        name = text[key.start_mark.index : key.end_mark.index]
        inner = [_comment(line, 2) for line in block.body if _is_comment(line)]
        return (
            block.comments
            + ["- kind: group", "  name: {}".format(name)]
            + inner
        )

    def _schedule(self, resource: Schedule) -> List[str]:
        block = self._block(resource.source)
        tag, comment, body = _item(self._text(resource.source.path), block)
        lines = ["  type: {}".format(_scalar(resource.type))]
        lines += self._targets.get(resource.name, [])
        if resource.for_groups:
            lines += _field("for groups", resource.for_groups)
        if resource.for_performers:
            lines += _field("for performers", resource.for_performers)
        return self._head(block, Schedule.KIND, comment) + _insert(
            body, "name", lines
        )

    @staticmethod
    def _head(block: Block, kind: str, comment: str) -> List[str]:
        return block.comments + [
            "- kind: {}{}".format(kind, " " + comment if comment else "")
        ]

    def files(self) -> Dict[str, str]:
        """The new files' text, by path."""
        placed: Dict[str, List[Tuple[int, str, int, List[str]]]] = defaultdict(
            list
        )
        writers: Dict[str, Tuple[List[Any], Callable[[Any], List[str]]]] = {
            Appliance.KIND: (self._configuration.appliances, self._appliance),
            Performer.KIND: (self._configuration.performers, self._performer),
            Group.KIND: (self._configuration.groups, self._group),
            Schedule.KIND: (self._configuration.schedules, self._schedule),
        }
        for kind, (resources, write) in writers.items():
            for resource in resources:
                placed[self._where(kind, resource)].append(
                    (
                        _ORDER[kind],
                        resource.source.path,
                        resource.source.line,
                        write(resource),
                    )
                )
        return {
            path: "---\n"
            + "\n".join(
                "\n".join(lines) + "\n"
                for _, _, _, lines in sorted(items, key=lambda i: i[:3])
            )
            for path, items in sorted(placed.items())
        }
