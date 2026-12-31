Forced states
=============

When people and the automation disagree, people win. Every appliance that
drives a device has forced states: Forced On and Forced Off for a light or
a speaker, Forced Opened and Forced Closed for a curtain. A forced state
means someone chose it, and the automation leaves it alone.

Reaching a forced state
-----------------------

People reach a forced state by using the house as they always did: a wall
button, a switch, the device's own app. The wiring turns that into a
forced event. A curtain's KNX switch, for example:

.. code-block:: yaml

    - kind: performer
      name: "bedroom curtain switch"
      role: input
      for appliance: "bedroom curtain"
      commands: []
      triggers:
        - !knx_plugin.trigger.dpt_updown.Up
          addresses: [!address knx.bedroom_curtain]
          events:
            - !home.appliance.curtain.event.forced.Event.Opened
        - !knx_plugin.trigger.dpt_updown.Down
          addresses: [!address knx.bedroom_curtain]
          events:
            - !home.appliance.curtain.event.forced.Event.Closed

A speaker works the same way: its own play and stop, from the speaker or
from its app, can send ``forced.Event.On`` and ``forced.Event.Off``. The
web UI can force an appliance too.

How long it lasts
-----------------

A forced state lasts until one of these happens, depending on the type:

- **someone releases it.** ``forced.Event.Not``, for example from the
  switch going off, gives the appliance back to the automation;
- **the automation comes to the same decision.** When some events
  arrive, a forced curtain works out what the automation would do right
  now. If the answer is what the person chose, there is nothing left to
  disagree about: the curtain drops the forced state and follows the
  automation again. Someone closed the curtain by hand; later the bright
  sun hits the window, and the automation would close it too, so the
  curtain goes from Forced Closed to Closed. Not every event starts this
  check: the wind, the twilight and the sun hitting or leaving the window
  do, while changes in brightness, which come very often, never end a
  forced state;
- **a stronger reason.** A type can let one event end a forced state. A
  ``light.zone`` forced on turns off in full daylight.

There is no timeout to configure for each appliance: the type decides,
and its behave scenarios say exactly when.

What wins over a forced state
-----------------------------

The type decides which events, if any, win over a forced state. In
``curtain.outdoor``, strong wind opens a curtain the automation closed, but
leaves a Forced Closed curtain alone.

A type could also be written the other way, letting strong wind open even
a forced curtain because it is safer. If you disagree with such a rule,
you don't need to change the type: disable the wind event on that
curtain, as :doc:`turning_off` explains.
