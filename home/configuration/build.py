# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
Build a home from the resources of a :class:`Configuration`.

Reading (:mod:`home.configuration.loader`) keeps tagged values as
:class:`Tagged`; building turns each one into its object, with the
registries of automate-home and of the plugins imported:

- an event, e.g. ``!home.appliance.light.event.forced.Event.On``;
- appliance data, e.g. ``!event.Float {value: 19.0}``;
- a protocol message, e.g. ``!knx_plugin.trigger.dpt_switch.On {...}``,
  made with its ``make_from_yaml``;
- a sun ``!Position``;
- ``!address`` and ``!secret``, looked up in ``addresses.yaml`` and
  ``secrets.yaml``.
"""

import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import home
from home.builder.scheduler.trigger import registry as trigger_registry
from home.builder.values import (
    ADDRESSES_FILE_NAME,
    SECRETS_FILE_NAME,
    Given,
    Values,
)
from home.configuration.configuration import Configuration
from home.configuration.resource import Performer, Role, Source, Tagged
from home.my_home import MyHome

#: the class of the performer built for each role: a performer without
#: one, while the configuration is migrated, is a plain Performer
_CLASSES = {
    None: home.Performer,
    Role.INPUT: home.performer.Input,
    Role.MAIN: home.performer.Main,
    Role.ACTION: home.performer.Action,
}


class _Empty(home.appliance.State):
    def init_callables(self):
        pass

    @property
    def forced_enum(self):
        return home.Event


class Unknown(home.appliance.Appliance):
    """The appliance of a performer whose appliance doesn't exist."""

    def _init_state(self):
        return _Empty()


class BuildError(Exception):
    """A resource that can't be built, where it is written."""

    def __init__(self, source: Source, message: str):
        super().__init__("{}: {}".format(source, message))
        self.source = source
        self.message = message


def _attribute(root: Any, dotted: str) -> Any:
    """The object at a dotted path from root, a module or a mapping."""
    space = root
    for name in dotted.split("."):
        try:
            space = getattr(space, name)
        except AttributeError:
            space = space[name]
    return space


class Resolver(object):
    """
    Turns tagged values into the objects their tags name.

    >>> import tempfile
    >>> root = Path(tempfile.mkdtemp())
    >>> _ = (root / "addresses.yaml").write_text("knx: {luce_cucina: 0x0E51}")
    >>> resolver = Resolver(root)

    An event, appliance data and an address, wherever they are in a
    value:

    >>> resolver.resolve(
    ...     {
    ...         "events": [
    ...             Tagged("home.event.presence.Event.On", ""),
    ...             Tagged("event.Int", {"value": 3}),
    ...         ],
    ...         "addresses": [Tagged("address", "knx.luce_cucina")],
    ...     }
    ... )
    {'events': [<Event.On: 'On'>, An abstract int event: 3], 'addresses': [3665]}

    A tag nothing builds, or a value that isn't there, is an error:

    >>> resolver.resolve(Tagged("address", "knx.luce_bagno"))
    Traceback (most recent call last):
    ...
    LookupError: !address knx.luce_bagno: no such key in ...addresses.yaml
    >>> resolver.resolve(Tagged("secret", "latitude"))
    Traceback (most recent call last):
    ...
    LookupError: !secret needs ...secrets.yaml, which doesn't exist
    >>> import shutil
    >>> shutil.rmtree(root)
    """

    def __init__(self, root: Path):
        """
        :param root: the configuration directory, holding the values of
            ``!address`` and ``!secret``
        """
        self._values = {
            "address": Values(
                "!address", os.path.join(root, ADDRESSES_FILE_NAME)
            ),
            "secret": Values("!secret", os.path.join(root, SECRETS_FILE_NAME)),
        }

    def resolve(self, value: Any) -> Any:
        """
        The value with every tagged value in it built.

        :raises LookupError: for a tag nothing builds or a missing value
        """
        if isinstance(value, Tagged):
            return self._build(value.tag, self.resolve(value.value))
        if isinstance(value, dict):
            return {key: self.resolve(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.resolve(item) for item in value]
        return value

    def _build(self, tag: str, value: Any) -> Any:
        if tag in self._values:
            return self._values[tag].get(value)
        if tag in home.event.registry:
            return _attribute(sys.modules, tag)
        if tag in home.appliance.data.registry:
            return _attribute(home.appliance, tag)(**value)
        if tag in home.protocol.message.registry:
            return _attribute(sys.modules, tag).make_from_yaml(**value)
        if tag == "Position":
            return home.scheduler.trigger.sun.Position(**value)
        raise LookupError("nothing builds !{}".format(tag))


class PlaceholderSecrets(Resolver):
    """
    A resolver giving every ``!secret`` the same placeholder, for a home
    built to be read: who sends what to whom doesn't depend on a secret
    (today the sun triggers' latitude and longitude).

    >>> import tempfile
    >>> root = Path(tempfile.mkdtemp())
    >>> PlaceholderSecrets(root).resolve(Tagged("secret", "latitude"))
    0.0
    >>> root.rmdir()
    """

    PLACEHOLDER = 0.0

    def _build(self, tag: str, value: Any) -> Any:
        if tag == "secret":
            return self.PLACEHOLDER
        return super(PlaceholderSecrets, self)._build(tag, value)


class PublishedResolver(Resolver):
    """
    A resolver for the configuration a node published: ``!address`` from
    the addresses it published, ``!secret`` from a ``secrets.yaml``, as
    secrets aren't published.

    >>> import tempfile
    >>> secrets = Path(tempfile.mkdtemp())
    >>> _ = (secrets / "secrets.yaml").write_text("latitude: 45.5")
    >>> resolver = PublishedResolver({"knx": {"luce": 3641}}, "config:brain",
    ...                              secrets)
    >>> resolver.resolve([Tagged("address", "knx.luce"),
    ...                   Tagged("secret", "latitude")])
    [3641, 45.5]
    >>> import shutil
    >>> shutil.rmtree(secrets)
    """

    def __init__(self, addresses: Dict[str, Any], where: str, secrets: Path):
        """
        :param addresses: the addresses the node published
        :param where: where they come from, for messages (its Redis key)
        :param secrets: the directory holding ``secrets.yaml``
        """
        self._values = {
            "address": Given("!address", addresses, where),
            "secret": Values(
                "!secret", os.path.join(secrets, SECRETS_FILE_NAME)
            ),
        }


class PublishedPlaceholderSecrets(Resolver):
    """
    A resolver for the configuration a node published, giving every
    ``!secret`` a placeholder: for a home built to be shown, not run.

    >>> resolver = PublishedPlaceholderSecrets({"knx": {"luce": 3641}},
    ...                                        "config:brain")
    >>> resolver.resolve([Tagged("address", "knx.luce"),
    ...                   Tagged("secret", "latitude")])
    [3641, 0.0]
    """

    def __init__(self, addresses: Dict[str, Any], where: str):
        """
        :param addresses: the addresses the node published
        :param where: where they come from, for messages (its Redis key)
        """
        self._values = {"address": Given("!address", addresses, where)}

    def _build(self, tag: str, value: Any) -> Any:
        if tag == "secret":
            return PlaceholderSecrets.PLACEHOLDER
        return super(PublishedPlaceholderSecrets, self)._build(tag, value)


class Home(MyHome):
    """
    A home built from a :class:`Configuration`.

    The problems of the configuration are logged, and the home is built
    as the builders of :mod:`home.builder` built it: a performer for an
    appliance that doesn't exist gets an unknown appliance and does
    nothing, and so does a performer whose commands or triggers can't be
    built, e.g. because its plugin isn't imported (it is logged); a
    reference to a group or performer that doesn't exist reaches nothing.
    An appliance or a schedule that can't be built raises
    :class:`BuildError`.
    """

    def __init__(self, configuration: Configuration, root: Path):
        """
        :param configuration: the resources to build
        :param root: the configuration directory
        """
        self._configuration = configuration
        self._resolver = self._resolver_for(root)
        self._logger = logging.getLogger(__name__)
        for problem in configuration.problems:
            self._logger.error(str(problem))
        super(Home, self).__init__()

    def _resolver_for(self, root: Path) -> Resolver:
        return Resolver(root)

    @property
    def configuration(self) -> Configuration:
        """What the home is built from: the resources as written, with
        their sources."""
        return self._configuration

    def _resolve(self, source: Source, value: Any) -> Any:
        try:
            return self._resolver.resolve(value)
        except (LookupError, TypeError) as error:
            raise BuildError(source, str(error)) from error

    def _build_appliances(self) -> home.appliance.Collection:
        collections: Dict[str, List[home.appliance.Appliance]] = {}
        for resource in self._configuration.appliances:
            try:
                klass = _attribute(
                    home.appliance, resource.type + ".Appliance"
                )
            except (AttributeError, KeyError, TypeError) as error:
                raise BuildError(
                    resource.source,
                    "no appliance type {!r}".format(resource.type),
                ) from error
            appliance = klass(
                resource.name,
                self._resolve(resource.source, resource.events),
                self._resolve(resource.source, resource.events_disabled),
            )
            collections.setdefault(resource.collection, []).append(appliance)
        # Collection indexes the appliances it is given, not those
        # appended later.
        appliances = home.appliance.Collection()
        for name, collection in collections.items():
            appliances[name] = collection
        return appliances

    def _build_performers(self) -> List[home.Performer]:
        performers = []
        for resource in self._configuration.performers:
            try:
                appliance = self._appliances.find(resource.for_appliance)
            except KeyError:
                # It does nothing: no commands, no triggers.
                performers.append(
                    home.Performer(resource.name, Unknown("appliance"), [], [])
                )
                continue
            performers.append(self._performer(resource, appliance))
        return performers

    def _performer(
        self, resource: Performer, appliance: home.appliance.Appliance
    ) -> home.Performer:
        """The performer with its commands and triggers built. One that
        can't be built (e.g. its plugin isn't imported) is logged and does
        nothing."""
        klass = _CLASSES[resource.role]
        try:
            return klass(
                resource.name,
                appliance,
                self._resolve(resource.source, resource.commands),
                self._resolve(resource.source, resource.triggers),
            )
        except BuildError as error:
            self._failed(error)
            return klass(resource.name, appliance, [], [])

    def _failed(self, error: BuildError) -> None:
        """A performer or a schedule that can't be built, and does
        nothing: it is logged."""
        self._logger.error("%s; it does nothing", error)

    def _build_group_of_performers(self) -> Dict[str, List[home.Performer]]:
        return {
            group.name: [
                performer
                for performer in self._performers
                if group.name
                in self._configuration.performer(performer.name).in_groups
            ]
            for group in self._configuration.groups
        }

    def _build_scheduler_triggers(self) -> List[Any]:
        scheduler_triggers = []
        for schedule in self._configuration.schedules:
            builder = trigger_registry.get(
                schedule.type + ".Trigger"
            ) or trigger_registry.get(schedule.type)
            if builder is None:
                raise BuildError(
                    schedule.source,
                    "no schedule type {!r}".format(schedule.type),
                )
            mapping = dict(self._resolve(schedule.source, schedule.fields))
            mapping["name"] = schedule.name
            try:
                scheduler_triggers.extend(
                    builder[1]()._run(mapping, self._group_of_performers)
                )
            except TypeError as error:
                self._failed(BuildError(schedule.source, str(error)))
            except KeyError as error:
                self._failed(
                    BuildError(
                        schedule.source,
                        "{} {!r} needs the field {}".format(
                            schedule.type, schedule.name, error
                        ),
                    )
                )
        return scheduler_triggers

    def _build_schedule_infos(self) -> List[Any]:
        schedule_infos = []
        for schedule in self._configuration.schedules:
            for target in schedule.for_groups + schedule.for_performers:
                schedule_infos.append(
                    (
                        self._group_of_performers.get(
                            target, home.Performers([])
                        ),
                        self._scheduler_triggers_by_name[schedule.name],
                    )
                )
        return schedule_infos


class HomeWithoutSecrets(Home):
    """
    A home built as :class:`Home` builds it, without reading
    ``secrets.yaml``: every ``!secret`` is a placeholder
    (:class:`PlaceholderSecrets`). Build it to see what the home does, not
    to run it.
    """

    def _resolver_for(self, root: Path) -> Resolver:
        return PlaceholderSecrets(root)


class HomeRecordingFailures(HomeWithoutSecrets):
    """
    A home built to be checked: the performers and schedules that can't be
    built are kept in :attr:`failures`, with their sources, instead of
    being logged.
    """

    def __init__(self, configuration: Configuration, root: Path):
        self.failures: List[BuildError] = []
        super(HomeRecordingFailures, self).__init__(configuration, root)

    def _failed(self, error: BuildError) -> None:
        self.failures.append(error)
