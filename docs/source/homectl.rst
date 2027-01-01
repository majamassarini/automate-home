.. _homectl:

homectl
=======

.. include:: ../../README.md
   :parser: myst_parser.sphinx_
   :start-after: <!-- homectl-start -->
   :end-before: <!-- homectl-end -->

An example configuration
------------------------

The examples on this page use a configuration directory, ``my-home``,
with a sound player and a light in a bathroom:

``my-home/appliances.yaml``

.. code-block:: yaml

    - kind: appliance
      name: Sonos Bagno
      type: sound.player
      collection: Sound Players
    - kind: appliance
      name: luce bagno
      type: light
      collection: Lights
      events: [ !home.appliance.light.event.forced.Event.Off ]
      events_disabled: [ !home.event.presence.Event.On ]

``my-home/sonos/bagno.yaml``: a group, the performer sending the commands
to the player, and the one receiving its KNX button

.. code-block:: yaml

    kind: group
    name: sound players commands for wakeup bath
    ---
    - kind: performer
      name: sonos commands bath
      for appliance: Sonos Bagno
      in groups: [sound players commands for wakeup bath]
      triggers: []
      commands:
        - !soco_plugin.command.Play {addresses: [bagno]}
    - kind: performer
      name: sonos triggers bath
      for appliance: Sonos Bagno
      triggers:
        - !knx_plugin.trigger.dpt_switch.On
          addresses: [!address knx.sonos_bagno_switch]
          events: [ !home.appliance.sound.player.event.forced.Event.On ]
      commands: []

``my-home/sonos/wakeup.yaml``: wake up at 7:00, switch the player off an
hour after its button was pressed, and lower the volume in the evening

.. code-block:: yaml

    - kind: schedule
      name: wake up
      type: cron
      for groups: [sound players commands for wakeup bath]
      hour: 7
      minute: 0
      notify events: [ !home.event.sleepiness.Event.Awake ]
    - kind: schedule
      name: turn sonos off after 1 hours
      type: protocol.delay.own_events
      for performers: [sonos commands bath]
      when triggered performers: sonos triggers bath
      timeout seconds: 3600
      notify events: [ !home.appliance.sound.player.event.forced.Event.Off ]
    - kind: schedule
      name: evening volume
      type: cron
      for performers: [sonos commands bath]
      hour: 20
      minute: 0
      notify events: [ !sound.player.event.volume.Event {value: 15} ]

Which configuration
-------------------

``homectl`` reads, in this order, the first of:

#. ``--config DIR``, before or after the command;
#. the ``$HOMECTL_CONFIG`` environment variable;
#. the ``project_dir`` in the ``[project]`` section of a ``configuration.ini``:
   ``--ini FILE``, or the ``configuration.ini`` in the current directory;
#. the current directory.

.. code-block:: shell

    homectl --config my-home get appliances
    homectl get appliances --config my-home
    export HOMECTL_CONFIG=my-home; homectl get appliances

Every output starts with what it reads, and the configuration's revision: a
hash of its content, which changes whenever the configuration does.

.. code-block:: text

    $ homectl get appliances
    source: my-home (revision bc860677b149)
    NAME         TYPE          COLLECTION     SOURCE
    Sonos Bagno  sound.player  Sound Players  appliances.yaml:1
    luce bagno   light         Lights         appliances.yaml:5

When the configuration has problems, for example a performer for an
appliance that doesn't exist, or a group that nobody declares, the output
is still printed, and a warning on the standard error says how many problems
there are, and the first one:

.. code-block:: text

    warning: the configuration has 1 problem, the first is broken.yaml:1: performer 'orphan' is for appliance 'nobody', which doesn't exist

.. raw:: latex

    \clearpage

Questions about the automations
-------------------------------

What is wired to this appliance?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``--appliance NAME`` keeps what is around one appliance: its performers, the
groups they join and the schedules that reach them, directly or through a
group.

.. code-block:: text

    $ homectl get performers --appliance "Sonos Bagno"
    source: my-home (revision bc860677b149)
    NAME                 ROLE   APPLIANCE    GROUPS                                  TRIGGERS  COMMANDS  SOURCE
    sonos commands bath  main   Sonos Bagno  sound players commands for wakeup bath  0         1         sonos/bagno.yaml:4
    sonos triggers bath  input  Sonos Bagno                                          1         0         sonos/bagno.yaml:11

    $ homectl get groups --appliance "Sonos Bagno"
    source: my-home (revision bc860677b149)
    NAME                                    PERFORMERS  DESCRIPTION  SOURCE
    sound players commands for wakeup bath  1                        sonos/bagno.yaml:1

    $ homectl get schedules --appliance "Sonos Bagno"
    source: my-home (revision bc860677b149)
    NAME                          TYPE                       TO                                      SOURCE
    wake up                       cron                       sound players commands for wakeup bath  sonos/wakeup.yaml:1
    turn sonos off after 1 hours  protocol.delay.own_events  sonos commands bath                     sonos/wakeup.yaml:8
    evening volume                cron                       sonos commands bath                     sonos/wakeup.yaml:15

``-o yaml`` shows the whole wiring, with the tags as they are written
(``!address`` and ``!secret`` are not resolved) and a comment with the
source of each resource. The output is valid YAML, and can be read back.

.. code-block:: text

    $ homectl get performer "sonos triggers bath" -o yaml
    # source: my-home (revision bc860677b149)
    # sonos/bagno.yaml:11
    kind: performer
    name: sonos triggers bath
    for appliance: Sonos Bagno
    in groups: []
    triggers:
      - !knx_plugin.trigger.dpt_switch.On
        addresses:
          - !address knx.sonos_bagno_switch
        events:
          - !home.appliance.sound.player.event.forced.Event.On
    commands: []

What does it do with what it is sent?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``describe appliance`` puts the configuration and the type's contract
together. For each state, it shows:

* the event types the state reacts to, and those of them nothing in the
  configuration sends: a state that reacts to ``alarm.armed`` when no
  schedule sends it to the appliance can't reach its alarmed states (the
  data, ``-o yaml|json``, also lists the event types each state keeps);
* the changes of state the configuration can cause: the event, the states
  it can lead to, and who sends it, with the file and line;
* for each property (a volume, a playlist, a brightness…), the event that
  sets it **in that state**, and who sends it, the appliance's own
  ``events`` included (``the appliance's events: 25``), or that nothing
  does and it keeps its default;
* how many other changes are possible that nothing in the configuration
  sends (``homectl get type TYPE -o yaml`` lists them).

.. code-block:: text

    $ homectl describe appliance "Sonos Bagno"
    source: my-home (revision bc860677b149)
    Name:        Sonos Bagno
    Type:        sound.player
    Collection:  Sound Players
    Source:      appliances.yaml:1
    Events:      -
    Disabled:    -

    States (initial Off):
      Off  is_on: false  is_fading: false  is_circadian_rhythm: false
        reacts to: home.event.sleepiness.Event, home.event.presence.Event, home.appliance.sound.player.event.greeting.Event, home.event.elapsed.Event, home.appliance.sound.player.event.forced.Event
        nothing here sends: home.event.presence.Event, home.appliance.sound.player.event.greeting.Event, home.event.elapsed.Event
        home.event.sleepiness.Event.Awake -> Fade In
          sonos/wakeup.yaml:1  schedule 'wake up' (cron, through 'sound players commands for wakeup bath')
        home.appliance.sound.player.event.forced.Event.On -> Sleepy Forced On, Forced On
          sonos/bagno.yaml:11  performer 'sonos triggers bath' (knx_plugin.trigger.dpt_switch.On)
        volume: sound.player.event.volume.Event
          sonos/wakeup.yaml:15  schedule 'evening volume' (cron, through 'sonos commands bath')
        playlist: sound.player.event.playlist.Event
          nothing here sets it: its default
        and 4 changes nothing here sends
      ...
      Sleepy Forced On  is_on: true  is_fading: false  is_circadian_rhythm: false
        reacts to: home.event.sleepiness.Event, home.event.presence.Event, home.appliance.sound.player.event.forced.Event
        nothing here sends: home.event.presence.Event
        home.appliance.sound.player.event.forced.Event.Off -> Off
          sonos/wakeup.yaml:8  schedule 'turn sonos off after 1 hours' (protocol.delay.own_events, through 'sonos commands bath')
        home.event.sleepiness.Event.Awake -> Forced On
          sonos/wakeup.yaml:1  schedule 'wake up' (cron, through 'sound players commands for wakeup bath')
        volume: sound.player.event.sleepy_volume.Event
          nothing here sets it: its default
        ...

    Performers:
      NAME                 ROLE   GROUPS                                  TRIGGERS                          COMMANDS                  SOURCE
      sonos commands bath  main   sound players commands for wakeup bath                                    soco_plugin.command.Play  sonos/bagno.yaml:4
      sonos triggers bath  input                                          knx_plugin.trigger.dpt_switch.On                            sonos/bagno.yaml:11

    Groups:
      NAME                                    SOURCE
      sound players commands for wakeup bath  sonos/bagno.yaml:1

    Schedules:
      NAME                          TYPE                       SOURCE
      wake up                       cron                       sonos/wakeup.yaml:1
      turn sonos off after 1 hours  protocol.delay.own_events  sonos/wakeup.yaml:8
      evening volume                cron                       sonos/wakeup.yaml:15

Here the ``evening volume`` schedule sets ``volume.Event``: it changes the
volume in ``Off``, ``Forced On``… but not in ``Sleepy Forced On``, whose
volume is ``sleepy_volume.Event``. A player forced on in the evening, when
it is sleepy, keeps its default volume.

When the configuration sends the appliance events that none of its type's
states reacts to or keeps, they are listed after the states, with who sends
them. They usually come from a group that sends to appliances of different
types (sleepiness events sent to every curtain, used only by the bedroom
ones), and sometimes from the wrong event, e.g. a plain light's
``forced.Event.Off`` sent to a dimmerable light, which has its own forced
event and ignores it:

.. code-block:: text

    Sent, but its type uses none of them:
      home.appliance.light.event.forced.Event.Off
        scenes.yaml:2  schedule 'exit home' (protocol, through 'lights first floor')

The events of a performer's protocol triggers that a schedule passes on to
other appliances (a ``protocol.Trigger`` sending an anemometer's wind
events to the curtains) are not listed.

``-o yaml`` and ``-o json`` give the same description as data: for each
state its ``changes`` (``event``, ``to``, ``sent by``), its
``properties`` (``event``, ``sent by``) and its ``flags``.

``describe`` reads the events as the configuration writes them: a schedule
that also passes on its protocol trigger's events (``protocol.Trigger``,
``protocol.delay.Trigger``) shows only its own. ``events`` shows what is
really delivered.

Who sends which event to whom?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``events`` builds the home as the brain builds it, without running it, and
shows what every schedule really delivers, in the order the performer
notifies it (the last one wins): a ``protocol.Trigger`` adds the events of
the protocol trigger starting it, a sun trigger its phase, a state trigger
sends on entering or leaving a state.

``events EVENT`` gives every sender and receiver of an event. The event is
its full name or its last parts, with or without ``Event``: ``forced.On``,
``presence.On``, ``volume``. Under each receiving appliance, the changes of
state it causes, from the appliance type's contract:

.. code-block:: text

    $ homectl events forced.Off
    source: my-home (revision bc860677b149)
    home.appliance.light.event.forced.Event.Off
      luce bagno (light)
        bagno.yaml:24  schedule 'sera' (cron, through 'luci'): forced.Off
        bagno.yaml:30  schedule 'spegni dopo' (protocol.delay.own_events, through 'comando luce bagno', 60 s after 'pulsante bagno' fires): forced.Off
        changes: Forced On -> Off, Forced On -> On, On -> Forced Off

``events --appliance NAME`` gives what an appliance receives, by event, with
what each event changes or the property it sets; the deliveries its
protocol triggers start, to whatever appliance; and its commands:

.. code-block:: text

    $ homectl events --appliance "Sonos Bagno"
    source: my-home (revision bc860677b149)
    Sonos Bagno (sound.player)

    Receives:
      volume
        sonos.yaml:13  schedule 'volume assonnato' (state.entering, through 'comando sonos', on entering 'Sleepy Forced On'): volume = 8
          ! in 'Sleepy Forced On' the volume comes from sleepy_volume, not volume
        the volume of: Off, Forced Circadian Rhythm, Forced On, Forced Off, Greeting

    Starts: -

    Commands:
      comando sonos: knx_plugin.command.dpt_switch.OnOff

Events are named without what the receiving appliance's type makes obvious
(``forced.On`` for a light's ``home.appliance.light.event.forced.Event.On``).
A ``!`` marks two mistakes:

- a delivery whose events the appliance's type all ignores: the wiring
  does nothing (a sensor's events that a schedule passes on to other
  appliances aren't one);
- a property event sent by a state trigger while the appliance is in a
  state taking that property from another event: a ``volume`` in Sleepy
  Forced On, which plays at the ``sleepy_volume``.

Building needs the plugins of the configuration's protocol triggers and
commands: each one that can't be imported is a warning, and what its
protocol triggers send and start is missing. ``!secret`` values are
placeholders: no ``secrets.yaml`` is read.

The events around an appliance, as a graph
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``graph appliance NAME`` draws the same flow: senders → events → the
appliance → its commands, and the schedules its protocol triggers start →
the appliances they reach. Each sender → event edge says when and with
which value, each event → appliance edge what the event does there.
Senders of the same event through several groups stay separate nodes;
the same edge twice is drawn once, with every value.

``-o text`` (the default) is a tree, by event:

.. code-block:: text

    $ homectl graph appliance "Sonos Bagno"
    source: my-home (revision bc860677b149)
    Sonos Bagno (sound.player)
      volume: the volume of Off, Forced Circadian Rhythm, Forced On, Forced Off, Greeting
        <- schedule 'volume assonnato' (state.entering, through 'comando sonos', on entering 'Sleepy Forced On'): = 8
           ! in 'Sleepy Forced On' the volume comes from sleepy_volume, not volume
      runs: comando sonos: knx_plugin.command.dpt_switch.OnOff

``graph type NAME`` draws an appliance type's states instead, from its
contract: the transitions observed between them, the events between two
states on one arrow. It reads no configuration. The same diagrams are in
the appliance catalogue, ``APPLIANCES.md``, generated from the types
(``python -m home.explain.catalogue > APPLIANCES.md``), which the
:doc:`appliances` page shows:

.. code-block:: text

    $ homectl graph type sensor.motion
    sensor.motion, initially Missed
      Missed -> Spotted: motion.Spotted
      Spotted -> Missed: motion.Missed

``-o mermaid`` is a Mermaid flowchart (a state diagram for a type), to
paste in a GitHub comment or a Markdown file, and ``-o dot`` a Graphviz
graph (``homectl graph appliance
NAME -o dot | dot -Tsvg > graph.svg``). In both, an edge with a mistake
is red and carries the ``!`` text. The first line is the ``source:``, as a
comment.

Everything around an appliance
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``get appliance NAME --related`` gives the appliance and every resource
around it: its performers, the groups they join, the schedules sending to
them and the schedules their protocol triggers start, each once, as one
YAML stream (or ``-o json``, or ``-o names``):

.. code-block:: text

    $ homectl get appliance "Sonos Bagno" --related -o names
    appliance/Sonos Bagno
    performer/sonos commands bath
    performer/sonos triggers bath
    group/sound players commands for wakeup bath
    schedule/wake up
    schedule/turn sonos off after 1 hours
    schedule/evening volume

    $ homectl get appliance "Sonos Bagno" --related -o yaml
    # source: my-home (revision bc860677b149)
    # appliances.yaml:1
    kind: appliance
    name: Sonos Bagno
    type: sound.player
    collection: Sound Players
    events: []
    events_disabled: []
    ---
    # sonos/bagno.yaml:4
    kind: performer
    name: sonos commands bath
    ...

A performer, a group, a schedule
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``describe performer`` shows its appliance, its triggers with the events
they write, its commands, the events schedules send it, and the schedules
its protocol triggers start, with whether they pass its events on:

.. code-block:: text

    $ homectl describe performer "sonos commands bath"
    source: my-home (revision bc860677b149)
    Name:       sonos commands bath
    Role:       main
    Appliance:  Sonos Bagno (sound.player)
    Groups:     sound players commands for wakeup bath
    Source:     sonos/bagno.yaml:4

    Triggers: -
    Commands:
      soco_plugin.command.Play

    Receives:
      sonos/wakeup.yaml:1  schedule 'wake up' (cron, through 'sound players commands for wakeup bath')
        home.event.sleepiness.Event.Awake
      sonos/wakeup.yaml:8  schedule 'turn sonos off after 1 hours' (protocol.delay.own_events, through 'sonos commands bath')
        home.appliance.sound.player.event.forced.Event.Off
      sonos/wakeup.yaml:15  schedule 'evening volume' (cron, through 'sonos commands bath')
        sound.player.event.volume.Event = 15

    Starts: -

For an action performer it also shows what runs it (``Runs``): its own
triggers, and each schedule sending to it with when, e.g. a light's
settings sent again 8 s after it enters a state, unless it leaves it
first:

.. code-block:: text

    Runs:
      WHEN                                                       BY                          SOURCE
      8 s after entering 'Forced On', unless it leaves it first  schedule 'again after 8 s'  luci/bagno.yaml:40

``describe group`` shows its performers with their appliances, the events
schedules send to the group and the schedules its performers start. An
event that the type of one of the appliances ignores is marked, with the
appliances, e.g. a plain light's event sent to a group with a dimmable
light in it:

.. code-block:: text

    Receives:
      scenes.yaml:2  schedule 'exit home' (protocol, through 'lights first floor')
        home.appliance.light.event.forced.Event.Off  ignored by light.indoor.dimmerable: kitchen light

``describe schedule`` shows the fields of its type, the events it sends
(and those it passes on, for a protocol type that does), every appliance
it reaches with the events its type ignores, and the performers whose
protocol triggers start it:

.. code-block:: text

    $ homectl describe schedule "turn sonos off after 1 hours"
    source: my-home (revision bc860677b149)
    Name:    turn sonos off after 1 hours
    Type:    protocol.delay.own_events
    Source:  sonos/wakeup.yaml:8
    Fields:  when triggered performers: sonos triggers bath, timeout seconds: 3600

    Sends:
      notify events: home.appliance.sound.player.event.forced.Event.Off

    Reaches:
      APPLIANCE    TYPE          PERFORMER            THROUGH              IGNORES
      Sonos Bagno  sound.player  sonos commands bath  sonos commands bath  -

    Started by:
      PERFORMER            APPLIANCE    SOURCE
      sonos triggers bath  Sonos Bagno  sonos/bagno.yaml:11

An event carrying a value is shown with it (``sound.player.event.volume.Event
= 15``), and a value written where an event is expected is marked
``(not an event)``.

An appliance type
^^^^^^^^^^^^^^^^^

``describe type`` shows a type's states, with, for each, the events it
reacts to, the changes of state and its properties. It needs no
configuration.

.. code-block:: text

    $ homectl describe type light.presence
    source: automate-home 0.9.1
    Name:         light.presence
    Description:  A light automatically turned **off** when no one is supposed to be using it.
    Initial:      Off
    Fingerprint:  …

    States:
      Off  is_on: false
        reacts to: home.event.presence.Event, home.appliance.light.event.forced.Event
        home.appliance.light.event.forced.Event.On -> Forced On
      Forced On  is_on: true
        reacts to: home.event.presence.Event, home.appliance.light.event.forced.Event
        home.appliance.light.event.forced.Event.Not -> Off
        home.appliance.light.event.forced.Event.Off -> Off
        home.event.presence.Event.Off -> Off

The fingerprint changes whenever the type's behaviour does.

An event
^^^^^^^^

``describe event`` shows what every appliance type does with an event: the
changes of state it causes, the properties it sets and the states that keep
it.

.. code-block:: text

    $ homectl describe event sound.player.event.sleepy_volume.Event
    source: automate-home 0.9.1
    Name:   sound.player.event.sleepy_volume.Event
    Value:  int

    Used by:
      sound.player
        sets volume in: Sleepy Forced On
        kept by every state

    $ homectl describe event home.event.presence.Event
    source: automate-home 0.9.1
    Name:   home.event.presence.Event
    Values: On, Off

    Used by:
      light.indoor.dimmerable
        Forced On: home.event.presence.Event.Off -> Off
        ...

Which appliances, schedules… of a kind?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``--type`` keeps a type and the types under it, ``--collection`` what is
around the appliances of one collection of the web UI.

.. code-block:: shell

    homectl get appliances --type light             # light, light.presence, light.zone…
    homectl get appliances --collection Lights
    homectl get schedules --type protocol           # protocol, protocol.delay, protocol.delay.own_events…
    homectl get schedules --collection "Sound Players" -o yaml
    homectl get performers --collection "Sound Players"

A filter a kind doesn't have is an error:

.. code-block:: text

    $ homectl get groups --type x
    error: groups can't be filtered by --type

What can this appliance type do?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``get types`` lists the appliance types of the installed automate-home;
``get type NAME -o yaml`` adds its contract, found by exploring its state
machine:

* ``initial``: the state a new appliance starts in;
* ``states``: for each state, the events it ``reacts to``, the events it
  ``stores`` (so a later state can use them), its ``attributes`` and the
  event that ``forced`` it, if any. An attribute backed by an event names
  the event that sets it **in that state**;
* ``transitions``: ``[from, event, to]`` for every event value that changes
  the state;
* ``complete``: whether every reachable state was explored.

.. code-block:: text

    $ homectl get type light.presence -o yaml
    # source: automate-home 0.9.1
    kind: type
    name: light.presence
    description: A light automatically turned **off** when no one is supposed to be using
      it.
    initial: 'Off'
    complete: true
    states:
      Forced On:
        reacts to:
        - home.appliance.light.event.forced.Event
        - home.event.presence.Event
        ...
        attributes:
          is_on: true
        forced: home.appliance.light.event.forced.Event
      'Off':
        ...
    transitions:
    - - Forced On
      - home.appliance.light.event.forced.Event.Not
      - 'Off'
    - - Forced On
      - home.appliance.light.event.forced.Event.Off
      - 'Off'
    - - Forced On
      - home.event.presence.Event.Off
      - 'Off'
    - - 'Off'
      - home.appliance.light.event.forced.Event.On
      - Forced On

What will this event change?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

A property such as a volume is backed by a different event in each state.
Sending another state's event changes a value that isn't in use: nothing
fails, and the device doesn't change. The contract says which event sets
the volume in each state; in ``Sleepy Forced On`` it is the sleepy volume:

.. code-block:: text

    $ homectl get type sound.player -o yaml
    ...
      Sleepy Forced On:
        ...
        attributes:
          is_circadian_rhythm: false
          is_fading: false
          is_on: true
          playlist: sound.player.event.playlist.Event
          volume: sound.player.event.sleepy_volume.Event

Which events are there, and how do I write them?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``get events`` lists every event with its values. A name is the YAML tag
to write in a configuration, without the ``!``: an event with values is
followed by one of them (``!home.appliance.light.event.forced.Event.On``),
an event carrying a number or a string is written with it
(``!sound.player.event.volume.Event { value: 30 }``).

.. code-block:: text

    $ homectl get events
    source: automate-home 0.9.1
    NAME                                                         VALUES
    home.appliance.curtain.event.forced.Event                    Opened, Closed, Not
    home.appliance.light.event.forced.Event                      On, Off, Not
    ...
    sound.player.event.volume.Event                              int

    $ homectl get event home.appliance.light.event.forced.Event -o yaml
    # source: automate-home 0.9.1
    kind: event
    name: home.appliance.light.event.forced.Event
    values:
    - 'On'
    - 'Off'
    - Not

    $ homectl get events -o names | grep volume
    sound.player.event.fade_in.volume.Event
    sound.player.event.fade_in.volume_scale.Event
    sound.player.event.fade_out.volume.Event
    sound.player.event.fade_out.volume_scale.Event
    sound.player.event.sleepy_volume.Event
    sound.player.event.volume.Event
    sound.player.event.volume_scale.Event

.. raw:: latex

    \clearpage

What is wrong
-------------

``validate`` checks the whole configuration, and gives one finding a line,
``file:line: level: message [check]``. It builds the home as ``events``
does: the plugins the configuration uses must be installed, and
``!secret`` values are placeholders.

.. code-block:: text

    $ homectl validate
    source: my-home (revision bc860677b149)
    scenari.yaml:2: error: schedule 'exit home' (protocol, through 'comando luci primo piano', when 'exit home' fires) sends light.forced.Off, scene.Triggered to 'luce 27 primo piano cucina' (light.indoor.dimmerable), whose type ignores all of it [dead-delivery]
    sole.yaml:2: warning: schedule 'sunrise' (sun.sunrise, through 'comando luci') sends sun.phase.Sunrise to 31 appliances: light.presence ×13, light.zone ×7, light ×5, …, whose types ignore all of it [ignored-event]
    1 error, 1 warning

**Errors** are mistakes, the configuration doesn't do what it says; the
command exits with ``1``:

- ``configuration``: YAML that doesn't parse, a name defined twice in a
  kind, a reference to a performer or a group that doesn't exist;
- ``appliance-type``: an appliance type automate-home doesn't have;
- ``plugin``: a plugin the configuration names that can't be imported;
- ``build``: a trigger or a command its plugin can't make, a schedule its
  type rejects or that misses a field;
- ``dead-delivery``: a delivery whose events the appliance's type all
  ignores, when an event is clearly wrong for it (another type's event, a
  value that isn't an event) or its own protocol trigger sends it;
- ``unknown-state``: a state trigger waiting for a state no appliance it
  reaches has;
- ``delay-trigger``: a ``protocol.delay`` without a comment saying why
  "the replay is" wanted, a ``protocol.delay.own_events`` or
  ``.cancellable`` with ``notify more events``, a ``.cancellable`` with
  nothing cancelling it.

**Warnings** are wiring that does nothing or is worth a look; with
``--strict`` they fail too:

- ``ignored-event``: a general event (sun, sleepiness, alarm, …) sent,
  usually through a group of mixed types, to appliances whose type ignores
  it;
- ``another-states-property``: a property event a state trigger sends
  while the appliance is in a state taking the property from another event
  (a ``volume`` in Sleepy Forced On);
- ``empty-group``, ``unused-group``, ``empty-schedule``: a group no
  performer joins, a group no schedule sends to or names, a schedule
  sending to nobody;
- ``reached-twice``: a performer one schedule reaches through more than
  one group, whose commands run twice;
- ``always-send``: a main performer, or one without a role and without
  triggers, with a command sending even when the state doesn't change,
  sent on every change of its appliance, the web UI's too;
- ``no-role`` (a warning), ``role`` and ``second-main``: a performer
  without a role, a performer with what its role forbids (commands in an
  input performer, triggers in a main one), a second main performer of an
  appliance.

Where the web UI won't behave like a button, for appliances whose
performers all have roles:

- ``ui-misses-button-commands``: an action performer whose button takes
  the appliance into a state and sends commands its main performer
  doesn't have: the same state set from the web UI doesn't send them;
- ``ui-misses-button-timers``: a ``protocol.delay`` or ``protocol.timer``
  schedule started by such a button, sending to the same appliance later:
  the web UI doesn't start it, a ``state.entering.delay`` schedule would;
- ``sent-twice``: an action performer with triggers and the main
  performer sending the same command to the same device;
- ``carrier-event``: a state schedule reaching only action performers,
  whose events only carry their commands: they belong in the main
  performer, following the change.

``-o yaml`` and ``-o json`` give the findings as data, with a count by
check.

Where the wiring repeats itself
-------------------------------

``lint --duplication`` reports what repeats itself in the configuration, as
written: nothing is built. It is a report, never an error, and it exits
with ``0``. Each finding is ``file:line: message [detector]``, with the
repeated items under it:

.. code-block:: text

    $ homectl lint --duplication --appliance "Sonos Bagno"
    source: my-home (revision bc860677b149)

    appliances/Sound Players/Sonos Bagno.yaml:189: 7 state.entering.delay schedules 'fade in vol # bagno' differ only in notify events, and timeout expires [schedule-family]
        NAME                  NOTIFY EVENTS                          AND TIMEOUT EXPIRES  SOURCE
        fade in vol 4 bagno   sound.player.fade_in.volume_scale 40   225                  appliances/Sound Players/Sonos Bagno.yaml:189
        fade in vol 5 bagno   sound.player.fade_in.volume_scale 50   450                  appliances/Sound Players/Sonos Bagno.yaml:198
        …
        automate-home: the event values change step by step, like a ramp; a state or an attribute (start, end, duration) of the appliance would replace these schedules (/appliance-state-machine, "A new state instead of more wiring")

    1 schedule-family

The detectors:

- ``schedule-family``: schedules of one type whose names differ only by a
  number, and three or more differently named ones sending the same
  events to the same targets, differing only in values. The varying
  values are side by side. When the events' values change step by step,
  the finding says the fix belongs in automate-home;
- ``repeated-address``: a protocol trigger address (and scene number) in
  more than one performer, with the events each one sends;
- ``identical-commands``: performers of one appliance with the same
  commands;
- ``single-link-group``: a group one performer joins and one schedule
  sends to: the schedule can name the performer;
- ``repeated-wiring``: appliances of one type wired the same way,
  differing only by names and addresses.

``--appliance NAME`` keeps what is about one appliance. The format has no
loops or templates on purpose: the report shows the repetition, so it can
be removed where it comes from.

Changing the configuration
--------------------------

``homectl apply`` writes resources into the configuration's files, by kind
and name: it creates the ones that don't exist and updates the others. The
file holds whole resources, as ``homectl get -o yaml`` prints them, in one
or more documents, a resource or a list of them each:

.. code-block:: text

    $ homectl get schedule "fade in vol 4 bagno" -o yaml > step.yaml
    $ # change its timeout in step.yaml
    $ homectl apply -f step.yaml --dry-run
    --- a/appliances/Sound Players/Sonos Bagno.yaml
    +++ b/appliances/Sound Players/Sonos Bagno.yaml
    @@ -193,7 +193,7 @@
       when appliance state became: "Fade In"
    -  and timeout expires: 225
    +  and timeout expires: 230
    source: would write appliances/Sound Players/Sonos Bagno.yaml (1 changed)
    $ homectl apply -f step.yaml
    source: wrote appliances/Sound Players/Sonos Bagno.yaml (1 changed)
    source: revision 252b0dd20037 -> 6ccd9d632217

``-f -`` reads the standard input.

Only what changed is written:

- a resource that exists is rewritten where it is, field by field. A field
  whose value is the same keeps its text and its comments; a changed or new
  field takes its text from the file given, comments included; a field the
  file leaves out goes, with the comments right above it. A field left out
  that has a default (``events: []``, ``for performers: []``…) is the same
  as the default;
- a new resource goes to ``--into FILE``, if given; else next to what it is
  for: a performer in its appliance's file, a schedule in the file of the
  first performer, or else the first group, it reaches; else an appliance in
  ``appliances/<collection>/<name>.yaml``, a group or a schedule in
  ``shared/<name>.yaml``.

Nothing is written when the change adds an error: the whole configuration
is checked, as ``homectl validate`` checks it, with the files changed, in a
copy, before any file is written. Each file is then written to a temporary
file and renamed over the old one. ``homectl apply`` never runs git: commit
the change yourself.

``homectl edit appliance NAME`` opens what ``homectl get appliance NAME
--related -o yaml`` shows in ``$VISUAL``, else ``$EDITOR``, else ``vi``.
Once it's saved and closed, what changed is written as ``apply`` writes it.
When the change adds an error nothing is written, and the edited text is
kept in a file, to fix and give to ``homectl apply -f``. Taking a resource
out of the text doesn't delete it:

.. code-block:: text

    $ homectl edit appliance "Sonos Bagno"
    source: wrote appliances/Sound Players/Sonos Bagno.yaml (1 changed)
    source: revision 252b0dd20037 -> 6ccd9d632217

``homectl delete KIND NAME`` deletes a resource, with the comments right
above it; its file goes when no resource is left in it. A resource that
something refers to is kept:

.. code-block:: text

    $ homectl delete performer "sonos commands bath"
    error: performer 'sonos commands bath' is referred to, nothing was deleted:
      schedule 'choose next user bath' lists it in 'for performers'
      schedule 'choose previous user bath' lists it in 'for performers'
    --cascade deletes what needs it and takes it out of the lists

``--cascade`` lists what deleting it also does, and asks before doing it
(``--yes`` doesn't ask):

- what needs it is deleted too: the performers of an appliance, the
  schedules a performer or a group starts (``when triggered performers``
  and the other fields of a schedule's type naming performers);
- its name is taken out of the lists naming it (``in groups``, ``for
  groups``, ``for performers``), each list keeping its style; a list left
  empty goes;
- a schedule left sending to nobody is deleted, and so is a group whose
  performers are all deleted.

Like ``apply``, ``edit`` and ``delete`` write nothing when the change adds
an error, take ``--dry-run``, and never run git.

Building around an appliance
----------------------------

Commands that add one resource, or one name to a list, without writing
YAML:

.. code-block:: text

    $ homectl create appliance "luce cucina" --type light --collection Lights
    $ homectl add performer "luce cucina" "comando luce cucina" --role main
    $ homectl create group "luci" --description "every light"
    $ homectl join "comando luce cucina" "luci"
    $ homectl create schedule "sera" --type cron --group "luci" \
          --set "hour=20" --set "notify events=[ !home.appliance.light.event.forced.Event.On ]"
    $ homectl target "sera" "comando luce cucina"

- ``create appliance|group|schedule NAME`` writes a new resource where
  ``apply`` would (``--into FILE``, or next to what it is for). A schedule's
  own fields are given with ``--set FIELD=VALUE``, the value as YAML, tags
  included; its targets with ``--group`` and ``--performer``, both
  repeatable. A name already taken is refused.
- ``add performer APPLIANCE PERFORMER --role ROLE`` gives the appliance a
  performer, with its role (``input``, ``main`` or ``action``, see
  ``CONFIGURATION_FORMAT.md``) and without triggers or
  commands yet, in the appliance's file. ``remove
  performer APPLIANCE PERFORMER`` deletes one of its performers, as
  ``delete performer`` does.
- ``join|leave PERFORMER GROUP`` change the performer's ``in groups``,
  ``publish|unpublish SCHEDULE GROUP`` the schedule's ``for groups`` and
  ``target|untarget SCHEDULE PERFORMER`` its ``for performers``: the list
  keeps its style, a block list gets a line like its last, and a list left
  empty goes. Taking out a schedule's last target warns that it sends to
  nobody.

Then the performer's protocol triggers and commands, plugin messages
written with the fields their ``make_from_yaml`` takes:

.. code-block:: text

    $ homectl explain knx_plugin.trigger.dpt_switch
    knx_plugin.trigger.dpt_switch.Off  trigger  A trigger triggered when
    knx_plugin.trigger.dpt_switch.On   trigger  A trigger triggered when
    $ homectl explain knx_plugin.trigger.dpt_switch.On
    knx_plugin.trigger.dpt_switch.On: a protocol trigger

      A trigger triggered when

        1) it has some ASAPs in common with the compared Description and
        2) the knx_stack.datapointtypes.DPT described in the compared Description received from bus is equal
           to the knx_stack.datapointtypes.DPT described by the trigger

    fields:
      addresses  required      list[int]
      events     default None  home.Event

    add it with:
      homectl add trigger PERFORMER --message knx_plugin.trigger.dpt_switch.On --address ADDRESS [--event EVENT]
    $ homectl add trigger "pulsante luce cucina" --message knx_plugin.trigger.dpt_switch.On \
          --address knx.luce_cucina --event forced.Event.On
    $ homectl add command "comando luce cucina" --message knx_plugin.command.dpt_switch.OnOff \
          --address knx.luce_cucina
    $ homectl remove trigger "pulsante luce cucina" --event forced.Event.On

- ``explain MESSAGE`` says what a message is, its fields, which are
  required, and the ``add`` command for it; ``explain PLUGIN`` (or a module
  in it) lists its messages.
- ``add trigger|command PERFORMER --message MESSAGE`` adds one at the end
  of the performer's ``triggers`` or ``commands``. ``--address`` (repeatable)
  gives its ``addresses``, names in ``addresses.yaml``; ``--event``
  (repeatable, triggers only) the events it notifies, as the appliance's
  type names them (``forced.Event.On``) or in full; ``--set FIELD=VALUE``
  any other field. A field the message doesn't take, or one it needs and
  isn't given, is refused before anything is checked.
- ``remove trigger|command PERFORMER`` takes out the one with the
  ``--message``, ``--address`` and ``--event`` given, and the fields given
  with ``--where FIELD=VALUE`` (repeatable), e.g. ``--where
  entity_id=light.tree`` for a Home Assistant message, which has no
  addresses; when none or more than one match, it lists them.

On a terminal, these commands ask for what they need and weren't given,
offering what automate-home, the plugins and the configuration have: the
appliance types and collections for ``create appliance``, the schedule
types for ``create schedule``; for ``add trigger|command``, the messages of
the plugins the configuration uses, the names in ``addresses.yaml`` (those
of the message's protocol first), the events the appliance's states react
to, with the states reacting to each, and any other field the message
needs, as YAML. A number picks a choice, any other text is taken as
written. The questions go to stderr.

.. code-block:: text

    $ homectl add trigger "pulsante luce cucina"
    the plugin's trigger (--message):
      1) knx_plugin.trigger.dpt_switch.Off  A trigger triggered when
      2) knx_plugin.trigger.dpt_switch.On   A trigger triggered when
      …
    a number, or a name: 2
    its addresses, names in addresses.yaml (--address):
      1) knx.luce_cucina  3641
      …
    numbers or names, separated by commas: 1
    the events it notifies (--event):
      …
      6) forced.Event.On   Off, Forced On, On, Forced Off
    numbers or names, separated by commas (none: just enter): 6

Not on a terminal (a script, a pipe, CI) nothing is asked: the command
fails and names the option it needs (``error: --type is needed: give it,
or run homectl on a terminal to be asked for it``).

They all write as ``apply`` does: nothing when the change adds an error,
``--dry-run`` to see the change first. A warning the change adds is shown,
and the change written: a group left empty, an event an appliance ignores
when it's a general one, a property sent while the appliance takes it from
another state's event (``volume`` in Sleepy Forced On), or a command that
sends on every web UI change in a performer without triggers.

Giving performers their roles
-----------------------------

A configuration written before roles (``input``, ``main``, ``action``, see
``CONFIGURATION_FORMAT.md``) is migrated by proposing a role for each performer without one:

.. code-block:: text

    $ homectl propose roles --appliance "Sonos Sala"
    source: my-home (revision 4e9f73713d22)
    PERFORMER                            APPLIANCE   ROLE    SURE   WHY
    sonos triggers lounge                Sonos Sala  input   yes    triggers only
    sonos commands lounge                Sonos Sala  main    check  the most commands of the 4 performers of 'Sonos Sala' without triggers
    force sonos lounge circadian rhythm  Sonos Sala  action  yes    its triggers run its own commands
    force on sonos lounge                Sonos Sala  input   check  main 'sonos commands lounge' already sends all its commands: take them out
    join kitchen group lounge            Sonos Sala  action  check  besides main 'sonos commands lounge', run by 'greeting join group' (state.entering.delay, Greeting)
    …
    source: 12 performers without a role, 6 to check
    $ homectl propose roles --write
    $ homectl set role "sonos commands lounge" main

- a performer without commands is an ``input``, sure;
- one with triggers and commands an ``action``, sure, unless the main
  performer already has all its commands: then it is probably a button
  forcing a state, an ``input`` once its commands are taken out (check);
- one with commands only is ``main`` when it is the only one of its
  appliance, sure. With several, the one with the most commands is
  proposed as main and the others as actions, with the schedules running
  them (check): merge into main what should follow every change.

``--write`` writes the sure ones, as ``apply`` does (``--dry-run`` to see
them first); ``set role PERFORMER ROLE`` writes one, for those to check.
An appliance runs by role once all its performers have one.

What the brain runs
-------------------

The configuration homectl reads (the source) and the one the brain loaded
at its start (live) can differ: the files changed after the brain started.
To tell, the brain publishes what it loaded in Redis, under
``config:<node>`` (``config:brain``, from ``my_node_name``), and sends its
revision on the channel of the same name:

- the revision, and the resources and addresses it was computed from,
  without secrets (a ``!secret`` keeps only its key);
- the versions of automate-home and of the plugins it imported;
- the contract fingerprint of each appliance's type;
- when it was loaded, from which directory and which files, and the file
  and line of each resource.

It does so once Redis answers, without delaying the start: the contract
fingerprints take a few seconds to compute. If Redis doesn't answer, the
brain logs it and runs as usual.

.. code-block:: text

    $ redis-cli get config:brain | python3 -m json.tool | head
    {
        "addresses": {...},
        "contracts": {"Sonos Bagno": "4f0c…", ...},
        "directory": "/home/user/my-home",
        "files": ["appliances/Sound Players/Sonos Bagno.yaml", ...],
        "format": 2,
        "loaded_at": "2026-12-23T08:00:00+00:00",
        "node": "brain",
        "resources": [...],
        "revision": "252b0dd20037…",
        "sources": {"appliance/Sonos Bagno": ["appliances/Sound Players/Sonos Bagno.yaml", 2], ...},
        ...

Source and live
^^^^^^^^^^^^^^^

homectl compares two configurations:

- the **source**: the configuration directory homectl reads, as every
  other command does (``--config``, ``$HOMECTL_CONFIG``, the
  ``project_dir`` of ``configuration.ini``, the current directory);
- **live**: what a node loaded at its start, as it published it in Redis.

Which files the source is depends only on where homectl runs: a working
tree on your computer, the files the brain loads on the host. homectl
can't tell them apart, and compares only those two: to know whether the
brain runs a commit, check out that commit and compare it with live.

Reading Redis
^^^^^^^^^^^^^

Redis's address and the nodes' names come from the ``[project]`` section
of the ``configuration.ini`` the nodes start with (``redis_host``,
``redis_port``, ``my_node_name``, ``other_nodes_names``): the one
``--ini`` names, or the one in the current directory. Redis answers only
on the home network: away from it, homectl says it can't reach it.

``homectl status``
^^^^^^^^^^^^^^^^^^

.. code-block:: text

    $ homectl --ini configuration.docker.ini status
    source: my-home (revision 9c41e0f7a2b3)
    NODE                 REVISION      LOADED                     AUTOMATE-HOME  STATUS
    brain                9c41e0f7a2b3  2026-12-24 08:00:00+00:00  0.9.1          in sync
    ws                   252b0dd20037  2026-12-23 08:00:05+00:00  0.9.1          behind brain
    prometheus-exporter  -             -                          -              not published

A node is ``in sync`` when it runs the source's revision, ``source
differs`` when it runs another one: which is newer, revisions don't say.
On the host it means the files changed since the node started, until it
restarts. A listener is ``behind brain`` when it runs another revision
than the brain: it hasn't rebuilt yet, or couldn't (its log says why).
``not published`` when Redis holds nothing from it, e.g. a listener of
an automate-home that doesn't publish, ``unreadable`` when what it published can't be
read, e.g. it was published in another format by another automate-home.

``homectl diff``
^^^^^^^^^^^^^^^^

What differs from live to the source, resource by resource: what the
node would change if it loaded the source: ``added``, ``removed`` or ``changed``, each with a unified diff
of its YAML, and the addresses. ``--names`` lists only the resources, a
letter before each. ``--node`` compares another node than the brain. Like
diff(1), it exits with 0 when they are the same, 1 when they differ, 2
when it can't compare them.

.. code-block:: text

    $ homectl --ini configuration.docker.ini diff
    --- live: brain (revision 252b0dd20037, loaded 2026-12-23 08:00:00+00:00)
    +++ source: my-home (revision 9c41e0f7a2b3)
    changed group/sound players commands for wakeup bath
    --- live: sonos/bagno.yaml:1
    +++ source: sonos/bagno.yaml:1
    @@ -1,3 +1,3 @@
     kind: group
     name: sound players commands for wakeup bath
    -description: null
    +description: the bathroom's

``--live``
^^^^^^^^^^

``homectl get`` and ``homectl describe`` read what the brain runs with
``--live`` (another node with ``--node``), instead of the configuration's
files. Its first line names it: ``live: brain (revision 252b0dd20037,
loaded …)``. Each resource keeps the file and line it was loaded from. It
needs only the ``configuration.ini``, without the configuration
directory. Appliance types and events come from automate-home, not from
a node: ``--live`` doesn't apply to them.

Listeners follow the brain
^^^^^^^^^^^^^^^^^^^^^^^^^^

A listener (the web server, the Prometheus exporter) built with
:class:`home.builder.listener.BrainResources` takes its configuration
from the brain, not from files:

- at its start it waits for the brain's ``config:brain``, and builds its
  homes from it;
- it subscribes to the ``config:brain`` channel: on a new revision it
  rebuilds them and replaces its Redis gateway, and tells the listener
  (``on_loaded``), e.g. to reload its pages; a revision that can't be
  built is logged, and the listener keeps the one it runs;
- it publishes the revision it runs under its own node (``config:ws``),
  for ``homectl status``.

Addresses come with the brain's configuration. Secrets don't: a
listener reads them from the ``secrets.yaml`` of a directory it is
given, or uses a placeholder for each (a sun trigger's times are then
wrong).

Upgrading automate-home
-----------------------

The wiring is written for the appliance types of one automate-home: their
states, the events they react to, their transitions. ``contracts.lock.yaml``,
in the configuration directory, keeps the contract each appliance's wiring
was accepted with, and ``contract check`` compares it with the automate-home
installed. The lock file is generated: never edit it by hand.

.. code-block:: text

    $ homectl contract check
    source: my-home (revision bc860677b149)
    Sonos Cucina (sound.player): the contract changed since automate-home 0.8.0
      state added: Greeting
      transition added: Off --home.event.presence.Event.On--> Greeting
      …
      property Greeting: volume from sound.player.event.volume.Event, shared with Forced Circadian Rhythm, Forced Off, Forced On, Off: does this state need its own value?
    112 appliances: 1 changed, 111 unchanged

For each appliance whose contract changed it lists the states, event types
and transitions added or removed, and:

- ``affected``: the wiring a removed state or event type leaves behind, a
  schedule waiting for the state, a schedule or one of the appliance's
  protocol triggers sending the event;
- ``nothing waits for it``: a new state no state trigger of the appliance
  waits for yet;
- ``property``: where a new state takes each of its values from, its own
  event or one shared with other states. Decide whether it needs its own
  value in the configuration.

It also lists the appliances that aren't locked yet, and those locked but
gone. It exits with ``1`` when there is any of them, so a contract change
fails CI before it is deployed.

The procedure, after installing a new automate-home:

1. ``homectl contract check``;
2. fix the wiring it reports as affected, and wire the new states and
   properties that need it; ``homectl validate`` checks the result;
3. ``homectl contract accept`` the appliances reviewed: by name, every
   appliance of a type with ``--type TYPE``, or all of them with ``--all``,
   which also forgets the appliances gone. It writes the lock file only;
4. commit the configuration with its lock file.

Each appliance has its own entry, so accepting one doesn't accept the
others of the same type. The contracts themselves are written once, by
fingerprint, as readable data: reviewing a diff of the lock file needs no
old automate-home.

Output formats
--------------

``-o`` chooses the format:

``table`` (the default)
    one line per resource, after a ``source:`` line.

``yaml``
    one document per resource, each after a comment with its source.

``json``
    a list, even for a single resource.

``names``
    one name per line.

With ``json`` and ``names`` the ``source:`` line goes to the standard
error, so the standard output can be piped:

.. code-block:: shell

    homectl get appliances --type light -o names | wc -l
    homectl get performers --appliance "Sonos Bagno" -o json | jq '.[].name'
    homectl get type light.presence -o json | jq '.[0].transitions[]'
    for name in $(homectl get appliances --type light -o names); do …; done

Exit status
-----------

``0`` on success, ``1`` for an unknown kind, a resource that doesn't exist,
a filter a kind doesn't have, ``--related`` without one appliance, or a
configuration that can't be read:

.. code-block:: text

    $ homectl get appliance nobody
    error: appliance 'nobody' not found
    $ homectl get things
    error: unknown kind 'things', choose one of: appliances, performers, groups, schedules, types, events
    $ homectl describe appliance nobody
    error: appliance 'nobody' not found
    $ homectl describe things x
    error: can't describe 'things', choose one of: appliance, performer, group, schedule, type, event
    $ homectl events
    error: give either an EVENT or --appliance NAME
    $ homectl graph group luci
    error: can't graph 'group', choose one of: appliance, type

``homectl validate`` exits with ``1`` when it finds an error, or, with
``--strict``, a warning.
``homectl contract check`` exits with ``1`` when an appliance's contract
changed, an appliance isn't locked, or a locked one is gone.
``homectl lint`` exits with ``0`` whatever it finds.

A list with nothing in it isn't an error: it exits with ``0``, and says so on
the standard error. A table then has only its ``source:`` line:

.. code-block:: text

    $ homectl get appliances --collection Terrazzo
    source: my-home (revision bc860677b149)
    no appliances found with --collection 'Terrazzo'

Problems in the configuration are warnings, not errors.

.. raw:: latex

    \clearpage

Command reference
-----------------

Every command, with what ``homectl COMMAND --help`` prints. The options
before the command (``--config``, ``--ini``) work after it too.

.. homectl-reference::
