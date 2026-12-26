Why automate-home
=================

A natural question is: *why not just do all of this in Home Assistant?*

Home Assistant is unmatched as a **device gateway**. It discovers and talks
to an enormous range of hardware, and ships a polished UI, a mobile app,
dashboards and voice assistants. automate-home would never do those as
well. That is why the `Home Assistant plugin
<https://github.com/majamassarini/automate-home-assistant-plugin>`_ exists:
Home Assistant talks to the devices, and automate-home runs the
**behaviour** on top of them.

automate-home is built for **stateful appliance behaviour**: a light, a
curtain or a sound player that reacts to several independent sources
(presence, sleepiness, the sun, timers, a button pressed by someone, a
device echoing a command) and combines them into a few **explicit, named
states**. The sections below explain what that gives you, each with an
example and how Home Assistant does the same.

.. contents::
   :local:
   :depth: 1

Behaviour is written once, in the appliance type
------------------------------------------------

An appliance type, say ``sound.player``, is written **once**: its states,
its transitions, its guards. Every speaker in the house reuses the same,
already-tested logic. A home's configuration only says how each one is
wired: which button and which schedules send it events, which device
commands its states become.

automate-home has 24 types: lights (plain, presence, zone, dimmable, hue),
sockets (presence, Christmas, energy guard), curtains (outdoor, bedroom,
blackout), sound players, sprinklers, presence thermostats, alarms and
sensors. Their behaviours are built in: forced states, circadian rhythm,
lux balancing, presence, sleepy volume, fade in and out, greeting, alarm.

**Example.** A bedroom speaker and a kitchen speaker are both
``sound.player``. They wake people up the same way, with a fade in, and
use a lower volume when someone switches them on at bedtime. Only their schedules,
playlists and volumes differ, in their own YAML files.

**In Home Assistant** the same behaviour is several automations, helpers
and templates, built again in each home.
`Blueprints <https://www.home-assistant.io/docs/blueprint/>`_ share them:
"a script, automation, or template entity configuration where some parts
have been left blank". A blueprint is copied into each automation; the
automations don't know about each other, and the behaviour and the wiring
live together.

A manual override is a state
----------------------------

When a smart home acts on your devices, someone else is in charge of them
besides you. When you and the system disagree, **you should win**. And when
the system leaves something as it is, everyone should see **why**.

In automate-home, a button press **forces** the appliance: it moves to
Forced On or Forced Off. Sensors and schedules don't switch it back, unless
its type says so: a zone light, for example, turns off in full daylight.
The forced state shows in the web UI, in Grafana and in the logs.

**Example.** Someone switches the hall light on from the wall button,
because they are coming back in a minute. The light goes to Forced On. The
presence sensor sees people come and go, and the light stays on. Anyone
looking at the web UI sees Forced On, and the Why page shows the button
press as the reason.

**In Home Assistant** an automation turns the light off when the sensor
says nobody is there, whoever switched it on. Keeping a manual choice is a
pattern each home builds, usually with an ``input_boolean`` that the
automations check.

Tested with behave scenarios
----------------------------

Every state and transition of every type is described by behave scenarios:
134 scenarios with about 3,600 example rows, in ``home/features/``. They
run in seconds and pin down how each appliance reacts to each event in each
state.

**Example.** While the sound player's Sleepy Forced On state was being
written, the scenarios caught two subtle bugs:

- a stale event replayed on unforcing started the fade in again;
- the speaker's own echo of a command bounced the appliance back to Off a
  few milliseconds after it entered the new state.

Both are timing and ordering bugs that are hard even to notice when the
only test is to press a button on a real device and watch.

**In Home Assistant** an automation is tried on the running home: the
editor can
`test a condition, run an action, and show live condition indicators
<https://www.home-assistant.io/docs/automation/testing/>`_. There is no
test suite for an automation's behaviour.

Checked before it runs
----------------------

``homectl`` reads the configuration and the appliance types together, and
finds mistakes without running the home:

.. code-block:: text

    $ homectl validate
    scenari.yaml:2: error: schedule 'exit home' (…) sends light.forced.Off, scene.Triggered to
      'luce 27 primo piano cucina' (light.indoor.dimmerable), whose type ignores all of it [dead-delivery]
    sole.yaml:2: warning: schedule 'sunrise' (…) sends sun.phase.Sunrise to 31 appliances
      (…), whose types ignore all of it [ignored-event]

It also finds a volume or a brightness sent while the appliance is in a
state that takes it from another event, and commands sent on every change.
``homectl describe appliance NAME`` shows, for each state, the events it
reacts to, who sends them, and those that nothing sends.

When automate-home is upgraded, ``contracts.lock.yaml`` tells what changed
for each appliance's wiring:

.. code-block:: text

    $ homectl contract check
    Sonos Cucina (sound.player): the contract changed since automate-home 0.8.0
      state added: Greeting
      transition added: Off --home.event.presence.Event.On--> Greeting

**In Home Assistant** the configuration check
`finds syntax errors <https://www.home-assistant.io/docs/automation/testing/#checking-your-yaml-configuration>`_.
Whether an automation does what it should is seen on the running home.

It explains what it did, and what it will do
--------------------------------------------

When the system acts on your behalf and you don't know why, you lose the
feeling of being in control. The more automations a home has, the more
likely it looks like it's gone haywire, unless it can say exactly what
happened.

The brain records every delivery for 7 days: its source, each event's
outcome (it changed the state, stored a value, was ignored or disabled),
the cause, followed across appliances and timers, the commands sent, and
the timers armed and cancelled. The web UI shows it:

- **Why:** the chain of causes of a change, and everything it caused;
- **the appliance page:** what can happen next from the current state, who
  sends each event and when it's due, and which events nothing sends;
- **What's next:** the timers armed and the scheduled runs, live.

**Example.** At 7:00 a schedule sends Awake to the bedroom speaker. It moves
to Fade In, and timers raise the volume step by step. The Why page shows
the schedule as the cause of the fade and of each step; What's next shows
the steps still to come.

**In Home Assistant**
`traces <https://www.home-assistant.io/docs/automation/troubleshooting/>`_
show each automation run in detail: the last 5 runs by default, and a YAML
automation needs an ``id`` to have them. The activity log names the
automation or script that changed an entity. There is no view of what can
change a device, and no list of what will happen tonight.

A web UI generated from the wiring
----------------------------------

`automate-ws <https://github.com/majamassarini/automate-ws>`_ builds each
appliance's page from its live state and from the same configuration that
drives it:

- **Inputs:** every protocol trigger, and the address it listens on;
- **Outputs:** every command, and the address it writes to;
- **What can happen next:** each event, the state it leads to, and who
  sends it;
- the history of the events that led to the current state.

There is no dashboard to design or keep in sync: the page is the wiring.

**In Home Assistant** dashboards are designed separately from the
automations: a card shows an entity's state and history, and the
automations that act on it are read elsewhere.

Reacting to streams of protocol messages
----------------------------------------

Protocol triggers react not just to one message on the bus, but to patterns
in a stream of them, and send the result straight to the appliance:

- ``protocol.mean.GreaterThan``, ``LesserThan``, ``InBetween``: average a
  sensor's readings and fire only when the **mean** crosses a threshold,
  for example wind or outdoor light as strong, weak or in between, so one
  noisy reading doesn't flip a curtain back and forth;
- ``protocol.multi.Trigger``: combine several triggers with positive and
  negative logic, for example four zone sensors into one "the zone is
  occupied, or empty" event;
- ``protocol.enum.Trigger``: step through a list of events at each message,
  for example a wall button cycling through the users whose preferences a
  speaker plays;
- ``protocol.timer.Trigger``: send a follow-up event some seconds later,
  for example a scene that undoes itself.

**In Home Assistant** helpers do most of this, from the UI:
`Statistics <https://www.home-assistant.io/integrations/statistics/>`_
(the mean over a window),
`Threshold <https://www.home-assistant.io/integrations/threshold/>`_
(a range, with hysteresis),
`Group <https://www.home-assistant.io/integrations/group/>`_ (any or all
of several sensors) and
`Timer <https://www.home-assistant.io/integrations/timer/>`_. Each helper is
an entity of its own, and an automation connects it to the device.

One appliance, several protocols
--------------------------------

An appliance only knows **what** it should be: "the light should be on".
Its performers turn that into protocol commands, and turn protocol messages
back into events. One appliance can be wired to devices speaking different
protocols, each doing its part, and the user sees **one** light with one
state.

**Example.** A LIFX bulb is switched by a KNX wall switch. The switch
turns the light on in its circadian rhythm; LIFX commands set the bulb's
brightness and colour through the day. It is one ``light.indoor.hue``
appliance, tested like every other.

**In Home Assistant** the unit is the entity, usually one per device and
integration. A `light group <https://www.home-assistant.io/integrations/group/>`_
controls several lights as a whole; splitting the job across protocols
(power from one, colour from another) is up to automations.

The configuration is text, in git
---------------------------------

The configuration is YAML, one file per appliance, kept in git and reviewed
like code. Secrets stay in their own file, out of the repository.
``homectl`` creates and changes it without writing YAML by hand, and checks
every change before writing it:

.. code-block:: text

    $ homectl create appliance "luce cucina" --type light --collection Lights
    $ homectl add performer "luce cucina" "pulsante luce cucina"
    $ homectl add trigger "pulsante luce cucina" --message knx_plugin.trigger.dpt_switch.On \
          --address knx.luce_cucina --event forced.Event.On

**In Home Assistant** automations are YAML too
(the UI `writes them to automations.yaml
<https://www.home-assistant.io/docs/automation/yaml/>`_), and most of the
setup is done in the UI.

Where Home Assistant is better
------------------------------

- **Devices:** thousands of integrations. automate-home talks to KNX,
  Sonos, LIFX, and Home Assistant itself.
- **No code needed:** UI editors for everything, mobile apps, voice, an
  energy dashboard, users. automate-home needs YAML, and a new behaviour is
  Python: a new state in a type.
- **Community:** a large community, blueprints and documentation.
  automate-home has one maintainer and no installer.
- **Editing in the UI:** the automate-home web UI doesn't edit the
  configuration yet.

Who it is for
-------------

- Homes with many devices of a few kinds and recurring behaviours: lights,
  curtains, sound, sprinklers, heating.
- Anyone who wants the behaviour versioned, reviewed and tested before it
  reaches the house.
- Anyone who wants to know why something happened, and what will happen
  next, without reading logs.
- KNX installations.
- Home Assistant users whose automations got tangled: keep Home Assistant
  for the devices, and move the behaviour.

In short: use Home Assistant for **connectivity**: discovering and
commanding devices, dashboards, notifications, voice. Use automate-home when
the **behaviour** is the hard part: several states, several event sources,
and edge cases worth getting right and keeping right.
