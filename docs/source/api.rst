Python API
==========

Appliance Class
---------------

.. autoclass:: home.Appliance

Callable Class
--------------

.. autoclass:: home.appliance.Callable

State Class
-----------

.. autoclass:: home.appliance.State

Performer Class
---------------

.. autoclass:: home.Performer

protocol.Description Class
--------------------------

.. autoclass:: home.protocol.Description

protocol.Trigger Class
----------------------

.. autoclass:: home.protocol.Trigger

protocol.Command Class
----------------------

.. autoclass:: home.protocol.Command

protocol.Gateway Class
----------------------

.. autoclass:: home.protocol.Gateway

homectl internals
-----------------

The modules behind ``homectl``, for contributors.

.. automodule:: home.cli

.. automodule:: home.cli.get

.. automodule:: home.cli.status

.. automodule:: home.cli.diff

.. automodule:: home.cli.live

.. automodule:: home.builder.listener.resources

.. automodule:: home.builder.listener.brain

.. automodule:: home.redis.memory

.. automodule:: home.cli.describe

.. automodule:: home.cli.events

.. automodule:: home.cli.flow

.. automodule:: home.cli.graph

.. automodule:: home.cli.validate

.. automodule:: home.cli.lint

.. automodule:: home.cli.duplication

.. automodule:: home.cli.duplication.base

.. automodule:: home.cli.duplication.schedule_family

.. automodule:: home.cli.duplication.repeated_address

.. automodule:: home.cli.duplication.identical_commands

.. automodule:: home.cli.duplication.single_link_group

.. automodule:: home.cli.duplication.repeated_wiring

.. automodule:: home.cli.checks

.. automodule:: home.cli.checks.base

.. automodule:: home.cli.checks.always_send

.. automodule:: home.cli.checks.another_states_property

.. automodule:: home.cli.checks.appliance_type

.. automodule:: home.cli.checks.build

.. automodule:: home.cli.checks.configuration

.. automodule:: home.cli.checks.dead_delivery

.. automodule:: home.cli.checks.delay_trigger

.. automodule:: home.cli.checks.empty_group

.. automodule:: home.cli.checks.empty_schedule

.. automodule:: home.cli.checks.plugin

.. automodule:: home.cli.checks.reached_twice

.. automodule:: home.cli.checks.unknown_state

.. automodule:: home.cli.checks.unused_group

.. automodule:: home.cli.built

.. automodule:: home.cli.describe.appliance

.. automodule:: home.cli.describe.resources

.. automodule:: home.cli.describe.automate_home

.. automodule:: home.cli.describe.common

.. automodule:: home.cli.kinds

.. automodule:: home.cli.target

.. automodule:: home.cli.output

.. automodule:: home.configuration.wiring

.. automodule:: home.appliance.contract

.. automodule:: home.appliance.contract_changes

.. automodule:: home.cli.contract

.. automodule:: home.configuration.lock

.. automodule:: home.configuration.writer

.. automodule:: home.configuration.references

.. automodule:: home.configuration.dumper

.. automodule:: home.configuration.published

.. automodule:: home.redis.configuration

.. automodule:: home.cli.landing

.. automodule:: home.cli.apply

.. automodule:: home.cli.edit

.. automodule:: home.cli.delete

.. automodule:: home.cli.create

.. automodule:: home.cli.add

.. automodule:: home.cli.lists

.. automodule:: home.cli.messages

.. automodule:: home.cli.explain

.. automodule:: home.cli.prompt

.. automodule:: home.cli.choices

Scheduler triggers
------------------

Every schedule type and its fields are in :doc:`reference/schedules`.

.. autoclass:: home.scheduler.Trigger
   :no-members:

.. automodule:: home.scheduler.delivery
   :members:
