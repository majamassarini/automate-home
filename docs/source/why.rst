Why automate-home
=================

In automate-home the behaviour belongs to the appliance. A light, a curtain
or a sound player is a tested state machine: forced on by a button, dimmed
by the sun, faded in in the morning. A home's configuration only wires
devices and schedules to it. Every change is recorded with its cause, so
the home can say why it did something, and what it will do next.

Compared with Home Assistant
----------------------------

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * -
     - automate-home
     - Home Assistant
   * - Behaviour
     - Built into 24 appliance types: forced states, circadian rhythm, lux
       balancing, presence, fades, greeting, alarm. Written once, tested
       with behave scenarios.
     - Automations, helpers and templates, built in each home.
       `Blueprints <https://www.home-assistant.io/docs/blueprint/>`_ share
       them as configurations with blanks to fill in.
   * - Manual override
     - A state: a button press moves the appliance to Forced On or Forced
       Off. Sensors and schedules don't switch it back, unless the type
       says so (a zone light turns off in full daylight).
     - A pattern each home builds, usually with an ``input_boolean``.
   * - Checked before it runs
     - Each type's states and transitions are locked in CI.
       ``homectl validate`` finds events a type ignores, a property sent to
       the wrong state, deliveries nothing reacts to.
     - The configuration check
       `finds syntax errors <https://www.home-assistant.io/docs/automation/testing/#checking-your-yaml-configuration>`_.
       Behaviour is tried on the running home, with
       `live condition indicators and test runs <https://www.home-assistant.io/docs/automation/testing/>`_.
   * - Explaining itself
     - Every delivery is recorded for 7 days, with its source, each event's
       outcome, its cause across appliances and timers, and the commands
       sent. The web UI's Why page follows the chain; What's next lists the
       pending timers.
     - `Traces <https://www.home-assistant.io/docs/automation/troubleshooting/>`_
       per automation run, the last 5 by default; a YAML automation needs an
       ``id``. The activity log names the automation that changed an entity.
       No list of what will happen tonight.
   * - Configuration
     - YAML in git, one file per appliance, reviewed like code. ``homectl``
       creates and changes it, and checks every change.
     - YAML and the UI editors; the UI writes automations to
       ``automations.yaml``.
   * - Devices
     - KNX, Sonos, LIFX, and Home Assistant itself.
     - Thousands of integrations.

Two examples
------------

**A light forced from a button.** Someone switches the hall light on from
the wall button: the light goes to Forced On. The presence sensor sees
people come and go; the light stays on. Every event is recorded with its
outcome, and the Why page shows the button press as the reason the light
is on.

**A wake-up fade.** At 7:00 a schedule sends Awake to the bedroom speaker:
it moves to Fade In, and a timer raises the volume step by step. The Why
page shows the schedule as the cause of the fade and of each step; What's
next shows the steps still to come.

Where Home Assistant is better
------------------------------

- **Devices:** thousands of integrations, against a handful.
- **No code:** UI editors, mobile apps, voice, dashboards. automate-home
  needs YAML, and a new behaviour is Python: a new state in a type.
- **Community:** blueprints, documentation, help. automate-home has one
  maintainer and no installer.
- **Editing in the UI:** the automate-home web UI doesn't edit the
  configuration yet.

The two work together: the `Home Assistant plugin
<https://github.com/majamassarini/automate-home-assistant-plugin>`_ lets
Home Assistant talk to the devices while automate-home runs the behaviour.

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
