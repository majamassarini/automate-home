Web UI
======

The web UI, `automate-ws <https://github.com/majamassarini/automate-ws>`_,
shows the home as the brain runs it. Its pages are built from the
appliances' state machines, the configuration and the brain's records, so
none of them has to be designed: a new appliance has them all as soon as
it is in the configuration. Each page answers a question.

What changed in the house?
--------------------------

**Changes** is the home page. Each row is a state change: the appliance,
the old state and the new one, when, the cause in a line, and how long the
old state lasted. A value the current state drives, such as a dimmer's
brightness while it is On, is a lighter row. Sensors with a single state,
such as a thermometer or a light sensor, have one row each, updated in
place with the current value.

You can filter by collection or appliance, and show state changes only.
New rows arrive live; **Load older** pages back in time.

Did it arrive? Why didn't it react?
-----------------------------------

**Events** shows every delivery, not only the changes: the time, the
source (a protocol trigger, a schedule, the web UI), the appliance, and
each event in order with what it did:

- **changed** the state, from which state to which;
- **stored** a value;
- **unchanged**: the appliance reacted, and stayed in its state;
- **ignored**: the state doesn't react to that event;
- **disabled**: someone disabled the event on that appliance.

You can filter by appliance, collection, source and outcome, choose the
last 15 minutes, the last hour, today or a range of your own, and search.
A schedule or a scene sending to many appliances at once is one row that
expands. **Pause** stops the live rows while you read.

Why did this happen?
--------------------

**Why** opens from a row of Changes or Events, or from an appliance's
history. It shows:

- **the causes**, back to where it started: a motion sensor, a button, a
  schedule;
- **the events delivered**, in order, with the transition each one took;
- **the commands sent**, by performer;
- **the timers** it armed, when they are due, and those it cancelled;
- **what it caused**: the changes it led to, on any appliance.

Every appliance, performer and schedule it names is a link.

What is going to happen?
------------------------

**What's next** lists the timers armed and the next runs of the time and
sun schedules: when, which schedule, the appliances it reaches and what it
will deliver. A timer also shows what armed it and what would cancel it.
You can filter by collection or appliance. What already ran is on the
Events page, filtered by source.

What is this appliance doing, and what can it do?
-------------------------------------------------

An appliance's page is organised around its state machine:

- **Now:** its state, since when, why, and the values the state drives;
- **What can happen next:** each way out of the current state, with who
  sends the event and when it is next due;
- **The state machine:** its diagram, with the current state highlighted;
  for each state, what it reacts to and its transitions with their
  senders; the events nothing sends are marked;
- **All the attributes**, whatever the state: a volume in Off, another in
  Sleepy Forced On;
- **Inputs:** the events it receives, each with its senders, protocol
  triggers with their addresses and schedules with their timing;
- **Outputs:** its commands, by performer, with what each sends;
- **History** of its states, each with its Why;
- **Events:** each event it reacts to, which you can disable and enable
  again (see :doc:`concepts/turning_off`).

Who sends what, to whom?
------------------------

Performers, groups, schedules and events have a page each, and every page
that names one links to it:

- a **performer**: its appliance, its protocol triggers and commands, its
  groups, the schedules that reach it, and its recent activity;
- a **group**: its members, and the schedules that send through it;
- a **schedule**: what it does, in words ("300 s after entering Fade In,
  unless it leaves Fade In first"), what it delivers and what that would
  do now to each appliance it reaches, its next runs and pending timers,
  and its recent runs;
- an **event**: who sends it, and what it does in each appliance that
  receives it, state by state.

Controlling the home
--------------------

**Collections** groups the appliances as the configuration's
``collection`` says. From an appliance's card or page you can send it an
event, for example force it on, set a value, or send the same event to the
other appliances of its collection.

Who can do what
---------------

- **Anyone** can see every page.
- A **user** who logs in can also send events, and disable and enable them.
- An **admin** can also open **Logs**, the brain's logs in Grafana Loki,
  when automate-ws is configured with Loki's address.
