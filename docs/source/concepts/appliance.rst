Appliances and states
=====================

An appliance is anything in the home with a behaviour: a light, a curtain,
a speaker, a sprinkler. Its **type** (``light.zone``, ``curtain.outdoor``,
``sound.player``) is a state machine: its states, the events it reacts to,
and the transitions between them. The configuration says which type each
appliance has; the type says how it behaves.

States
------

States are named after what the appliance is doing, not after what the
device can do. A curtain motor knows up and down; a ``curtain.outdoor`` is
Opened, Closed, Forced Opened or Forced Closed. Closed means the
automation closed it, Forced Closed that someone did. The name alone tells
the people in the home what is going on.

.. appliance-states:: curtain.outdoor

The diagram is drawn from the type's code when the documentation is
built. :doc:`../appliances` has one for every type.

Events
------

Events reach an appliance from its devices, from schedules and from the
state changes of other appliances. Some move it to another state: the sun
hits the window, someone presses the button. Others set a value: a volume,
a brightness, a playlist. The appliance's commands send the value of the
state it is in.

An appliance remembers the last event of each kind it received: whether
the sun hits the window, whether the wind is strong, whether someone is
sleepy.

What comes next
---------------

What an appliance does with an event depends on its state **and** on what
it remembers. From Opened, ``curtain.outdoor`` goes to Closed when the
bright sun hits the window, but only if it remembers the wind as weak.
From Off, a ``sound.player`` that someone switches on goes to Sleepy
Forced On if it remembers someone as sleepy, and to Forced On otherwise.

So, from the outside, the same state and the same event can lead to
different states. Knowing the state's name isn't enough to tell what comes
next: the appliance page of the web UI shows it, for the current state and
everything the appliance remembers.

An appliance remembers only the events that reached it. When the system
starts, each appliance resumes from its last saved state; an event that
happened while the system was down never reaches it. If the sun set in
the meantime, the curtain doesn't know until the next event of that kind.

Tested with behave scenarios
----------------------------

Every type has behave scenarios, in ``home/features/``: tables that say,
for each state and each event, the state the appliance reaches and the
values it shows. They test the type, and document it: each type's page in
:doc:`../appliances` shows them.
