Web UI
======

The web UI, `automate-ws <https://github.com/majamassarini/automate-ws>`_,
is where everyone at home can see what the house is doing, and why. Nobody
has to design it: as soon as an appliance is in the configuration, it has
its pages. Each page answers a question anyone in the house might ask.

What happened in the house?
---------------------------

The home page, **Changes**, tells the story of the day: the light in the
kitchen switched on at 19:02, the bedroom curtain closed at 21:30, the
sprinkler stopped after twenty minutes. Each line says what changed, when,
and in a few words why. Sensors, such as a thermometer, keep a single
line with their latest reading, so they don't flood the page.

When something should have happened and didn't, **Events** shows
everything the house received, even what changed nothing: the button press
that arrived but was ignored, the schedule that ran but found the curtain
already closed. You can pause it while you read.

Why did it do that?
-------------------

Click on any change and the **Why** page answers: the curtain closed
because the sun was hitting the window, and the sun sensor said so at
14:10. It follows the causes back to where it all started, and shows what
the change led to in turn: another appliance switching off, a timer
starting.

What is going to happen?
------------------------

**What's next** lists what the house is about to do: the curtains that
will open at sunrise, the speaker that will switch off in ten minutes, the
sprinkler that will start tonight.

What does this appliance do?
----------------------------

Every appliance has its own page. It shows where it is now and why, what
could make it change, and who decides it, a button, a sensor or a
schedule, with when it is next due. A diagram draws all the situations it
can be in and how it moves between them, and its history shows how it got
here.

From the same page you can turn off one of its reasons to move, for
example stop the bedroom curtain from opening in the morning while you are
on holiday, and turn it back on when you return (see
:doc:`concepts/turning_off`).

The buttons, sensors and schedules named on any page are links: each has a
page that says what it does and which appliances it reaches.

Taking control
--------------

**Collections** groups the appliances as you like, by room or by kind. From
there you can switch a light on, change a volume or close a curtain, for one
appliance or for all of its collection at once.

A change from the web UI is sent as an event, like a button press, and the
appliance behaves as it would for the button: :doc:`concepts/designing_performers`
says what runs, and how to design an appliance so that the web UI and its
buttons agree.

Anyone who can reach the web UI can look at every page. To change
something, you log in.
