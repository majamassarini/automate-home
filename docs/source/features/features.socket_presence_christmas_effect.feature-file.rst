socket presence christmas effect
================================

.. code-block:: gherkin

   Feature: A Christmas socket whose lights play an effect
     A Christmas socket, such as the one powering a Twinkly, which is on and off
     exactly as the presence Christmas socket, and whose lights, while on, play
     an effect chosen from the holiday and the weather.
   
     The Christmas effect plays on Christmas Eve and Day, the New Year effect on
     New Year's Eve and Day, the Epiphany effect on the Epiphany's Eve and Day.
     Otherwise the rainy days effect plays while it rains, then the foggy days
     effect while it is foggy, otherwise the clear days effect.
   
     On and Forced On play the chosen effect. The weather and the effects' names
     never change the state.
   
     The scenarios below, up to the effects, are the presence Christmas socket's:
     the new type behaves the same.
   
   
     Scenario Outline: The Socket react to alarm presence, sun phase and holiday events (internal alarm presence state is Off)
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at On
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at Not
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | sun      | christmas | san_silvester | epiphany | from_state                          | event                                  | to_state                            |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.off |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.On               | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.off |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Dark     | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.off |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.off |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Dark     | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Dark     | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Dark     | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
   
     Scenario Outline: The Socket react to alarm presence, sun phase and holiday events (internal alarm presence state is On)
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at Off
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at Not
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | sun      | christmas | san_silvester | epiphany | from_state                          | event                                  | to_state                            |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.off |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.off |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | DeepDark | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Over      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.Off                | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.presence.Event.On               | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.off | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Over          | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.off |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Over     | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.presence.Event.On               | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.DeepDark    | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Bright      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Over     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Time     | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.christmas.Event.Day      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Over | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.san_silvester.Event.Day  | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Bright   | Time      | Day           | Day      | socket.presence.christmas.effect.state.on  | event.holiday.epiphany.Event.Day       | socket.presence.christmas.effect.state.on  |
   
     Scenario Outline: The Socket react to forced on/off events
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at Not
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | presence | sun      | christmas | san_silvester | epiphany | from_state                          | event                                   | to_state                                   |
         | On       | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.forced.off |
         | On       | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on  | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.on         |
   
         | Off      | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.off        |
         | Off      | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.forced.on  |
   
   
     Scenario Outline: The Socket react to forced on/off events from a forced on state
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at On
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | presence | sun      | christmas | san_silvester | epiphany | from_state                                | event                                   | to_state                                   |
         | On       | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on        | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.forced.off |
         | On       | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.on        | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.on         |
   
         | Off      | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.forced.on | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.off        |
         | Off      | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.forced.on | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.forced.on  |
   
   
     Scenario Outline: The Socket react to forced on/off events from a forced off state
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at Off
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | presence | sun      | christmas | san_silvester | epiphany | from_state                                 | event                                   | to_state                                   |
         | On       | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.forced.off | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.forced.off |
         | On       | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.forced.off | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.on         |
   
         | Off      | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off        | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.off        |
         | Off      | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.off        | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.forced.on  |
   
   
     Scenario Outline: The Socket could be automatically un-forced from a forced off state by multiple events
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at Off
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | presence | sun      | christmas | san_silvester | epiphany | from_state                                 | event                             | to_state                            |
         | On       | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.forced.off | event.presence.Event.Off           | socket.presence.christmas.effect.state.off |
         | On       | DeepDark | Time      | Over          | Over     | socket.presence.christmas.effect.state.forced.off | event.sun.brightness.Event.Bright | socket.presence.christmas.effect.state.off |
   
     Scenario Outline: The Socket could be automatically un-forced from a forced on state by multiple events
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at On
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | presence | sun      | christmas | san_silvester | epiphany | from_state                                | event                                 | to_state                                  |
         | Off      | DeepDark | Over      | Over          | Over     | socket.presence.christmas.effect.state.forced.on | event.presence.Event.On              | socket.presence.christmas.effect.state.forced.on |
         | On       | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.forced.on | event.sun.brightness.Event.DeepDark   | socket.presence.christmas.effect.state.on        |
         | On       | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.forced.on | event.holiday.christmas.Event.Day     | socket.presence.christmas.effect.state.on        |
         | On       | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.forced.on | event.holiday.san_silvester.Event.Day | socket.presence.christmas.effect.state.on        |
         | On       | Bright   | Time      | Over          | Over     | socket.presence.christmas.effect.state.forced.on | event.holiday.epiphany.Event.Day      | socket.presence.christmas.effect.state.on        |
   
   
     Scenario Outline: The Socket shows its is_on property
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <state>
       When  it's asked for its state property is_on
       Then  the response is <response>
   
       Examples:
         | presence | sun      | christmas | san_silvester | epiphany | forced | state                                      | response |
         | Off      | DeepDark | Over      | Over          | Over     | Not    | socket.presence.christmas.effect.state.off        | False    |
         | Off      | DeepDark | Over      | Over          | Over     | On     | socket.presence.christmas.effect.state.forced.on  | True     |
         | On       | DeepDark | Over      | Over          | Over     | Not    | socket.presence.christmas.effect.state.on         | True     |
         | On       | DeepDark | Over      | Over          | Over     | Off    | socket.presence.christmas.effect.state.forced.off | False    |
   
   
     Scenario Outline: The weather never changes the state
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at Time
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <state>
       When  it receives a new event <event>
       Then  the appliance new state is <state>
   
       Examples:
         | presence | sun      | forced | state                                             | event                  |
         | On       | DeepDark | Not    | socket.presence.christmas.effect.state.on         | event.rain.Event.Heavy |
         | On       | DeepDark | Not    | socket.presence.christmas.effect.state.on         | event.fog.Event.On     |
         | Off      | Bright   | Not    | socket.presence.christmas.effect.state.off        | event.rain.Event.Heavy |
         | Off      | Bright   | Not    | socket.presence.christmas.effect.state.off        | event.fog.Event.On     |
         | Off      | Bright   | On     | socket.presence.christmas.effect.state.forced.on  | event.rain.Event.Heavy |
         | Off      | Bright   | On     | socket.presence.christmas.effect.state.forced.on  | event.fog.Event.On     |
         | On       | DeepDark | Off    | socket.presence.christmas.effect.state.forced.off | event.rain.Event.Heavy |
         | On       | DeepDark | Off    | socket.presence.christmas.effect.state.forced.off | event.fog.Event.On     |
   
   
     Scenario Outline: The lights play the effect of the holiday, then of the rain, then of the fog
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.holiday.san_silvester state at <san_silvester>
       And   the appliance has an internal event.holiday.epiphany state at <epiphany>
       And   the appliance has an internal event.rain state at <rain>
       And   the appliance has an internal event.fog state at <fog>
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <state>
       When  it's asked for its state property effect
       Then  the response is <effect>
   
       Examples:
         | presence | sun      | christmas | san_silvester | epiphany | rain   | fog | forced | state                                            | effect    |
         | On       | DeepDark | Time      | Over          | Over     | No     | Off | Not    | socket.presence.christmas.effect.state.on        | clear     |
         | On       | DeepDark | Time      | Over          | Over     | No     | On  | Not    | socket.presence.christmas.effect.state.on        | fog       |
         | On       | DeepDark | Time      | Over          | Over     | Mist   | Off | Not    | socket.presence.christmas.effect.state.on        | rain      |
         | On       | DeepDark | Time      | Over          | Over     | Gentle | On  | Not    | socket.presence.christmas.effect.state.on        | rain      |
         | On       | DeepDark | Eve       | Over          | Over     | Heavy  | On  | Not    | socket.presence.christmas.effect.state.on        | christmas |
         | On       | DeepDark | Day       | Over          | Over     | No     | Off | Not    | socket.presence.christmas.effect.state.on        | christmas |
         | On       | DeepDark | Time      | Eve           | Over     | Storm  | Off | Not    | socket.presence.christmas.effect.state.on        | new year  |
         | On       | DeepDark | Time      | Day           | Over     | No     | On  | Not    | socket.presence.christmas.effect.state.on        | new year  |
         | On       | DeepDark | Over      | Over          | Eve      | Gentle | Off | Not    | socket.presence.christmas.effect.state.on        | epiphany  |
         | On       | DeepDark | Over      | Over          | Day      | No     | On  | Not    | socket.presence.christmas.effect.state.on        | epiphany  |
         | Off      | Bright   | Time      | Over          | Over     | No     | Off | On     | socket.presence.christmas.effect.state.forced.on | clear     |
         | Off      | Bright   | Time      | Over          | Over     | Gentle | On  | On     | socket.presence.christmas.effect.state.forced.on | rain      |
         | Off      | Bright   | Time      | Over          | Over     | No     | On  | On     | socket.presence.christmas.effect.state.forced.on | fog       |
   
   
     Scenario Outline: The lights play the effect named in the configuration
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal appliance.socket.presence.christmas.effect.event.effect.<situation> state at <name>
       And   the appliance has an internal event.sun.brightness state at DeepDark
       And   the appliance has an internal event.holiday.christmas state at <christmas>
       And   the appliance has an internal event.rain state at <rain>
       And   it's calculated state is socket.presence.christmas.effect.state.on
       When  it's asked for its state property effect
       Then  the response is <name>
   
       Examples:
         | situation | christmas | rain   | name    |
         | clear     | Time      | No     | Twinkle |
         | rain      | Time      | Gentle | Waves   |
         | christmas | Eve       | Gentle | Stars   |
