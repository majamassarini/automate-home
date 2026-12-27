Why automate-home
=================

automate-home has one goal: **automations**. It started for a simple
reason: everyone who lives in an automated home should understand what it
does, not only the person who wrote the logic. When a curtain went up,
nobody could say why. Was it the wind? Was the light getting low? Had
someone moved it by hand? The answer was buried in rules and logs.
automate-home makes it easy to find.

.. contents::
   :local:
   :depth: 1

A home everyone can understand and control
------------------------------------------

Each appliance is a state machine with **named states**, and these states
tell more than the device can. A curtain motor only knows up and down; the
curtain appliance is Opened, Closed, Forced Opened or Forced Closed. The
name of the state already explains a lot: Forced Closed means someone
closed the curtain by hand, and the automation is leaving it alone.

What an appliance does next depends on its state and on everything it knows
at that moment. From Opened, the curtain goes to Closed when the bright sun
hits the window, but only if the wind is weak, and to Forced Closed when
someone presses its button. Because a manual choice is a state of its own,
the system knows when people disagree with the automation, and respects
their choice.

Every event is recorded: where it came from, what it did to the appliance
(it changed the state, stored a value, or was ignored or disabled), and
what caused it, across appliances and timers. The web UI, built
automatically from the appliances' state machines, turns these records
into answers (see :ref:`for-free`).

**Example.** The outdoor curtain went up. Its Why page shows the event that
moved it from Closed to Opened: ``wind.Strong``, sent by the wind sensor,
and not the light getting low. Its appliance page shows what would close
it again: weak wind, while the bright sun hits the window.

A place to share and find automations
-------------------------------------

In automate-home an automation is an **appliance type**: one class with its
states, its transitions and the events it reacts to, in one place, with
nothing that depends on one house. Each type comes with:

- **behave scenarios** that describe, in plain tables, how it reacts to
  each event in each state, and test it;
- a **state diagram**, generated from its contract when the documentation
  is built, so it can't drift from the code;
- a **contract** that every home locks: when the type changes,
  ``homectl contract check`` tells each home what changed for its wiring.

This is what makes a type easy to share. To find the right one, look at
its states and its diagram; to understand exactly what it does, read its
scenarios; to use it, wire it to your devices.

Appliances are not the only thing that is easy to understand and share.
Protocol triggers, which turn the messages from the devices into events for
the appliances, are powerful, tested pieces of code. They aren't tied to
any protocol or device, so they are simple to reuse. They react to
patterns in a stream of protocol messages, and send the result straight to
the appliance, or later:

- ``protocol.mean.GreaterThan``, ``LesserThan``, ``InBetween``: the mean of
  a sensor's readings crossing a threshold, so one noisy reading doesn't
  flip a curtain back and forth;
- ``protocol.multi.Trigger``: several triggers combined with positive and
  negative logic, for example four zone sensors into one "the zone is
  occupied, or empty" event;
- ``protocol.enum.Trigger``: a button stepping through a list of events;
- ``protocol.timer.Trigger``: a follow-up event a few seconds later, for
  example a scene that undoes itself;
- ``protocol.delay.Trigger`` and its variants: the events sent after a
  delay, which restarts if the message comes again, or is cancelled by
  another message, for example a speaker switched off an hour after its
  button was pressed.

That is why contributing pays off: a new state, type or trigger, written
and tested once, is there for every home, ready to reuse.

Easy to read and to check, for people and for AI
------------------------------------------------

Writing an appliance type is harder than writing an automation in a UI.
But every type is written the same way: Python classes for its states,
events and transitions, with their scenarios next to them, in one
repository. Read one type, and you know how they are all built.

This makes the code easy for an AI assistant too: it can explain a
behaviour, and help write a new state or type. And its work can be
checked: the scenarios test the type, ``homectl validate`` and
``homectl contract check`` test the wiring, before anything reaches the
house. Some behaviours are subtle; the tests are what make them safe to
change.

Customising on the fly
----------------------

A behaviour written by someone else rarely fits every day of every home.
automate-home gives two ways to bend it, without touching the
configuration. Both come for free: they are built into the appliance
types, so wiring an appliance is all it takes to have them.

**Forcing, from the house itself.** Every appliance that drives a device
(lights, sockets, curtains, speakers, sprinklers, thermostats) has forced
states, and you reach them by simply using the house: a wall button, a
switch, the device's own app. Pressing stop on a speaker, or in its app,
moves it to Forced Off; a curtain's switch moves it to Forced Opened or
Forced Closed. Sensors and schedules leave it there, unless its type says
otherwise. No web page to open, no special gesture: people just do what
they always did, and the automation steps aside. This is one of the biggest
benefits of automate-home.

**Example.** Someone switches the hall light on from the wall button,
because they are coming back in a minute. The light goes to Forced On, and
stays on while the presence sensor sees people come and go. The web UI can
force an appliance too, but nobody has to use it.

**Disabling an event, from the web UI.** Any event any appliance reacts to
can be disabled, and enabled again, from its page in the web UI. A disabled
event still arrives and is recorded, but the appliance ignores it. The
appliance keeps the last value it had, and that value can be set from the
web UI too.

**Example: holidays.** The bedroom blackout curtains open when the
occupant wakes up (``sleepiness.Awake``), sent by the wake-up schedules.
On holiday, disable ``sleepiness.Awake`` on those curtains: they stay
closed in the morning until someone opens them. The schedules don't
change, and after the holidays the event is enabled again.

**Example: overriding a safety rule.** Imagine a curtain type written to be
safe: strong wind opens it even when someone forced it closed. One day you
know better. On its page, set the wind to ``wind.Weak`` and disable the wind
event: the curtain behaves as if the wind were calm, and your choice holds
until you enable the event again. The type's logic didn't change; you
chose which of its inputs to trust.

The wiring stays yours
----------------------

A home has two parts: the **behaviour**, what an appliance does and when,
and the **wiring**, which device does what, with which commands. The
behaviour can be shared; the wiring is hard to make common. It depends on
what the devices can do, and even two versions of the same device can
differ. It also depends on taste: one home sends a shuffle command when a
speaker starts its circadian rhythm, and not when it wakes someone up;
another has speakers that can't shuffle at all.

You could even wire only part of what a device can do. Take an indoor
blackout curtain in front of a window that opens inwards: if it came down
while the window was open, it would hit the open sash, and could damage
the curtain, its motor or the window. Without a sensor that says whether
the window is open, closing it automatically wouldn't be safe. So you
could wire only the **up** command to the motor: the automation would open
the curtain, and closing it would be left to a person. When the curtain
should close, its state would become Closed, and someone would close it by
hand. The wall switch would still report both up and down, and nothing in
the type would have to change.

automate-home keeps the two apart. The behaviour lives in the appliance
types, shared by every home. The wiring is each home's own YAML, in git,
for example one file per appliance. Changing the wiring never changes a
type, and the same type fits homes with very different devices.

Since the wiring is yours, so are its mistakes, and ``homectl`` catches
them before they reach the house. It writes and changes the wiring without
editing YAML by hand, and checks it against the types: an event sent to an
appliance whose type ignores it, a value sent in a state that takes it
from another event, a schedule waiting for a state the appliance doesn't
have. ``homectl describe appliance NAME`` shows, for each state, the
events it reacts to, who sends them, and those that nothing sends.

Devices that build one behaviour together
-----------------------------------------

An appliance only knows **what** it should be: "the light should be on",
"the curtain should be opened". Its :doc:`performers <concepts/performer>`
turn that into protocol commands, and protocol messages back into events.
So one appliance can be built from several devices, even on different
protocols, each doing the part it can do, and the user sees **one**
appliance with one state.

**Example: one light, two protocols.** A LIFX bulb is powered by a KNX
switch actuator. KNX switches it on and off, from the wall switch or from
the automation; LIFX sets its brightness and colour through the day,
following the circadian rhythm. It is one ``light.indoor.hue`` appliance,
with one state.

.. _for-free:

What you get for free
---------------------

Add an appliance to the configuration, and all of this comes with it, with
nothing more to set up:

- **Why:** the chain of causes behind a change, and everything the change
  caused in turn;
- **the appliance page:** what can happen next from the current state, who
  sends each event and when it's due, and which events nothing sends; the
  history of the events that led to the current state; its **Inputs** and
  **Outputs**, every protocol trigger and command with their addresses,
  straight from the configuration that drives it;
- **What's next:** the timers armed and the scheduled runs, live;
- **metrics:** each appliance's state is exported to Prometheus by name,
  ready for a Grafana board that shows every appliance of a type, and the
  time each spent in each state;
- **forcing and disabling events** (see `Customising on the fly`_).

The pages come from the web UI, `automate-ws
<https://github.com/majamassarini/automate-ws>`_, and the metrics from
`automate-prometheus-exporter
<https://github.com/majamassarini/automate-prometheus-exporter>`_. There is
nothing to design per appliance, and once you have learnt to read one page,
you can read them all: every behaviour is shown the same way.

Who it is for
-------------

- People who build automations for others, first of all. They get many
  ways to show the people living in the home how the logic works: named
  states, the Why page, what can happen next. So those people can easily
  ask for the changes they want, and when something doesn't work, finding
  out why is much easier.
- Everyone who lives in an automated home, not only the person who set it
  up: to understand why the home did something, what it will do next, and
  to override it with a button.
- Anyone who wants to share an automation, or find one and adapt it,
  without untangling it from someone else's wiring.
- Contributors: a state, a type or a trigger written once serves every
  home.

automate-home and Home Assistant
--------------------------------

A natural question is: *why not just do all of this in Home Assistant?*

Home Assistant is a large gateway and interface over many protocols and
devices, with a polished UI, apps, dashboards and voice. automate-home is
built for automations only. The two work well together: with the `Home
Assistant plugin
<https://github.com/majamassarini/automate-home-assistant-plugin>`_, Home
Assistant talks to the devices and automate-home runs the behaviour. If
your Home Assistant automations got tangled, keep Home Assistant for the
devices, and move the behaviour.

Here is how Home Assistant handles what the sections above describe.

Understanding what happened
^^^^^^^^^^^^^^^^^^^^^^^^^^^

Home Assistant's
`traces <https://www.home-assistant.io/docs/automation/troubleshooting/>`_
show each automation run in detail, and the activity log names the
automation that changed an entity. When several automations act on the same
curtain, finding which one moved it, and what would move it next, means
reading each of them.

Sharing and finding automations
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Home Assistant automations are scattered across blueprints, custom
integrations, community posts and packages, each written in its own way.
A `blueprint <https://www.home-assistant.io/docs/blueprint/>`_ is "a
script, automation, or template entity configuration where some parts have
been left blank": behaviour and wiring come mixed together, and each copy
lives on its own. Helpers such as
`Statistics <https://www.home-assistant.io/integrations/statistics/>`_,
`Threshold <https://www.home-assistant.io/integrations/threshold/>`_ or
`Group <https://www.home-assistant.io/integrations/group/>`_ cover part of
what protocol triggers do, as separate entities that each automation
connects to the devices. What can't be understood can't be shared, nor
customised properly. The same goes for an AI assistant: logic spread over
many projects, each implemented differently, is harder for it to follow,
and nothing tells it whether a change is right.

Changing a behaviour for a while
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

To change what an automation does for a few days, you edit it, turn the
whole automation off, or plan for it in advance with a helper (an
``input_boolean``) that the automation checks.

The wiring
^^^^^^^^^^

In Home Assistant the wiring is inside each automation: its triggers
name the entities, its actions call their services. A blueprint leaves the
entities blank, but the services it calls are fixed: a device that lacks
one, or offers one more worth using, means editing a copy of the
blueprint, and then the behaviour is no longer shared.

Several devices, one behaviour
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

In Home Assistant the unit is the entity, usually one per device and
integration. A
`light group <https://www.home-assistant.io/integrations/group/>`_
controls several lights as a whole; splitting one job across devices
(power from one, colour from another), or letting the automation do only
part of it, is written into each automation.

UI and dashboards
^^^^^^^^^^^^^^^^^

Home Assistant dashboards are designed by hand, card by card,
separately from the automations that act on the entities.

Where Home Assistant is better
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- **Devices:** thousands of integrations. automate-home talks to KNX,
  Sonos, LIFX, and Home Assistant itself.
- **No code needed:** UI editors for everything, mobile apps, voice, an
  energy dashboard, users. In automate-home the wiring is YAML, and a new
  behaviour is Python: a new state or type.
- **Community:** a large community and its documentation. automate-home has
  one maintainer and no installer.
- **Editing in the UI:** the automate-home web UI doesn't edit the
  configuration yet, and schedules can't be changed from it.
