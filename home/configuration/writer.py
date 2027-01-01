# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Write resources into the files of a configuration in resources
(:class:`~home.configuration.loader.Manifests`), changing only what
changed.

A resource that exists is rewritten where it is, field by field: a field
whose value didn't change keeps its text, comments included; a changed or
new field takes its text from the resource as given; a field it no longer
has goes, with the comments right above it. A new resource is written
where :class:`Placement` says, with its text as given.

>>> import tempfile, textwrap
>>> root = Path(tempfile.mkdtemp())
>>> _ = (root / "bagno.yaml").write_text(textwrap.dedent('''\\
...     ---
...     # the bathroom
...     - kind: appliance
...       name: luce bagno
...       type: light
...       collection: Lights
...       events: [ !switch.Event.Off ]  # off at start
... '''))
>>> changes = Changes.of(root, '''
... - kind: appliance
...   name: luce bagno
...   type: light
...   collection: Bathroom   # moved
...   events: [ !switch.Event.Off ]
... - kind: performer
...   name: comando luce bagno
...   for appliance: luce bagno
...   triggers: []
...   commands: []
... ''', None)
>>> [(c.kind, c.name, c.path, c.action) for c in changes.changed]
[('appliance', 'luce bagno', 'bagno.yaml', 'changed'), ('performer', 'comando luce bagno', 'bagno.yaml', 'added')]
>>> print(changes.files()["bagno.yaml"], end="")
---
# the bathroom
- kind: appliance
  name: luce bagno
  type: light
  collection: Bathroom   # moved
  events: [ !switch.Event.Off ]  # off at start
<BLANKLINE>
- kind: performer
  name: comando luce bagno
  for appliance: luce bagno
  triggers: []
  commands: []

An unchanged resource changes nothing:

>>> Changes.of(root, '''
... kind: appliance
... name: luce bagno
... type: light
... collection: Lights
... events: [ !switch.Event.Off ]
... ''', None).files()
{}
>>> import shutil
>>> shutil.rmtree(root)
"""

import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import yaml

from home.configuration.loader import NOT_RESOURCES, _Loader
from home.configuration.resource import Appliance, Group, Performer, Schedule

KINDS = (Appliance.KIND, Performer.KIND, Group.KIND, Schedule.KIND)

#: the fields a resource may leave out, with the value that means
DEFAULTS: Dict[str, Dict[str, Any]] = {
    Appliance.KIND: {"events": [], "events_disabled": []},
    Performer.KIND: {"in groups": []},
    Group.KIND: {"description": None},
    Schedule.KIND: {"for groups": [], "for performers": []},
}

#: the fields whose order means nothing
SETS = ("in groups", "for groups", "for performers")

#: the comments homectl get writes above a resource
_HEADER = re.compile(r"^# (source: .*|.+\.yaml:\d+)$")
APPLIANCES_DIRECTORY = "appliances"
SHARED_DIRECTORY = "shared"


class WriteError(Exception):
    """A resource that can't be written."""


@dataclass
class Item:
    """
    A resource as written in some YAML text: its mapping node, the text it
    is in, and whether it is an item of a list (``- kind: …``) or a
    document of its own.
    """

    kind: str
    name: str
    node: yaml.MappingNode
    text: str
    data: Dict[str, Any]
    in_list: bool

    def value(self, name: str) -> Any:
        """
        A field's value, as it compares: a field left out is its default,
        and a list of names is a set.

        >>> item = next(items("kind: schedule\\nname: x\\nfor groups: [b, a]", "t"))
        >>> item.value("for groups"), item.value("for performers")
        (['a', 'b'], [])
        """
        value = self.data.get(name, DEFAULTS[self.kind].get(name))
        if name in SETS and isinstance(value, list):
            return sorted(value, key=str)
        return value

    def same(self, other: "Item") -> bool:
        """Whether other has the same fields, as they compare."""
        names = set(self.data) | set(other.data)
        return all(self.value(name) == other.value(name) for name in names)

    def fields(self) -> List[Tuple[yaml.Node, yaml.Node]]:
        """The (key, value) nodes of the fields other than kind and name."""
        return [
            (key, value)
            for key, value in self.node.value
            if key.value not in ("kind", "name")
        ]

    def field_text(self, key: yaml.Node, column: int) -> str:
        """A field's text, from its key to the end of its value's last
        line, indented to column."""
        start = _line_start(self.text, key.start_mark.index)
        end = _line_end(self.text, _last(key, self.node))
        return _reindent(self.text[start:end], key.start_mark.column, column)

    def resource_text(self) -> str:
        """The whole resource as a list item at column 0, with the
        comments right above it."""
        first = self.node.value[0][0]
        start = _comments_above(
            self.text, _line_start(self.text, first.start_mark.index)
        )
        end = _line_end(self.text, _last(self.node.value[-1][0], self.node))
        text = "".join(
            line
            for line in self.text[start:end].splitlines(keepends=True)
            if not _HEADER.match(line.strip())
        )
        if self.in_list:
            # from the dash, which is two columns before the first key
            return _reindent(text, first.start_mark.column - 2, 0)
        lines = _reindent(text, first.start_mark.column, 0).splitlines(
            keepends=True
        )
        keys = [
            i
            for i, line in enumerate(lines)
            if not line.lstrip().startswith("#")
        ]
        return "".join(
            ("- " if i == keys[0] else "  " if line.strip() else "") + line
            for i, line in enumerate(lines)
        )


def _line_start(text: str, index: int) -> int:
    return text.rfind("\n", 0, index) + 1


def _line_end(text: str, index: int) -> int:
    end = text.find("\n", index)
    return len(text) if end < 0 else end + 1


def _comments_above(text: str, start: int) -> int:
    """Where the comment lines right above a line start."""
    while start > 0:
        previous = _line_start(text, start - 1)
        if not text[previous:start].lstrip().startswith("#"):
            break
        start = previous
    return start


def _last(key: yaml.Node, mapping: yaml.MappingNode) -> int:
    """Where the value of key, in mapping, has its last character."""
    value = next(v for k, v in mapping.value if k is key)
    return _end(value)


def _end(node: yaml.Node) -> int:
    if (
        not isinstance(node, yaml.CollectionNode)
        or node.flow_style
        or not node.value
    ):
        return node.end_mark.index - 1
    if isinstance(node, yaml.MappingNode):
        return _end(node.value[-1][1])
    return _end(node.value[-1])


def _reindent(text: str, old: int, new: int) -> str:
    """text, whose first line is at column old, at column new: each line
    moves by the same amount; a comment less indented goes to new."""
    lines = []
    for line in text.splitlines(keepends=True):
        if not line.strip():
            lines.append(line)
        elif line[:old].strip():
            raise WriteError("a line out of its resource: {!r}".format(line))
        elif len(line) - len(line.lstrip(" ")) >= old:
            lines.append(" " * new + line[old:])
        else:
            lines.append(" " * new + line.lstrip(" "))
    return "".join(lines)


def items(text: str, label: str) -> Iterator[Item]:
    """The resources in some YAML text: documents that are a resource, or
    a list of resources."""
    loader = _Loader(text)
    try:
        while loader.check_node():
            node = loader.get_node()
            if isinstance(node, yaml.SequenceNode):
                for item in node.value:
                    yield _item(loader, item, text, label, True)
            elif node is not None and node.tag != _NULL:
                yield _item(loader, node, text, label, False)
    except yaml.YAMLError as error:
        raise WriteError("{}: not YAML: {}".format(label, error))
    finally:
        loader.dispose()


def _item(
    loader: _Loader, node: yaml.Node, text: str, label: str, in_list: bool
) -> Item:
    where = "{}:{}".format(label, node.start_mark.line + 1)
    if not isinstance(node, yaml.MappingNode) or not node.value:
        raise WriteError("{}: not a resource".format(where))
    data = loader.construct_mapping(node, deep=True)  # type: ignore
    kind, name = data.get("kind"), data.get("name")
    if kind not in KINDS or not isinstance(name, str):
        raise WriteError(
            "{}: a resource needs a kind ({}) and a name".format(
                where, ", ".join(KINDS)
            )
        )
    return Item(
        kind, name, node, text, {str(k): v for k, v in data.items()}, in_list
    )


def _file_name(name: str) -> str:
    return name.replace("/", "-").strip()


@dataclass
class Change:
    """One resource written: changed where it was, added, or deleted."""

    kind: str
    name: str
    path: str
    action: str
    #: the resource as it is to be, unless it is deleted
    given: Optional[Item]
    #: the resource as written today, when it exists
    current: Optional[Item] = None


@dataclass
class Trimmed(Change):
    """A resource with names taken out of some of its list fields."""

    #: the new value of each list field; an empty list leaves it out
    lists: Dict[str, List[str]] = field(default_factory=dict)


@dataclass
class Extended(Change):
    """A resource with a name added to one of its list fields."""

    field_name: str = ""
    added: str = ""


@dataclass
class Appended(Change):
    """A resource with an entry, such as a protocol trigger, added at the
    end of one of its list fields."""

    field_name: str = ""
    #: the entry as YAML, without its dash
    entry: str = ""


@dataclass
class Removed(Change):
    """A resource with one entry taken out of one of its list fields."""

    field_name: str = ""
    index: int = 0


@dataclass
class Set(Change):
    """A resource with one plain field set, such as a performer's
    ``role``: written again where it is, or added after ``name``."""

    field_name: str = ""
    value: str = ""


class Placement:
    """
    Where a new resource goes:

    1. ``into``, when given;
    2. else next to what it is for: a performer in its appliance's file, a
       schedule in the file of the first performer, or else the first
       group, it reaches;
    3. else an appliance in ``appliances/<collection>/<name>.yaml``, a
       group or a schedule in ``shared/<name>.yaml``.

    >>> placement = Placement({("appliance", "luce"): "luci/luce.yaml"}, None)
    >>> placement.path("performer", {"for appliance": "luce"})
    'luci/luce.yaml'
    >>> placement.path("appliance", {"name": "radio", "collection": "Sound"})
    'appliances/Sound/radio.yaml'
    >>> placement.path("schedule", {"name": "sera", "for groups": ["luci"]})
    'shared/sera.yaml'
    >>> Placement({}, "mine.yaml").path("group", {"name": "luci"})
    'mine.yaml'
    """

    def __init__(self, where: Dict[Tuple[str, str], str], into: Optional[str]):
        """
        :param where: the file of each resource, by kind and name: those
            that exist, and the new ones placed so far
        :param into: the file new resources go to, if any
        """
        self._where = where
        self._into = into

    def path(self, kind: str, data: Dict[str, Any]) -> str:
        if self._into:
            return self._into
        found = None
        if kind == Performer.KIND:
            found = self._where.get(
                (Appliance.KIND, data.get("for appliance"))
            )
        elif kind == Schedule.KIND:
            for performer in data.get("for performers") or []:
                found = found or self._where.get((Performer.KIND, performer))
            for group in data.get("for groups") or []:
                found = found or self._where.get((Group.KIND, group))
        if found:
            return found
        if kind == Appliance.KIND:
            return "{}/{}/{}.yaml".format(
                APPLIANCES_DIRECTORY,
                _file_name(str(data.get("collection"))),
                _file_name(data["name"]),
            )
        return "{}/{}.yaml".format(SHARED_DIRECTORY, _file_name(data["name"]))


@dataclass
class Changes:
    """The resources given, against the files of a configuration."""

    root: Path
    changed: List[Change] = field(default_factory=list)
    texts: Dict[str, str] = field(default_factory=dict)

    def _current(self) -> Dict[Tuple[str, str], Tuple[str, Item]]:
        """Read the configuration's files: each resource, with its file."""
        current: Dict[Tuple[str, str], Tuple[str, Item]] = {}
        for file in sorted(self.root.rglob("*.yaml")):
            relative = file.relative_to(self.root).as_posix()
            if relative in NOT_RESOURCES:
                continue
            text = file.read_text(encoding="utf-8")
            self.texts[relative] = text
            for item in items(text, relative):
                current[(item.kind, item.name)] = (relative, item)
        return current

    @classmethod
    def of(cls, root: Path, given: str, into: Optional[str]) -> "Changes":
        """
        :param root: the configuration directory
        :param given: YAML text with the resources to write
        :param into: the file, relative to root, new resources go to
        """
        changes = cls(root)
        current = changes._current()
        where = {key: path for key, (path, _) in current.items()}
        placement = Placement(where, into)
        seen = set()
        for item in items(given, "input"):
            key = (item.kind, item.name)
            if key in seen:
                raise WriteError("{} {!r} is given twice".format(*key))
            seen.add(key)
            if key in current:
                path, existing = current[key]
                if not existing.same(item):
                    changes.changed.append(
                        Change(
                            item.kind,
                            item.name,
                            path,
                            "changed",
                            item,
                            existing,
                        )
                    )
            else:
                path = placement.path(item.kind, item.data)
                where[key] = path
                changes.changed.append(
                    Change(item.kind, item.name, path, "added", item)
                )
        return changes

    @classmethod
    def deleting(
        cls,
        root: Path,
        deleted: List[Tuple[str, str]],
        trimmed: Dict[Tuple[str, str], Dict[str, List[str]]],
    ) -> "Changes":
        """
        :param root: the configuration directory
        :param deleted: the resources to delete, by kind and name
        :param trimmed: the new value of list fields (``in groups``, ``for
            groups``, ``for performers``), by resource; an empty list
            leaves the field out
        """
        changes = cls(root)
        current = changes._current()
        for key in deleted:
            if key not in current:
                raise WriteError(
                    "{} {!r} isn't written in {}".format(*key, root)
                )
            path, item = current[key]
            changes.changed.append(
                Change(item.kind, item.name, path, "deleted", None, item)
            )
        for key, lists in trimmed.items():
            path, item = current[key]
            changes.changed.append(
                Trimmed(
                    item.kind, item.name, path, "changed", None, item, lists
                )
            )
        return changes

    @classmethod
    def extending(
        cls, root: Path, kind: str, name: str, field_name: str, added: str
    ) -> "Changes":
        """
        :param root: the configuration directory
        :param kind: the kind of the resource to change
        :param name: its name
        :param field_name: its list field (``in groups``, ``for groups``,
            ``for performers``)
        :param added: the name to add to the list
        """
        changes = cls(root)
        path, item = changes._written(kind, name)
        changes.changed.append(
            Extended(
                kind, name, path, "changed", None, item, field_name, added
            )
        )
        return changes

    @classmethod
    def appending(
        cls, root: Path, kind: str, name: str, field_name: str, entry: str
    ) -> "Changes":
        """
        :param root: the configuration directory
        :param kind: the kind of the resource to change
        :param name: its name
        :param field_name: its list field (``triggers``, ``commands``)
        :param entry: the entry to add at its end, as YAML without the dash
        """
        changes = cls(root)
        path, item = changes._written(kind, name)
        changes.changed.append(
            Appended(
                kind, name, path, "changed", None, item, field_name, entry
            )
        )
        return changes

    @classmethod
    def removing(
        cls, root: Path, kind: str, name: str, field_name: str, index: int
    ) -> "Changes":
        """
        :param root: the configuration directory
        :param kind: the kind of the resource to change
        :param name: its name
        :param field_name: its list field (``triggers``, ``commands``)
        :param index: the position of the entry to take out, from 0
        """
        changes = cls(root)
        path, item = changes._written(kind, name)
        changes.changed.append(
            Removed(kind, name, path, "changed", None, item, field_name, index)
        )
        return changes

    @classmethod
    def setting(
        cls, root: Path, kind: str, field_name: str, values: Dict[str, str]
    ) -> "Changes":
        """
        :param root: the configuration directory
        :param kind: the kind of the resources to change
        :param field_name: their plain field (``role``)
        :param values: the value to set, by resource name
        """
        changes = cls(root)
        for name, value in values.items():
            path, item = changes._written(kind, name)
            changes.changed.append(
                Set(kind, name, path, "changed", None, item, field_name, value)
            )
        return changes

    def _written(self, kind: str, name: str) -> Tuple[str, Item]:
        """The file of a resource, and the resource as written there."""
        current = self._current()
        if (kind, name) not in current:
            raise WriteError(
                "{} {!r} isn't written in {}".format(kind, name, self.root)
            )
        return current[(kind, name)]

    def files(self) -> Dict[str, Optional[str]]:
        """The new text of each file that changes, by path: None for a
        file left without resources, which goes."""
        edits: Dict[str, List[Tuple[int, int, str]]] = {}
        added: Dict[str, List[str]] = {}
        for change in self.changed:
            if change.current is None:
                assert change.given is not None
                added.setdefault(change.path, []).append(
                    change.given.resource_text()
                )
            elif isinstance(change, Extended):
                edits.setdefault(change.path, []).append(
                    _extension(change.current, change.field_name, change.added)
                )
            elif isinstance(change, Appended):
                edits.setdefault(change.path, []).append(
                    _appended(change.current, change.field_name, change.entry)
                )
            elif isinstance(change, Set):
                edits.setdefault(change.path, []).append(
                    _set(change.current, change.field_name, change.value)
                )
            elif isinstance(change, Removed):
                edits.setdefault(change.path, []).append(
                    _removal(change.current, change.field_name, change.index)
                )
            elif isinstance(change, Trimmed):
                edits.setdefault(change.path, []).extend(
                    _trim_edits(change.current, change.lists)
                )
            elif change.given is None:
                edits.setdefault(change.path, []).append(
                    _deletion(change.current)
                )
            else:
                edits.setdefault(change.path, []).extend(
                    _field_edits(change.current, change.given)
                )
        texts: Dict[str, Optional[str]] = {}
        for path in sorted(set(edits) | set(added)):
            text = self.texts.get(path, "")
            for start, end, replacement in sorted(
                edits.get(path, []), reverse=True
            ):
                text = text[:start] + replacement + text[end:]
            for resource in added.get(path, []):
                text = _append(text, resource)
            text = _without_empty_documents(text)
            texts[path] = (
                text if any(True for _ in items(text, path)) else None
            )
        return texts

    def write(self) -> List[str]:
        """Write the files that change, each through a temporary file
        renamed over it, and remove those left without resources; return
        their paths."""
        files = self.files()
        for path, text in files.items():
            target = self.root / path
            if text is None:
                target.unlink()
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            handle, temporary = tempfile.mkstemp(
                dir=target.parent, suffix=".tmp"
            )
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(text)
            os.replace(temporary, target)
        return sorted(files)


def _field_edits(current: Item, given: Item) -> List[Tuple[int, int, str]]:
    """The edits turning current's fields into given's, as (start, end,
    new text) in current's text."""
    column = current.node.value[0][0].start_mark.column
    old = {key.value: (key, value) for key, value in current.fields()}
    new = {key.value: key for key, _ in given.fields()}
    edits = []
    for name, (key, _) in old.items():
        start = _line_start(current.text, key.start_mark.index)
        end = _line_end(current.text, _last(key, current.node))
        if current.value(name) == given.value(name):
            continue
        if name not in new:
            edits.append((_comments_above(current.text, start), end, ""))
        else:
            edits.append((start, end, given.field_text(new[name], column)))
    last = current.node.value[-1][0]
    after = _line_end(current.text, _last(last, current.node))
    added = "".join(
        given.field_text(key, column)
        for name, key in new.items()
        if name not in old and current.value(name) != given.value(name)
    )
    if added:
        edits.append((after, after, added))
    return edits


def _plain(name: str) -> str:
    """
    A name as written in a flow list: plain when YAML allows it.

    >>> _plain("luci"), _plain("on: off")
    ('luci', "'on: off'")
    """
    return yaml.safe_dump([name], default_flow_style=True, width=1000).strip()[
        1:-1
    ]


def _extension(
    current: Item, field_name: str, added: str
) -> Tuple[int, int, str]:
    """
    The edit adding a name to a list field, in its own style: a block list
    gets a line like its last one, a flow list is written again with the
    name at its end, and a missing field is added as a flow list.
    """
    text = current.text
    for key, value in current.fields():
        if key.value != field_name:
            continue
        if (
            isinstance(value, yaml.SequenceNode)
            and value.value
            and not value.flow_style
        ):
            last = value.value[-1]
            start = _line_start(text, last.start_mark.index)
            end = _line_end(text, _end(last))
            prefix = text[start : last.start_mark.index]
            return (end, end, "{}{}\n".format(prefix, _plain(added)))
        entries = (
            value.value if isinstance(value, yaml.SequenceNode) else [value]
        )
        written = [
            text[e.start_mark.index : e.end_mark.index]
            for e in entries
            if e.value not in ("", None) and e.tag != _NULL
        ]
        return (
            value.start_mark.index,
            value.end_mark.index,
            "[{}]".format(", ".join(written + [_plain(added)])),
        )
    column = current.node.value[0][0].start_mark.column
    after = _line_end(text, _last(current.node.value[-1][0], current.node))
    return (
        after,
        after,
        "{}{}: [{}]\n".format(" " * column, field_name, _plain(added)),
    )


def _set(current: Item, field_name: str, value: str) -> Tuple[int, int, str]:
    r"""
    The edit setting a plain field: its value written again, or, when the
    field is missing, a line after the ``name`` field's.

    >>> def edited(text):
    ...     (item,) = items(text, "a")
    ...     start, end, new = _set(item, "role", "main")
    ...     return (text[:start] + new + text[end:]).splitlines()
    >>> edited("- kind: performer\n  name: p\n  commands: []\n")
    ['- kind: performer', '  name: p', '  role: main', '  commands: []']
    >>> edited("kind: performer\nname: p\nrole: input\n")
    ['kind: performer', 'name: p', 'role: main']
    """
    text = current.text
    for key, node in current.fields():
        if key.value == field_name:
            return (node.start_mark.index, node.end_mark.index, _plain(value))
    column = current.node.value[0][0].start_mark.column
    (name,) = [key for key, _ in current.node.value if key.value == "name"]
    after = _line_end(text, _last(name, current.node))
    return (
        after,
        after,
        "{}{}: {}\n".format(" " * column, field_name, _plain(value)),
    )


def _entry_lines(prefix: str, entry: str) -> str:
    r"""
    A list entry's lines, the first after the prefix (its indent and
    dash), the others under it.

    >>> print(_entry_lines("    - ", "!a\nb: [c]\n"), end="")
        - !a
          b: [c]
    """
    first, *others = entry.rstrip("\n").split("\n")
    indent = " " * len(prefix)
    return (
        prefix
        + first
        + "\n"
        + "".join(indent + line + "\n" for line in others)
    )


def _appended(
    current: Item, field_name: str, entry: str
) -> Tuple[int, int, str]:
    """
    The edit adding an entry at the end of a block list field: indented
    and dashed as its last entry. An empty list (``[]``) becomes a block
    list, keeping the comment on its line, and a missing field is added.

    :raises WriteError: for a flow list with entries
    """
    text = current.text
    for key, value in current.fields():
        if key.value != field_name:
            continue
        if isinstance(value, yaml.SequenceNode) and value.value:
            if value.flow_style:
                raise WriteError(
                    "{} {!r}: its {} is a flow list, write it as a block"
                    " list first".format(
                        current.kind, current.name, field_name
                    )
                )
            last = value.value[-1]
            start = _line_start(text, last.start_mark.index)
            end = _line_end(text, _end(last))
            prefix = text[start : last.start_mark.index]
            return (end, end, _entry_lines(prefix, entry))
        if value.tag == _NULL:
            end = _line_end(text, key.end_mark.index)
            comment = ""
        else:
            end = _line_end(text, _end(value))
            comment = text[value.end_mark.index : end].rstrip("\n")
        prefix = " " * (key.start_mark.column + 2) + "- "
        return (
            key.end_mark.index,
            end,
            ":" + comment + "\n" + _entry_lines(prefix, entry),
        )
    column = current.node.value[0][0].start_mark.column
    after = _line_end(text, _last(current.node.value[-1][0], current.node))
    return (
        after,
        after,
        "{}{}:\n{}".format(
            " " * column,
            field_name,
            _entry_lines(" " * (column + 2) + "- ", entry),
        ),
    )


def _removal(
    current: Item, field_name: str, index: int
) -> Tuple[int, int, str]:
    """
    The edit taking one entry out of a list field, with the comment lines
    right above it. The last one leaves the field as ``[]``.
    """
    text = current.text
    for key, value in current.fields():
        if key.value != field_name:
            continue
        if not isinstance(value, yaml.SequenceNode) or not (
            0 <= index < len(value.value)
        ):
            break
        entries = value.value
        if len(entries) == 1:
            end = _line_end(text, _end(value))
            return (key.end_mark.index, end, ": []\n")
        if value.flow_style:
            written = [
                text[e.start_mark.index : e.end_mark.index]
                for i, e in enumerate(entries)
                if i != index
            ]
            return (
                value.start_mark.index,
                value.end_mark.index,
                "[{}]".format(", ".join(written)),
            )
        entry = entries[index]
        start = _line_start(text, entry.start_mark.index)
        return (_comments_above(text, start), _line_end(text, _end(entry)), "")
    raise WriteError(
        "{} {!r} has no entry {} in its {}".format(
            current.kind, current.name, index, field_name
        )
    )


def _trim_edits(
    current: Item, lists: Dict[str, List[str]]
) -> List[Tuple[int, int, str]]:
    """
    The edits leaving in each list field only the names kept, in its own
    style: a block list loses the lines of the others, a flow list is
    written again with the names kept. A list left empty goes, with the
    comments right above it.
    """
    text = current.text
    edits = []
    for key, value in current.fields():
        if key.value not in lists:
            continue
        kept = lists[key.value]
        start = _line_start(text, key.start_mark.index)
        end = _line_end(text, _last(key, current.node))
        if not kept:
            edits.append((_comments_above(text, start), end, ""))
        elif isinstance(value, yaml.SequenceNode) and not value.flow_style:
            edits += [
                (
                    _line_start(text, entry.start_mark.index),
                    _line_end(text, _end(entry)),
                    "",
                )
                for entry in value.value
                if entry.value not in kept
            ]
        else:
            entries = (
                value.value
                if isinstance(value, yaml.SequenceNode)
                else [value]
            )
            written = [
                text[e.start_mark.index : e.end_mark.index]
                for e in entries
                if e.value in kept
            ]
            edits.append(
                (
                    value.start_mark.index,
                    value.end_mark.index,
                    "[{}]".format(", ".join(written)),
                )
            )
    return edits


_NULL = "tag:yaml.org,2002:null"


def _without_empty_documents(text: str) -> str:
    """
    text without the ``---`` of documents left empty, which the loader
    would report as not resources: a ``---`` followed by nothing but blank
    lines and comments before the next ``---`` or the end.

    >>> print(_without_empty_documents("---\\n# a\\n---\\n- kind: group\\n"), end="")
    # a
    ---
    - kind: group
    >>> _without_empty_documents("---\\n\\n")
    '\\n'
    """
    lines = text.splitlines(keepends=True)
    kept = []
    for number, line in enumerate(lines):
        if line.rstrip() == "---":
            following = [
                later.strip()
                for later in lines[number + 1 :]
                if later.strip() and not later.lstrip().startswith("#")
            ]
            if not following or following[0] == "---":
                continue
        kept.append(line)
    return "".join(kept)


def _deletion(current: Item) -> Tuple[int, int, str]:
    """The edit taking a resource out of its text, with the comments right
    above it and one blank line around it."""
    text = current.text
    first = current.node.value[0][0]
    start = _comments_above(text, _line_start(text, first.start_mark.index))
    end = _line_end(text, _last(current.node.value[-1][0], current.node))
    if text[end : end + 1] == "\n":
        end += 1
    elif start > 0 and not text[_line_start(text, start - 1) : start].strip():
        start = _line_start(text, start - 1)
    return (start, end, "")


def _append(text: str, resource: str) -> str:
    """text with resource appended: to its list, or as a new document
    when its last document isn't one."""
    if not text.strip():
        return "---\n" + resource
    if not text.endswith("\n"):
        text += "\n"
    documents = list(yaml.compose_all(text, Loader=_Loader))
    if documents and isinstance(documents[-1], yaml.SequenceNode):
        return text + "\n" + resource
    return text + "---\n" + resource
