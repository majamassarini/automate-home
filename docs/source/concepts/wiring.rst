Wiring
======

The type says how an appliance behaves; the **wiring** connects it to the
home: which devices send it events, which devices its states drive, and
what the schedules send it. The wiring is YAML, in the configuration
directory. :doc:`../reference/configuration_format` describes every field,
and :doc:`../homectl` writes and checks it for you.

Performers
----------

A **performer** belongs to one appliance, and holds:

- **protocol triggers**, which turn device messages into events for the
  appliance: a KNX switch going on becomes ``forced.Event.On``;
- **protocol commands**, which turn the appliance's state into device
  messages: a light in On becomes a KNX ``OnOff`` with value on.

When the appliance changes, each command compares the old state with the
new one, and sends a message only if the device needs one.

Each performer has a **role**: an ``input`` has triggers only, the
appliance's ``main`` performer has the commands that follow every change,
and an ``action`` sends what only its own trigger or schedule asks for.
:doc:`designing_performers` explains how to choose.

An appliance can have as many performers as it needs, on as many
protocols. The protocols come from plugins: ``knx_plugin``,
``lifx_plugin``, ``soco_plugin`` (Sonos) and ``home_assistant_plugin``.

**Example: one light, two protocols.** A LIFX bulb, powered by a KNX switch
actuator, is one ``light.indoor.hue`` appliance. Its main performer
switches the power through KNX, then sets the bulb's colour through LIFX;
an input turns the wall switch into events:

.. code-block:: yaml

    - kind: appliance
      name: "bedroom light"
      type: light.indoor.hue
      collection: Lights

    - kind: performer
      name: "bedroom light"
      role: main
      for appliance: "bedroom light"
      in groups: [lights]
      commands:
        - !knx_plugin.command.dpt_switch.OnOff
          addresses: [!address knx.bedroom_light]
        - !lifx_plugin.command.SetColor
          addresses: [[!address lifx.bedroom.ip, !address lifx.bedroom.port]]
      triggers: []

    - kind: performer
      name: "bedroom light switch"
      role: input
      for appliance: "bedroom light"
      commands: []
      triggers:
        - !knx_plugin.trigger.dpt_switch.On
          addresses: [!address knx.bedroom_light]
          events:
            - !home.appliance.light.indoor.dimmerable.event.forced.Event.CircadianRhythm
        - !knx_plugin.trigger.dpt_switch.Off
          addresses: [!address knx.bedroom_light]
          events:
            - !home.appliance.light.indoor.dimmerable.event.forced.Event.Not

**Example: only part of a device.** A command that isn't wired is never
sent. An indoor blackout curtain can have only its **up** command wired,
so the automation opens it and never closes it: without a sensor on the
window, a curtain coming down on an open window isn't safe. Its switch
still reports both directions, so its state follows what people do:

.. code-block:: yaml

    - kind: performer
      name: "bedroom curtain motor"
      role: main
      for appliance: "bedroom curtain"
      in groups: [curtains]
      commands:
        - !knx_plugin.command.dpt_updown.Up
          addresses: [!address knx.bedroom_curtain]
      triggers: []

The switch's performer is the one in :doc:`forced`.

Addresses and secrets
^^^^^^^^^^^^^^^^^^^^^

``!address <key>`` takes a protocol address from ``addresses.yaml``, and
``!secret <key>`` a value from ``secrets.yaml``, both at the top of the
configuration directory. A key is a dotted path:

.. code-block:: yaml

    # addresses.yaml
    knx:
      bedroom_light: 0x0E51
    lifx:
      bedroom:
        ip: "172.31.10.230"
        port: 56700

Keep ``secrets.yaml`` out of version control.

Groups and schedules
--------------------

A **schedule** sends events to performers, and through them to their
appliances. It reaches performers directly, with ``for performers``, or
through a **group**, with ``for groups``: a performer joins a group with
``in groups``, so a new appliance joins an existing behaviour from its own
file, without editing the schedule.

.. code-block:: yaml

    - kind: group
      name: curtains

    - kind: schedule
      name: "wake up"
      type: cron
      for groups: [curtains]
      notify events:
        - !home.event.sleepiness.Event.Awake
      day_of_week: "mon-fri"
      hour: 7
      minute: 15

The ``type`` is a **scheduler trigger**, which says when the schedule
fires:

- **time:** ``cron``, ``interval``, ``date``;
- **the sun:** ``sun.sunrise``, ``sun.sunset``, the civil twilights, and
  ``sun.sunhit`` and ``sun.sunleft`` for a window;
- **device messages:** ``protocol`` sends events when a performer's
  protocol trigger fires, and its variants react to patterns:
  ``protocol.delay`` a while later, ``protocol.mean`` when the mean of a
  sensor's readings crosses a threshold, ``protocol.multi`` for several
  triggers combined, ``protocol.enum`` to step through a list,
  ``protocol.timer`` for a follow-up event;
- **appliance states:** ``state.entering`` and ``state.exiting``, and their
  delayed variants, when an appliance enters or leaves a state;
  ``state.entering.to`` watches one appliance and sends to others, e.g. a
  scene switching its lights however it was triggered;
- ``circadian_rhythm``: the events of a list one at a time, spread evenly
  over the day, for example a light's brightness and colour.

A scheduler trigger is the way to react to time, to an appliance's state,
or to one sensor for many appliances: a single ``protocol.mean`` on the
outdoor light sensor can send ``sun.brightness`` to every curtain and
light. :doc:`../reference/schedules` describes every type, with an
example.
