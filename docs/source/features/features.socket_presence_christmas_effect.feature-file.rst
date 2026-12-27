socket presence christmas effect
================================

.. code-block:: gherkin

   Feature: A Christmas socket whose lights play an effect
     A Christmas socket, such as the one powering a Twinkly, which is on and off
     exactly as the Christmas socket, and whose lights, while on, play an effect
     chosen from the day of the season and the weather: the festive day's effect
     (Christmas, NewYear, Epiphany), otherwise the rainy days effect while it
     rains, then the foggy days effect while it is foggy, otherwise the clear
     days effect. On and Forced On play the chosen effect. The weather and the
     effects' names never change the state.
   
     The scenarios before the effects are the Christmas socket's.
   
     Scenario Outline: The season, presence and darkness decide whether the socket is on
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at Not
       And   it's calculated state is <state>
   
       Examples:
         | season    | presence | sun      | state                                      |
         | Time      | On       | DeepDark | socket.presence.christmas.effect.state.on  |
         | Time      | On       | Dark     | socket.presence.christmas.effect.state.off |
         | Time      | On       | Bright   | socket.presence.christmas.effect.state.off |
         | Time      | Off      | DeepDark | socket.presence.christmas.effect.state.off |
         | Time      | Off      | Dark     | socket.presence.christmas.effect.state.off |
         | Time      | Off      | Bright   | socket.presence.christmas.effect.state.off |
         | Christmas | On       | DeepDark | socket.presence.christmas.effect.state.on  |
         | Christmas | On       | Dark     | socket.presence.christmas.effect.state.on  |
         | Christmas | On       | Bright   | socket.presence.christmas.effect.state.on  |
         | Christmas | Off      | DeepDark | socket.presence.christmas.effect.state.on  |
         | Christmas | Off      | Dark     | socket.presence.christmas.effect.state.on  |
         | Christmas | Off      | Bright   | socket.presence.christmas.effect.state.on  |
         | NewYear   | On       | DeepDark | socket.presence.christmas.effect.state.on  |
         | NewYear   | On       | Dark     | socket.presence.christmas.effect.state.on  |
         | NewYear   | On       | Bright   | socket.presence.christmas.effect.state.on  |
         | NewYear   | Off      | DeepDark | socket.presence.christmas.effect.state.on  |
         | NewYear   | Off      | Dark     | socket.presence.christmas.effect.state.on  |
         | NewYear   | Off      | Bright   | socket.presence.christmas.effect.state.on  |
         | Epiphany  | On       | DeepDark | socket.presence.christmas.effect.state.on  |
         | Epiphany  | On       | Dark     | socket.presence.christmas.effect.state.on  |
         | Epiphany  | On       | Bright   | socket.presence.christmas.effect.state.on  |
         | Epiphany  | Off      | DeepDark | socket.presence.christmas.effect.state.on  |
         | Epiphany  | Off      | Dark     | socket.presence.christmas.effect.state.on  |
         | Epiphany  | Off      | Bright   | socket.presence.christmas.effect.state.on  |
         | Over      | On       | DeepDark | socket.presence.christmas.effect.state.on  |
         | Over      | On       | Dark     | socket.presence.christmas.effect.state.on  |
         | Over      | On       | Bright   | socket.presence.christmas.effect.state.on  |
         | Over      | Off      | DeepDark | socket.presence.christmas.effect.state.off |
         | Over      | Off      | Dark     | socket.presence.christmas.effect.state.off |
         | Over      | Off      | Bright   | socket.presence.christmas.effect.state.off |
   
   
     Scenario Outline: The socket follows the season, presence and darkness as they change
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at Not
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | season    | presence | sun      | from_state                                 | event                                | to_state                                   |
         | Time      | On       | Bright   | socket.presence.christmas.effect.state.off | event.sun.brightness.Event.DeepDark  | socket.presence.christmas.effect.state.on  |
         | Time      | On       | DeepDark | socket.presence.christmas.effect.state.on  | event.sun.brightness.Event.Dark      | socket.presence.christmas.effect.state.off |
         | Time      | On       | DeepDark | socket.presence.christmas.effect.state.on  | event.presence.Event.Off             | socket.presence.christmas.effect.state.off |
         | Time      | Off      | DeepDark | socket.presence.christmas.effect.state.off | event.presence.Event.On              | socket.presence.christmas.effect.state.on  |
         | Time      | Off      | DeepDark | socket.presence.christmas.effect.state.off | event.holiday.season.Event.Christmas | socket.presence.christmas.effect.state.on  |
         | Christmas | Off      | Bright   | socket.presence.christmas.effect.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.effect.state.off |
         | Time      | Off      | Bright   | socket.presence.christmas.effect.state.off | event.holiday.season.Event.NewYear   | socket.presence.christmas.effect.state.on  |
         | NewYear   | Off      | Bright   | socket.presence.christmas.effect.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.effect.state.off |
         | Time      | Off      | Bright   | socket.presence.christmas.effect.state.off | event.holiday.season.Event.Epiphany  | socket.presence.christmas.effect.state.on  |
         | Epiphany  | Off      | Bright   | socket.presence.christmas.effect.state.on  | event.holiday.season.Event.Over      | socket.presence.christmas.effect.state.off |
         | Epiphany  | On       | Bright   | socket.presence.christmas.effect.state.on  | event.holiday.season.Event.Over      | socket.presence.christmas.effect.state.on  |
         | Over      | On       | Bright   | socket.presence.christmas.effect.state.on  | event.presence.Event.Off             | socket.presence.christmas.effect.state.off |
         | Over      | Off      | Bright   | socket.presence.christmas.effect.state.off | event.presence.Event.On              | socket.presence.christmas.effect.state.on  |
         | Over      | On       | Bright   | socket.presence.christmas.effect.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.effect.state.off |
         | Over      | On       | DeepDark | socket.presence.christmas.effect.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.effect.state.on  |
   
   
     Scenario Outline: The socket's switch forces it, until the socket agrees
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | presence | sun      | season | forced | from_state                                        | event                                   | to_state                                          |
         | On       | DeepDark | Time   | Not    | socket.presence.christmas.effect.state.on         | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.forced.off |
         | On       | DeepDark | Time   | Not    | socket.presence.christmas.effect.state.on         | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.on         |
         | Off      | Bright   | Time   | Not    | socket.presence.christmas.effect.state.off        | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.forced.on  |
         | Off      | Bright   | Time   | Not    | socket.presence.christmas.effect.state.off        | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.off        |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.effect.state.forced.on  | appliance.socket.event.forced.Event.Off | socket.presence.christmas.effect.state.off        |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.effect.state.forced.on  | appliance.socket.event.forced.Event.Not | socket.presence.christmas.effect.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.effect.state.forced.off | appliance.socket.event.forced.Event.On  | socket.presence.christmas.effect.state.on         |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.effect.state.forced.off | appliance.socket.event.forced.Event.Not | socket.presence.christmas.effect.state.on         |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.effect.state.forced.on  | event.sun.brightness.Event.Dark         | socket.presence.christmas.effect.state.forced.on  |
         | On       | Bright   | Time   | On     | socket.presence.christmas.effect.state.forced.on  | event.sun.brightness.Event.DeepDark     | socket.presence.christmas.effect.state.on         |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.effect.state.forced.on  | event.holiday.season.Event.Christmas    | socket.presence.christmas.effect.state.on         |
         | On       | Bright   | Time   | On     | socket.presence.christmas.effect.state.forced.on  | event.presence.Event.Off                | socket.presence.christmas.effect.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.effect.state.forced.off | event.sun.brightness.Event.Bright       | socket.presence.christmas.effect.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.effect.state.forced.off | event.presence.Event.Off                | socket.presence.christmas.effect.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.effect.state.forced.off | event.holiday.season.Event.Christmas    | socket.presence.christmas.effect.state.forced.off |
   
   
     Scenario Outline: The socket shows its is_on property
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <state>
       When  it's asked for its state property is_on
       Then  the response is <response>
   
       Examples:
         | season | presence | sun    | forced | state                                             | response |
         | Over   | Off      | Bright | Not    | socket.presence.christmas.effect.state.off        | False    |
         | Over   | Off      | Bright | On     | socket.presence.christmas.effect.state.forced.on  | True     |
         | Over   | On       | Bright | Not    | socket.presence.christmas.effect.state.on         | True     |
         | Over   | On       | Bright | Off    | socket.presence.christmas.effect.state.forced.off | False    |
   
   
     Scenario Outline: The weather never changes the state
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.season state at Time
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <state>
       When  it receives a new event <event>
       Then  the appliance new state is <state>
   
       Examples:
         | presence | sun      | forced | state                       | event                  |
         | On       | DeepDark | Not    | socket.presence.christmas.effect.state.on         | event.rain.Event.Heavy |
         | On       | DeepDark | Not    | socket.presence.christmas.effect.state.on         | event.fog.Event.On     |
         | Off      | Bright   | Not    | socket.presence.christmas.effect.state.off        | event.rain.Event.Heavy |
         | Off      | Bright   | Not    | socket.presence.christmas.effect.state.off        | event.fog.Event.On     |
         | Off      | Bright   | On     | socket.presence.christmas.effect.state.forced.on  | event.rain.Event.Heavy |
         | Off      | Bright   | On     | socket.presence.christmas.effect.state.forced.on  | event.fog.Event.On     |
         | On       | DeepDark | Off    | socket.presence.christmas.effect.state.forced.off | event.rain.Event.Heavy |
         | On       | DeepDark | Off    | socket.presence.christmas.effect.state.forced.off | event.fog.Event.On     |
   
   
     Scenario Outline: The lights play the festive day's effect, then the rain's, then the fog's
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.rain state at <rain>
       And   the appliance has an internal event.fog state at <fog>
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <state>
       When  it's asked for its state property effect
       Then  the response is <effect>
   
       Examples:
         | presence | sun      | season    | rain   | fog | forced | state                      | effect    |
         | On       | DeepDark | Time      | No     | Off | Not    | socket.presence.christmas.effect.state.on        | clear     |
         | On       | DeepDark | Time      | No     | On  | Not    | socket.presence.christmas.effect.state.on        | fog       |
         | On       | DeepDark | Time      | Mist   | Off | Not    | socket.presence.christmas.effect.state.on        | rain      |
         | On       | DeepDark | Time      | Gentle | On  | Not    | socket.presence.christmas.effect.state.on        | rain      |
         | Off      | Bright   | Christmas | Heavy  | On  | Not    | socket.presence.christmas.effect.state.on        | christmas |
         | Off      | Bright   | Christmas | No     | Off | Not    | socket.presence.christmas.effect.state.on        | christmas |
         | Off      | Bright   | NewYear   | Storm  | Off | Not    | socket.presence.christmas.effect.state.on        | new year  |
         | Off      | Bright   | NewYear   | No     | On  | Not    | socket.presence.christmas.effect.state.on        | new year  |
         | Off      | Bright   | Epiphany  | Gentle | Off | Not    | socket.presence.christmas.effect.state.on        | epiphany  |
         | Off      | Bright   | Epiphany  | No     | On  | Not    | socket.presence.christmas.effect.state.on        | epiphany  |
         | Off      | Bright   | Time      | No     | Off | On     | socket.presence.christmas.effect.state.forced.on | clear     |
         | Off      | Bright   | Time      | Gentle | On  | On     | socket.presence.christmas.effect.state.forced.on | rain      |
         | Off      | Bright   | Time      | No     | On  | On     | socket.presence.christmas.effect.state.forced.on | fog       |
   
   
     Scenario Outline: The lights play the effect named in the configuration
       Given A socket.presence.christmas.effect.Appliance appliance
       And   the appliance has an internal appliance.socket.presence.christmas.effect.event.effect.<situation> state at <name>
       And   the appliance has an internal event.sun.brightness state at DeepDark
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.rain state at <rain>
       And   it's calculated state is socket.presence.christmas.effect.state.on
       When  it's asked for its state property effect
       Then  the response is <name>
   
       Examples:
         | situation | season    | rain   | name    |
         | clear     | Time      | No     | Twinkle |
         | rain      | Time      | Gentle | Waves   |
         | christmas | Christmas | Gentle | Stars   |
