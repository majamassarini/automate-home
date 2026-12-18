.. _homectl:

homectl
=======

``homectl`` reads a configuration **without running it**: no brain, no
Redis, no devices. It answers questions about the automations themselves,
and every answer points to the file and the line it comes from, so the next
step is an edit rather than a search.

It also lists the appliance types and the events of the installed
automate-home, with what each type does with each event, before you wire
anything to it.

.. code-block:: shell

    pip install automate-home
    homectl --help

Commands follow the ``kubectl`` style: ``homectl get KIND [NAME]``, where
``KIND`` is one of ``appliances``, ``performers``, ``groups``,
``schedules``, ``types`` and ``events``, in the singular or the plural.

.. note::
  ``homectl`` is read-only for now: ``describe``, the event flow, validation
  and writing to the configuration come next.

.. raw:: latex

    \clearpage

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
      events: [ !switch.Event.Off ]
      events_disabled: [ !presence.Event.On ]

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
          events: [ !forced.Event.On ]
      commands: []

``my-home/sonos/wakeup.yaml``: wake up at 7:00, and switch the player off
an hour after its button was pressed

.. code-block:: yaml

    - kind: schedule
      name: wake up
      type: cron
      for groups: [sound players commands for wakeup bath]
      hour: 7
      minute: 0
      notify events: [ !sound.player.Event.FadeIn ]
    - kind: schedule
      name: turn sonos off after 1 hours
      type: protocol.delay.own_events
      for performers: [sonos commands bath]
      when triggered performers: sonos triggers bath
      timeout seconds: 3600
      notify events: [ !switch.Event.Off ]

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
    source: my-home (revision 071cb7137c6b)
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
    source: my-home (revision 071cb7137c6b)
    NAME                 APPLIANCE    GROUPS                                  TRIGGERS  COMMANDS  SOURCE
    sonos commands bath  Sonos Bagno  sound players commands for wakeup bath  0         1         sonos/bagno.yaml:4
    sonos triggers bath  Sonos Bagno                                          1         0         sonos/bagno.yaml:11

    $ homectl get groups --appliance "Sonos Bagno"
    source: my-home (revision 071cb7137c6b)
    NAME                                    PERFORMERS  DESCRIPTION  SOURCE
    sound players commands for wakeup bath  1                        sonos/bagno.yaml:1

    $ homectl get schedules --appliance "Sonos Bagno"
    source: my-home (revision 071cb7137c6b)
    NAME                          TYPE                       TO                                      SOURCE
    wake up                       cron                       sound players commands for wakeup bath  sonos/wakeup.yaml:1
    turn sonos off after 1 hours  protocol.delay.own_events  sonos commands bath                     sonos/wakeup.yaml:8

``-o yaml`` shows the whole wiring, with the tags as they are written
(``!address`` and ``!secret`` are not resolved) and a comment with the
source of each resource. The output is valid YAML, and can be read back.

.. code-block:: text

    $ homectl get performer "sonos triggers bath" -o yaml
    # source: my-home (revision 071cb7137c6b)
    # sonos/bagno.yaml:11
    kind: performer
    name: sonos triggers bath
    for appliance: Sonos Bagno
    in groups: []
    triggers:
    - !knx_plugin.trigger.dpt_switch.On
      addresses:
      - !address 'knx.sonos_bagno_switch'
      events:
      - !forced.Event.On ''
    commands: []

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
a filter a kind doesn't have, or a configuration that can't be read:

.. code-block:: text

    $ homectl get appliance nobody
    error: appliance 'nobody' not found
    $ homectl get things
    error: unknown kind 'things', choose one of: appliances, performers, groups, schedules, types, events

Problems in the configuration are warnings, not errors.

.. raw:: latex

    \clearpage

Reference
---------

.. automodule:: home.cli

.. automodule:: home.cli.get

.. automodule:: home.cli.kinds

.. automodule:: home.cli.target

.. automodule:: home.cli.output

.. automodule:: home.appliance.contract
