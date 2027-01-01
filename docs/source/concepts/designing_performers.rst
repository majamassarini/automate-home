Designing performers
====================

:doc:`wiring` says what a performer is. This page says how to design the
performers of an appliance, so that it behaves the same however it
changes: from a schedule, a button, a sensor or the :doc:`../web_ui`.

The rule behind everything on this page:

    The appliance changes once, and its **main** performer sends that
    change. **Input** performers only report what devices say. **Action**
    performers send what isn't a change of the appliance, when their own
    trigger or schedule says so.

Three roles
-----------

Every performer says what it is for, with ``role:``.

.. list-table::
   :header-rows: 1
   :widths: 12 28 60

   * - Role
     - May have
     - Its commands run
   * - ``input``
     - triggers only
     - never: it has none. It turns device messages into events.
   * - ``main``
     - commands only; one per appliance
     - on **every** change of the appliance, whatever caused it.
   * - ``action``
     - commands, with or without triggers
     - only when its own trigger or schedule fires, for the events they
       notify. The web UI never runs it directly.

**input.** A wall switch, a sensor, a device reporting its own state (a
Sonos player that was paused by hand). It turns what the device says into
events, and the appliance decides what they mean.

**main.** The appliance's main, wanted behaviour: everything the
appliance's logic decides (on or off, brightness, colour, volume,
playlist, shuffle, effect, position). Each command compares the
appliance before and after the change, and sends only what the device
needs. One main performer may use several plugins: a KNX relay and a LIFX
bulb, a KNX socket and a Home Assistant light. Each gateway sends only its
own messages.

**action.** Something sent although the appliance didn't change, or that
only one button wants:

- a button acting on the device without going through the appliance,
  such as a volume up/down button;
- a bridge to a device the appliance's main performer doesn't know;
- a re-send once a device that was powered off is ready again;
- a setting only one button wants.

The role is written, never guessed: a main and an action performer can
both have only commands. ``homectl validate`` checks it
(:ref:`designing-mistakes`).

What runs when an appliance changes
-----------------------------------

Whatever the source, each event goes through the same steps:

#. The event reaches the appliance **once**, even when a schedule reaches
   several of its performers through more than one group.
#. The appliance changes. A change is any event that changed, not only
   the state's name: a new volume while the player stays in the same state
   is a change.
#. The state schedules (``state.entering``, ``state.exiting`` and their
   delayed variants) are started, once.
#. If the event came from an **action**'s trigger, that action's commands
   are sent.
#. If the appliance changed, the **main** performer's commands are sent,
   for that change. An event that changes nothing (the same press again)
   runs no main performer.
#. No command is sent back to the bus address the event came from: a wall
   switch has already moved its curtain.
#. Actions driven by schedules run when their schedule fires.

A delivery of several events runs these steps once per event, in order.
When one bus message triggers several performers of the same appliance
(a KNX scene that two performers react to), their events are delivered
together, in the order of the triggers.

**Order.** Only the commands of one performer are ordered, in the order
they are written: put ``playlist`` before ``play`` in the main
performer. To order commands of different performers, run the later one
from a schedule with a delay: a Sonos group join is an action run a few
seconds after entering its state, once main has sent the playlist and
play. An action's commands, triggered by a button, are sent before
the main performer's.

What the web UI runs
--------------------

The web UI sends **events**, as a button does: forcing a light on from the
web UI sends ``forced.Event.On``, like the wall switch.

.. list-table::
   :header-rows: 1
   :widths: 50 15

   * - What
     - From the web UI
   * - the main performer, for the change
     - yes
   * - state schedules, and the actions they reach
     - yes
   * - ``state.entering.to`` schedules, sending to other appliances
     - yes
   * - an action's commands, run by its button
     - no
   * - a ``protocol.*`` schedule, started by a button
     - no
   * - a time schedule (``cron``, ``sun.*``, ...)
     - no

So a behaviour you want from the web UI too belongs to the appliance's
model, its main performer, or a state schedule, never to a button only.

.. _designing-a-performer:

Designing a performer
---------------------

A performer links one appliance to devices: its **triggers** bring
messages in from a device, its **commands** send messages out to one.
Design it by placing each message.

**Each trigger**, a message coming from a device:

- It says what happened, or what someone wants: a wall switch, a button
  forcing a state, a dimmer step, a sensor, a player paused by hand. Put
  it in an ``input``, with the events the message means. The appliance
  decides what they change, and main sends it.
- It says the device is ready again, after it was powered off or
  rebooted. Make it the trigger of an ``action``, with no events: the
  appliance didn't change, the device did. The action's commands send the
  current values again.
- It is a button acting on the device without changing the appliance,
  such as a volume up button. Make it the trigger of an ``action``,
  together with the command it sends.

**Each command**, a message going to a device:

- It sends a change of the appliance: on or off, a brightness, a volume, a
  playlist, an effect. Put it in ``main``, as a command that sends only
  when that value changes. That includes:

  - a value that differs per state, such as shuffle in Forced Circadian
    Rhythm and in order when forced on. The appliance holds it, set per
    state like the playlist; if its type doesn't have it yet, that's a
    change to the type (:doc:`appliance`);
  - a fixed value sent when the appliance starts doing something, such as
    the "prism" effect while the light shows. The value is a field of the
    command.

- It sends something although the appliance didn't change, or something
  only one button wants. Put it in an ``action``, run by its own trigger
  or by a schedule.

So an appliance usually has an ``input`` for each device that reports
something, one ``main`` with every command its changes need, even on
several protocols, and an ``action`` for each exception. If the web UI
should do it too, it belongs in an input's events or in main: the web UI
sends events, as an input does, and never runs an action's trigger.

Nothing notified, nothing executed
----------------------------------

A performer runs only for the events it receives. If you find yourself
sending an event only to make a performer run, an event the appliance
ignores or one that means something else (a **carrier event**), look for
what is missing instead:

- a value that should change with the state, set per state;
- a command in main that sends when an attribute changes;
- a device event that says the device is ready again.

``homectl validate`` reports events an appliance ignores
(``ignored-event``) and state schedules whose events change nothing
(``carrier-event``).

Patterns
--------

**A wall switch on the same address as the actuator.** The switch's
messages are the input, the actuator's command is main. Someone pressing
the switch disagrees with what the automation decided, so the switch's
messages carry **forced** events: the curtain stays where the person put
it until it is unforced. When someone presses the switch, the curtain
moves, the appliance follows, and main sends nothing back to the switch's
address.

.. code-block:: yaml

    - kind: performer
      name: "bedroom curtain switch"
      role: input
      for appliance: "bedroom curtain"
      triggers:
        - !knx_plugin.trigger.dpt_updown.Up
          addresses: [!address knx.bedroom_curtain]
          events: [ !home.appliance.curtain.event.forced.Event.Opened ]
        - !knx_plugin.trigger.dpt_updown.Down
          addresses: [!address knx.bedroom_curtain]
          events: [ !home.appliance.curtain.event.forced.Event.Closed ]
      commands: []

    - kind: performer
      name: "bedroom curtain motor"
      role: main
      for appliance: "bedroom curtain"
      in groups: [curtains]
      triggers: []
      commands:
        - !knx_plugin.command.dpt_updown.UpDown
          addresses: [!address knx.bedroom_curtain]

**One light, two protocols.** A LIFX bulb powered by a KNX relay: one main
performer switches the relay, and sets the colour when it changes while
the bulb is on. When the relay switches the bulb on, though, the bulb is
still booting and loses the colour sent with it: an action sends it again
a few seconds later (:ref:`a re-send once the device is ready
<designing-resend>`, below, completes this example).

.. code-block:: yaml

    - kind: performer
      name: "bedroom light"
      role: main
      for appliance: "bedroom light"
      in groups: [lights]
      triggers: []
      commands:
        - !knx_plugin.command.dpt_switch.OnOff
          addresses: [!address knx.bedroom_light]
        - !lifx_plugin.command.SetColorChanged
          addresses: [[!address lifx.bedroom.ip, !address lifx.bedroom.port]]

**A button that forces a state.** An input: the appliance decides what
the state means, and main sends it. The same happens when the state is
forced from the web UI.

.. code-block:: yaml

    - kind: performer
      name: "bathroom player stop button"
      role: input
      for appliance: "bathroom player"
      triggers:
        - !knx_plugin.trigger.dpt_scene_control.Activate
          addresses: [!address knx.bathroom_scenes]
          number: 16
          events: [ !home.appliance.sound.player.event.forced.Event.Not ]
      commands: []

**A dimmer button.** The KNX brightness step changes the light's
brightness; main sends it. Also an input.

.. code-block:: yaml

    - kind: performer
      name: "bedroom light dimmer"
      role: input
      for appliance: "bedroom light"
      triggers:
        - !knx_plugin.trigger.dpt_control_dimming.BrightnessStep
          addresses: [!address knx.bedroom_dimmer]
      commands: []

**A button acting on the device.** A volume up button changes the volume
on the speaker, not in the appliance; the speaker's report brings the new
volume back. An action with a trigger. From the web UI you set the volume
itself, and main sends it.

.. code-block:: yaml

    - kind: performer
      name: "bathroom player volume up"
      role: action
      for appliance: "bathroom player"
      triggers:
        - !knx_plugin.trigger.dpt_control_dimming.step.up.Trigger
          addresses: [!address knx.bathroom_volume]
      commands:
        - !soco_plugin.command.volume.relative.Command
          addresses: [!address sonos.bathroom]
          fields: { delta: 5 }

**A value that changes with the state.** A player that shuffles in
circadian rhythm and plays in order when forced on: shuffle is the
player's, set per state, like its playlist. Main's ``play_mode`` command
sends it when it changes, whether the state was reached by a button, a schedule
or the web UI. Each state reads its own event (``shuffle`` when forced
on, ``sleepy_shuffle`` in Sleepy Forced On, ``fade_in.shuffle`` while
fading in...), with a default: Forced Circadian Rhythm shuffles, the
others don't. To change one, set it in the appliance's ``events``:

.. code-block:: yaml

    - kind: appliance
      name: "bathroom player"
      type: sound.player
      collection: Sound Players
      events:
        # forced on, it shuffles too
        - !home.appliance.sound.player.event.shuffle.Event.On
        # and at bedtime, in Sleepy Forced On, too
        - !home.appliance.sound.player.event.sleepy_shuffle.Event.On

**A fixed setting, sent with an attribute.** A light that shows the
"prism" effect whenever it is in Forced Show: the effect name never
changes, so it is a field of the command, in main. The command sends it
when the light starts showing.

.. code-block:: yaml

    - kind: performer
      name: "bathroom light"
      role: main
      for appliance: "bathroom light"
      triggers: []
      commands:
        - !home_assistant_plugin.service.light.command.TurnOn
          entity_id: light.bathroom
        - !home_assistant_plugin.service.light.command.TurnOff
          entity_id: light.bathroom
        - !home_assistant_plugin.service.light.command.ColorChanged
          entity_id: light.bathroom
        - !home_assistant_plugin.service.light.command.EffectChanged
          entity_id: light.bathroom
          effect: prism

.. _designing-resend:

**A re-send once the device is ready.** A bulb or a light string powered
by a relay loses what was sent while it was booting. An action whose
trigger reports the device is up sends the appliance's current values
again, with a command that sends every time it runs. The trigger
notifies no event: the appliance doesn't change, the device does. Prefer
the device's own report to a fixed delay: it works however the appliance
was switched on, and doesn't depend on how long the boot takes.

.. code-block:: yaml

    - kind: performer
      name: "tree effect again"
      role: action
      for appliance: "entrance socket"
      triggers:
        # the light string reports a state again after being unavailable
        - !home_assistant_plugin.service.light.trigger.Available
          entity_id: light.tree
      commands:
        - !home_assistant_plugin.service.light.command.EffectName
          entity_id: light.tree

Where the device can't report it, such as the LIFX bulb behind a relay
of the bedroom light above, run the action a few seconds after the appliance enters each state
in which the device is on. Each ``state.entering.delay`` schedule notifies
that state's own forced event again: it changes nothing, so main sends
nothing, and it runs the action. It works however the light was switched
on, and leaving the state before the delay cancels it. ``homectl
validate`` reports these events as ``carrier-event``: accept them here.

.. code-block:: yaml

    - kind: performer
      name: "bedroom light again"
      role: action
      for appliance: "bedroom light"
      triggers: []
      commands:
        - !lifx_plugin.command.SetColor
          addresses: [[!address lifx.bedroom.ip, !address lifx.bedroom.port]]

    - kind: schedule
      name: "bedroom light again 8 s after entering Forced On"
      type: state.entering.delay
      for performers: [bedroom light again]
      when appliance state became: "Forced On"
      notify events:
        - !home.appliance.light.indoor.dimmerable.event.forced.Event.On
      and timeout expires: 8

Don't replay a button's press into main instead (a ``protocol.delay``
schedule): main sends nothing, because the press changes nothing the
second time, and the replay of an Off press (the delay's own event, then
the press) switches the light on and off again.

**A periodic refresh.** A LIFX show whose waveform should be sent again
every 15 minutes while the show lasts: the same action, run by
``state.entering.delay`` schedules on the show's state at 900, 1800 and
2700 seconds. Leaving the show cancels the ones still pending.

**A scene that drives other appliances.** A scene is an appliance of its
own (``sensor.scene``), triggered by its button or from the web UI. A
``state.entering.to`` schedule watches it and sends to the appliances it
drives, and a ``state.entering.delay`` on the scene puts it back to
Untriggered:

.. code-block:: yaml

    - kind: schedule
      name: "watch tv switches the lamp on"
      type: state.entering.to
      for performers: ["watch tv button"]        # the scene's input: watched
      when appliance state became: "Triggered"
      and notify new events:
        - !home.appliance.socket.event.forced.Event.On
      to performers: "lamps"                     # a group or a performer

    - kind: schedule
      name: "watch tv untriggered"
      type: state.entering.delay
      for performers: ["watch tv button"]
      when appliance state became: "Triggered"
      notify events:
        - !home.event.scene.Event.Untriggered
      and timeout expires: 3

**A bridge to another device.** A device the appliance's main performer
doesn't drive, controlled by the same button: an action with that
trigger. If the other device is an appliance of its own, prefer an input
for it, so that its own main performer runs.

**A setting for one button only.** One button should start the player in
a mode the state doesn't use. An action with that button's trigger,
carrying only a ``mode`` command, which always sends its mode; the
playlist, volume and play are main's.
``homectl validate`` warns that the web UI won't send it
(``ui-misses-button-commands``): accept it if that's what you want.

**A timer for one button only.** A bedroom button that switches the
player off an hour later, and whose hour another user's button restarts:
a ``protocol.delay.cancellable`` schedule started by the button's input,
cancelled by the other buttons. Forcing the player on from the web UI
starts no timer, and ``homectl validate`` says so
(``ui-misses-button-timers``).

**A timer for a state.** If every Sleepy Forced On should fade out and end
after an hour, however the player got there, use ``state.entering.delay``
schedules on that state, each notifying a real change (a lower volume
scale, the Off), and a ``state.exiting`` one to undo what must not last.
Leaving the state cancels the pending ones.

.. _designing-mistakes:

Mistakes, and the warning for each
----------------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 20 40

   * - Mistake
     - ``homectl validate``
     - Fix
   * - a performer without a role
     - ``no-role``
     - give it one (``homectl add performer --role``)
   * - commands in an input, triggers in a main
     - ``role`` (error)
     - split the performer
   * - two main performers for an appliance
     - ``second-main`` (error)
     - put their commands in one, in the order they must be sent
   * - a setting on a button, for a state you also reach from the web UI
     - ``ui-misses-button-commands``
     - a value per state, or a command in main (:ref:`designing-a-performer`)
   * - a timer started by a button, for a state you also reach from the
       web UI
     - ``ui-misses-button-timers``
     - a ``state.entering.delay`` schedule
   * - the same command in an action and in main
     - ``sent-twice``
     - keep it in main only
   * - a command in main that sends even when nothing changed
     - ``always-send``
     - a change-based command, or an action
   * - an event sent only to make a performer run
     - ``ignored-event``, ``carrier-event``
     - see "Nothing notified, nothing executed"

Checking a design
-----------------

- ``homectl describe appliance NAME`` lists the appliance's performers
  with their roles, and, state by state, what reaches it.
- ``homectl describe performer NAME``, for an action, lists what runs it
  (``Runs``): its triggers, and each schedule with when, e.g. "8 s after
  entering 'Forced On', unless it leaves it first".
- ``homectl validate`` gives the warnings above.
- A test that fires the button and sends the same event as the web UI,
  and compares what is sent, proves the two behave the same.

Migrating a configuration
-------------------------

A configuration written before roles has none: every performer is a
``no-role`` warning, and nothing else changes until every performer of an
appliance has one. ``homectl propose roles`` proposes a role for each
performer from what it holds (triggers only: input; the commands of an
appliance that has one performer without triggers: main), and lists the
ones it isn't sure of; ``--write`` writes the sure ones. Decide the others
as above, and write each with ``homectl set role
PERFORMER ROLE``. Then read ``homectl validate``'s warnings: most of them
point to a command that should move into main, or to a timer that should
follow a state.
