Turning behaviours off
======================

A behaviour rarely fits every day. Some days you want part of it off, for
a while, without changing the configuration.

Disabling an event
------------------

Any event an appliance reacts to can be disabled, and enabled again, from
the appliance's page in the web UI, where disabled events are shown in
grey. A disabled event still arrives and is recorded, so the Why page
shows that it was ignored, but the appliance doesn't react to it. It keeps
the last value of that event it had, and that value can be set from the
web UI too.

**Example: holidays.** A ``curtain.indoor.blackout`` opens when its
occupant wakes up, on ``sleepiness.Awake`` from the wake-up schedules. On
holiday, disable ``sleepiness.Awake`` on the bedroom curtains: they stay
closed in the morning until someone opens them. The schedules don't
change. After the holidays, enable the event again.

**Example: a rule you disagree with.** If a curtain's type lets strong wind
open it even when it is forced closed, set its wind to ``wind.Weak`` from
the web UI, then disable the wind event. The curtain behaves as if the
wind were calm until you enable the event again.

An event that should stay off for good is listed under ``events_disabled``
in the appliance's configuration:

.. code-block:: yaml

    - kind: appliance
      name: "lawn sprinkler"
      type: sprinkler
      collection: Sprinklers
      events_disabled:
        - !home.event.sun.phase.Event.Sunset

Forcing from the web UI
-----------------------

Forcing an appliance from the web UI is the quickest way to stop a
behaviour that is getting in the way. If you keep needing it, the behaviour
is probably incomplete: a missing state, or an event the type should react
to. That is worth a change to the type, or an issue.
