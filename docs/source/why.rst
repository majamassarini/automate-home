Why automate-home
=================

automate-home is built to create **automations**. That is its whole goal.
Home Assistant is something else: a large gateway and interface over many
protocols and devices, with a polished UI, apps, dashboards and voice. The
two work well together: with the `Home Assistant plugin
<https://github.com/majamassarini/automate-home-assistant-plugin>`_, Home
Assistant talks to the devices and automate-home runs the behaviour.

The project started for a simple reason: everyone living in an automated
home should understand what it does. When a curtain went up, nobody could
say why. Was it the wind? Was the light getting low? The answer was buried
in rules and logs. automate-home makes that answer easy to find, and this
is still the most important thing it does. The second is a place where
automations can be shared, found and customised.

.. contents::
   :local:
   :depth: 1

A home everyone can understand
------------------------------

In automate-home each appliance is a state machine with **named states**.
A curtain is Opened, Closed, Forced Opened or Forced Closed; a speaker is
Off, Fade In, Forced On or Sleepy Forced On. The state alone already says a
lot: Forced Closed means someone closed the curtain, and the system is
leaving it alone.

The brain also records every event it delivers: where it came from, what
it did to the appliance (it changed the state, stored a value, was ignored
or disabled), and what caused it, across appliances and timers. The web UI
turns that into answers:

- **Why:** the chain of causes behind a change, and everything the change
  caused in turn;
- **the appliance page:** what can happen next from the current state, who
  sends each event and when it's due, and which events nothing sends; its
  **Inputs** and **Outputs** list every protocol trigger and command, with
  their addresses, straight from the configuration that drives it;
- **What's next:** the timers armed and the scheduled runs, live.

**Example.** The outdoor curtain went up. Its Why page shows the event that
moved it from Closed to Opened: ``wind.Strong``, sent by the wind sensor,
and not the light getting low. Its page shows what would close it again:
weak wind, while the bright sun hits the window.

**In Home Assistant**,
`traces <https://www.home-assistant.io/docs/automation/troubleshooting/>`_
show each automation run in detail, and the activity log names the
automation that changed an entity. When several automations act on the same
curtain, finding which one moved it, and what would move it next, means
reading each of them. Dashboards are designed separately from the
automations.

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

This is what makes a type easy to share. To find the right one, read its
states and its diagram; to know exactly what it does, its scenarios; to use
it, wire it to your devices. Today the catalogue is small. The point is how
it scales: with many types, each would still be found, understood and used
the same way.

Protocol triggers work the same way. They react to patterns in a stream of
protocol messages and send the result straight to the appliance:

- ``protocol.mean.GreaterThan``, ``LesserThan``, ``InBetween``: the mean of
  a sensor's readings crossing a threshold, so one noisy reading doesn't
  flip a curtain back and forth;
- ``protocol.multi.Trigger``: several triggers combined with positive and
  negative logic, for example four zone sensors into one "the zone is
  occupied, or empty" event;
- ``protocol.enum.Trigger``: a button stepping through a list of events;
- ``protocol.timer.Trigger``: a follow-up event a few seconds later, for
  example a scene that undoes itself.

Each is written once, and any home reuses it by name, with its own
parameters, in YAML. The more of them there are, the more a new home gets
for free.

That is why contributing pays off: a new state, type or trigger, written
and tested once, is there for every home.

**In Home Assistant** automations are scattered across blueprints, custom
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
customised properly.

Easy to read, for people and for AI
-----------------------------------

Writing an appliance type is harder than writing an automation in a UI.
But every type is written the same way: Python classes for its states,
events and transitions, with their scenarios next to them, in one
repository. An AI assistant can read that code, explain a behaviour and
help write a new state or type far more easily than it can follow logic
spread over many projects, each implemented differently.

Customising on the fly
----------------------

A behaviour written by someone else rarely fits every day of every home.
automate-home gives two ways to bend it, from the web UI, without touching
the configuration.

**Forcing.** Every appliance has forced states. A button press moves it to
Forced On or Forced Off (Forced Opened or Forced Closed for a curtain), and
sensors and schedules leave it there, unless its type says otherwise.
Someone switches the hall light on from the wall button because they are
coming back in a minute: the light goes to Forced On, and stays on while
the presence sensor sees people come and go.

**Disabling an event.** Any event an appliance reacts to can be disabled,
and enabled again, from its page in the web UI. A disabled event still
arrives and is recorded, but the appliance ignores it. The appliance keeps
the last value it had, and that value can be set from the web UI too.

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

**In Home Assistant** changing a behaviour for a while means editing the
automation, turning the whole automation off, or having planned for it with
a helper (an ``input_boolean``) that the automation checks.

The wiring stays yours
----------------------

The part of a home that is hard to make common is the **wiring**: which
device does what, with which commands. It depends on what the devices can
do, and even two versions of the same device can differ; it also depends on
taste. One home sends a shuffle command when a speaker starts its circadian
rhythm, and not when it wakes someone up; another has speakers that can't
shuffle at all.

automate-home keeps the two apart. The behaviour is shared, in the
appliance types. The wiring is each home's: one YAML file per appliance, in
git. An appliance only knows **what** it should be ("the light should be
on"); its performers turn that into protocol commands, so one appliance can
even drive devices on different protocols, such as a LIFX bulb switched by
a KNX wall switch.

``homectl`` writes and changes the wiring without editing YAML by hand, and
checks it against the types before it runs:

.. code-block:: text

    $ homectl validate
    scenari.yaml:2: error: schedule 'exit home' (…) sends light.forced.Off, scene.Triggered to
      'luce 27 primo piano cucina' (light.indoor.dimmerable), whose type ignores all of it [dead-delivery]

``homectl describe appliance NAME`` shows, for each state, the events it
reacts to, who sends them, and those that nothing sends.

Where Home Assistant is better
------------------------------

- **Devices:** thousands of integrations. automate-home talks to KNX,
  Sonos, LIFX, and Home Assistant itself.
- **No code needed:** UI editors for everything, mobile apps, voice, an
  energy dashboard, users. In automate-home the wiring is YAML, and a new
  behaviour is Python: a new state or type.
- **Community:** a large community and its documentation. automate-home has
  one maintainer and no installer.
- **Editing in the UI:** the automate-home web UI doesn't edit the
  configuration yet, and schedules can't be changed from it.

Who it is for
-------------

- Families who want to understand why their home did something, and what
  it will do next.
- Anyone who wants to share an automation, or find one and adapt it,
  without untangling it from someone else's wiring.
- Contributors: a state, a type or a trigger written once serves every
  home.
- Home Assistant users whose automations got tangled: keep Home Assistant
  for the devices, and move the behaviour.
