# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl create appliance|group|schedule NAME``: add a new resource to the
configuration's files.

The resource is written as ``homectl apply`` writes a new one: in ``--into
FILE`` if given, else next to what it is for (a schedule in the file of
its first performer or group), else an appliance in
``appliances/<collection>/<name>.yaml``, a group or a schedule in
``shared/<name>.yaml``. A schedule's own fields are given with ``--set
FIELD=VALUE``, the value as YAML, tags included. A name already taken is
refused: ``homectl edit`` and ``homectl apply`` change what exists.
"""

import argparse
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, TextIO

import yaml

from home.cli import choices, landing, prompt, target
from home.configuration import Configuration
from home.configuration.dumper import dump
from home.configuration.loader import _Loader
from home.configuration.writer import Changes, WriteError


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "create",
        parents=[options],
        help="add a new appliance, group or schedule",
        description=__doc__.split("\n\n")[0].strip(),
    )
    kinds = parser.add_subparsers(dest="kind", metavar="KIND", required=True)

    appliance = _kind(kinds, options, "appliance", Appliance())
    appliance.add_argument(
        "--type", help="e.g. light.zone; asked for on a terminal"
    )
    appliance.add_argument(
        "--collection", help="e.g. Lights; asked for on a terminal"
    )

    group = _kind(kinds, options, "group", Group())
    group.add_argument("--description")

    schedule = _kind(kinds, options, "schedule", Schedule())
    schedule.add_argument(
        "--type", help="e.g. state.entering.delay; asked for on a terminal"
    )
    schedule.add_argument(
        "--group",
        action="append",
        default=[],
        metavar="GROUP",
        help="a group it sends to; repeat for more",
    )
    schedule.add_argument(
        "--performer",
        action="append",
        default=[],
        metavar="PERFORMER",
        help="a performer it sends to directly; repeat for more",
    )
    schedule.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="FIELD=VALUE",
        help="one of its type's fields, the value as YAML; repeat for more",
    )


def _kind(
    kinds: Any, options: argparse.ArgumentParser, name: str, creator: Any
) -> argparse.ArgumentParser:
    parser = kinds.add_parser(
        name, parents=[options], help="a new {}".format(name)
    )
    parser.add_argument("name", metavar="NAME")
    parser.add_argument(
        "--into", metavar="FILE", help="the file, in the configuration"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="show it, write nothing"
    )
    parser.set_defaults(run=creator.run)
    return parser


def field_values(settings: List[str]) -> Dict[str, Any]:
    """
    ``FIELD=VALUE`` settings as fields, each value read as YAML.

    >>> field_values(["and timeout expires=225",
    ...               "notify events=[ !switch.Event.Off ]"])
    {'and timeout expires': 225, 'notify events': [!switch.Event.Off '']}
    >>> field_values(["hour"])
    Traceback (most recent call last):
    ...
    ValueError: 'hour' isn't FIELD=VALUE

    A state named On or Off stays a name; only true and false are
    booleans:

    >>> field_values(["when appliance state became=On", "x=Off", "y=true"])
    {'when appliance state became': 'On', 'x': 'Off', 'y': True}

    A value that isn't YAML names its field and the forms that work, e.g.
    a tag written against a bracket, which swallows it:

    >>> field_values(["notify events=[!switch.Event.Off]"])
    Traceback (most recent call last):
    ...
    ValueError: --set 'notify events=…': the value isn't YAML. A list of events is written '[ !switch.Event.Off ]', with spaces around each tag, or '- !switch.Event.Off'; each more event is a comma and a space after it ('[ !a.Event.On, !b.Event.Off ]')
    """
    fields = {}
    for setting in settings:
        name, equal, value = setting.partition("=")
        if not equal or not name.strip():
            raise ValueError("{!r} isn't FIELD=VALUE".format(setting))
        try:
            fields[name.strip()] = yaml.load(value, Loader=_SettingLoader)
        except yaml.YAMLError:
            raise ValueError(
                "--set '{}=…': the value isn't YAML. A list of events is"
                " written '[ !switch.Event.Off ]', with spaces around each"
                " tag, or '- !switch.Event.Off'; each more event is a comma"
                " and a space after it ('[ !a.Event.On, !b.Event.Off ]')".format(
                    name.strip()
                )
            ) from None
    return fields


class _SettingLoader(_Loader):
    """
    Reads a ``--set`` value as YAML 1.2 does booleans: only true and false
    are, so On, Off, Yes and No, common state names, stay text.

    >>> yaml.load("On", Loader=_SettingLoader), yaml.load("false", Loader=_SettingLoader)
    ('On', False)
    """


_BOOL = "tag:yaml.org,2002:bool"
_SettingLoader.yaml_implicit_resolvers = {
    first: [(tag, pattern) for tag, pattern in resolvers if tag != _BOOL]
    for first, resolvers in _Loader.yaml_implicit_resolvers.items()
}
_SettingLoader.add_implicit_resolver(
    _BOOL, re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF")
)


class _Creator(ABC):
    """Creates one kind of resource."""

    KIND = ""

    @abstractmethod
    def document(self, arguments: argparse.Namespace) -> Dict[str, Any]:
        """The resource's fields other than kind and name."""

    def complete(
        self,
        arguments: argparse.Namespace,
        configuration: Configuration,
        asker: prompt.Asker,
    ) -> None:
        """Ask for the options the resource needs and weren't given.

        :raises prompt.Missing: for one that can't be asked for
        """

    def run(
        self, arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
    ) -> int:
        found = target.load_root(arguments, stderr)
        if found is None:
            return 1
        _, configuration, root = found
        if self._exists(configuration, arguments.name):
            stderr.write(
                "error: {} {!r} exists: homectl edit or homectl apply change"
                " it\n".format(self.KIND, arguments.name)
            )
            return 1
        into = landing.into(root, arguments.into, stderr)
        if into is None:
            return 1
        try:
            self.complete(arguments, configuration, prompt.asker(stderr))
            document = dict(kind=self.KIND, name=arguments.name)
            document.update(self.document(arguments))
            changes = Changes.of(root, dump(document), into or None)
        except (ValueError, yaml.YAMLError, WriteError) as error:
            stderr.write("error: {}\n".format(error))
            return 1
        return landing.land(
            changes, configuration, root, arguments.dry_run, stdout, stderr
        )

    def _exists(self, configuration: Configuration, name: str) -> bool:
        return getattr(configuration, self.KIND)(name) is not None


class Appliance(_Creator):
    KIND = "appliance"

    def complete(
        self,
        arguments: argparse.Namespace,
        configuration: Configuration,
        asker: prompt.Asker,
    ) -> None:
        if not arguments.type:
            arguments.type = asker.one(
                "--type", "the appliance's type", choices.appliance_types()
            )
        if not arguments.collection:
            arguments.collection = asker.one(
                "--collection",
                "its collection, one of these or a new one",
                choices.collections(configuration),
            )

    def document(self, arguments: argparse.Namespace) -> Dict[str, Any]:
        return {"type": arguments.type, "collection": arguments.collection}


class Group(_Creator):
    KIND = "group"

    def document(self, arguments: argparse.Namespace) -> Dict[str, Any]:
        if arguments.description is None:
            return {}
        return {"description": arguments.description}


class Schedule(_Creator):
    KIND = "schedule"

    def complete(
        self,
        arguments: argparse.Namespace,
        configuration: Configuration,
        asker: prompt.Asker,
    ) -> None:
        if not arguments.type:
            arguments.type = asker.one(
                "--type", "the schedule's type", choices.schedule_types()
            )

    def document(self, arguments: argparse.Namespace) -> Dict[str, Any]:
        document: Dict[str, Any] = {"type": arguments.type}
        if arguments.group:
            document["for groups"] = arguments.group
        if arguments.performer:
            document["for performers"] = arguments.performer
        document.update(field_values(arguments.set))
        return document
