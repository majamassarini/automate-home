Example
^^^^^^^

An example showing how a button can be used to recall the "sleepy" snapshot.

The "sleepy" snapshot:

 1. starts the Sonos player with the specified playlist
 2. stops the Sonos player after an hour (this is more than a snapshot)
 3. turns off a KNX light
 4. set a calming color to the Lifx light
 5. turns off the Lifx light after an hour (this is more than a snapshot)

.. note::
  The button used to recall the snapshot is a KNX device.

  The KNX light will recall its snapshot state by itself when the KNX button is pressed.

  The Sonos player and the Lifx bulb need something more (like the following system configuration) to become part of the same scene.

A *Protocol Trigger* is bound with the *scene button Appliance* through the following Performer::

  kind: performer
  name: "scene button trigger"
  for appliance: "scene button"
  commands: []
  triggers:
  - !knx_plugin.trigger.custom_scene.Equal {addresses: [0xAAAA], number: 3}

The following *Protocol Scheduler Triggers* are built using the above *Performer*,
each notifying the Sonos player or the Lifx bulb through ``for performers``::

  - kind: schedule
    name: "turn on Sonos player"
    type: protocol
    for performers: ["sonos player command"]
    notify more events: [ !home.appliance.sound.player.event.forced.Event.On ]
    when triggered performers: "scene button trigger"

  - kind: schedule
    name: "turn off Sonos player in one hour"
    type: protocol.delay.own_events
    for performers: ["sonos player command"]
    notify events: [ !home.appliance.sound.player.event.forced.Event.Off ]
    when triggered performers: "scene button trigger"
    and timeout expires: 3600

  - kind: schedule
    name: "set a calming color to Lifx bulb"
    type: protocol
    for performers: ["lifx color command"]
    notify more events:
      - !home.appliance.light.event.forced.Event.On
      - !home.appliance.light.event.hue.Event { value: 270 }
    when triggered performers: "scene button trigger"

  - kind: schedule
    name: "turn off the Lifx bulb in one hour"
    type: protocol.delay.own_events
    for performers: ["lifx color command"]
    notify events: [ !home.appliance.light.event.forced.Event.Off ]
    when triggered performers: "scene button trigger"
    and timeout expires: 3600

The delayed "turn off" triggers are ``protocol.delay.own_events.Trigger``: they
must deliver ``forced.Event.Off`` alone. A ``protocol.delay.Trigger`` would replay
the button's events after it, and if the button's *Protocol Trigger* carried a
``forced.Event.On`` the player and the bulb would be switched on again
(see "Choosing between protocol.delay.Trigger and protocol.delay.own_events.Trigger"
in :doc:`scheduler`).

The Sonos player *Protocol Commands* are *Home Assistant* protocol commands:
The *Performer* is defined like this::

  - kind: performer
    name: "sonos player command"
    for appliance: "sonos player"
    commands:
      - !home_assistant_plugin.service.media_player.command.Play {entity_id: "media_player.my_bedroom"}
      - !home_assistant_plugin.service.media_player.command.Pause {entity_id: "media_player.my_bedroom"}
    triggers: []

The *lifx color command* *Performer* is defined like this::

  - kind: performer
    name: "lifx color command"
    for appliance: "lifx bulb"
    commands:
      - !lifx_plugin.command.SetColor {addresses: [["172.31.10.245", 56700]]}
    triggers: []

