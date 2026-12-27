socket presence christmas
=========================

.. code-block:: gherkin

   Feature: A Christmas socket
     A socket for Christmas lights. Whether it is on depends only on the day of
     the Christmas season, on presence and on darkness, as they are now:
   
     - all day on a festive Eve or Day (Christmas, NewYear, Epiphany);
     - in the season (Time), when someone is at home and it is very dark;
     - outside the season (Over), when someone is at home, like a presence socket.
   
     Its switch forces it On or Off, until the socket agrees again.
   
     Scenario Outline: The season, presence and darkness decide whether the socket is on
       Given A socket.presence.christmas.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at Not
       And   it's calculated state is <state>
   
       Examples:
         | season    | presence | sun      | state                               |
         | Time      | On       | DeepDark | socket.presence.christmas.state.on  |
         | Time      | On       | Dark     | socket.presence.christmas.state.off |
         | Time      | On       | Bright   | socket.presence.christmas.state.off |
         | Time      | Off      | DeepDark | socket.presence.christmas.state.off |
         | Time      | Off      | Dark     | socket.presence.christmas.state.off |
         | Time      | Off      | Bright   | socket.presence.christmas.state.off |
         | Christmas | On       | DeepDark | socket.presence.christmas.state.on  |
         | Christmas | On       | Dark     | socket.presence.christmas.state.on  |
         | Christmas | On       | Bright   | socket.presence.christmas.state.on  |
         | Christmas | Off      | DeepDark | socket.presence.christmas.state.on  |
         | Christmas | Off      | Dark     | socket.presence.christmas.state.on  |
         | Christmas | Off      | Bright   | socket.presence.christmas.state.on  |
         | NewYear   | On       | DeepDark | socket.presence.christmas.state.on  |
         | NewYear   | On       | Dark     | socket.presence.christmas.state.on  |
         | NewYear   | On       | Bright   | socket.presence.christmas.state.on  |
         | NewYear   | Off      | DeepDark | socket.presence.christmas.state.on  |
         | NewYear   | Off      | Dark     | socket.presence.christmas.state.on  |
         | NewYear   | Off      | Bright   | socket.presence.christmas.state.on  |
         | Epiphany  | On       | DeepDark | socket.presence.christmas.state.on  |
         | Epiphany  | On       | Dark     | socket.presence.christmas.state.on  |
         | Epiphany  | On       | Bright   | socket.presence.christmas.state.on  |
         | Epiphany  | Off      | DeepDark | socket.presence.christmas.state.on  |
         | Epiphany  | Off      | Dark     | socket.presence.christmas.state.on  |
         | Epiphany  | Off      | Bright   | socket.presence.christmas.state.on  |
         | Over      | On       | DeepDark | socket.presence.christmas.state.on  |
         | Over      | On       | Dark     | socket.presence.christmas.state.on  |
         | Over      | On       | Bright   | socket.presence.christmas.state.on  |
         | Over      | Off      | DeepDark | socket.presence.christmas.state.off |
         | Over      | Off      | Dark     | socket.presence.christmas.state.off |
         | Over      | Off      | Bright   | socket.presence.christmas.state.off |
   
   
     Scenario Outline: The socket follows the season, presence and darkness as they change
       Given A socket.presence.christmas.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at Not
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | season    | presence | sun      | from_state                          | event                                | to_state                            |
         | Time      | On       | Bright   | socket.presence.christmas.state.off | event.sun.brightness.Event.DeepDark  | socket.presence.christmas.state.on  |
         | Time      | On       | DeepDark | socket.presence.christmas.state.on  | event.sun.brightness.Event.Dark      | socket.presence.christmas.state.off |
         | Time      | On       | DeepDark | socket.presence.christmas.state.on  | event.presence.Event.Off             | socket.presence.christmas.state.off |
         | Time      | Off      | DeepDark | socket.presence.christmas.state.off | event.presence.Event.On              | socket.presence.christmas.state.on  |
         | Time      | Off      | DeepDark | socket.presence.christmas.state.off | event.holiday.season.Event.Christmas | socket.presence.christmas.state.on  |
         | Christmas | Off      | Bright   | socket.presence.christmas.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.state.off |
         | Time      | Off      | Bright   | socket.presence.christmas.state.off | event.holiday.season.Event.NewYear   | socket.presence.christmas.state.on  |
         | NewYear   | Off      | Bright   | socket.presence.christmas.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.state.off |
         | Time      | Off      | Bright   | socket.presence.christmas.state.off | event.holiday.season.Event.Epiphany  | socket.presence.christmas.state.on  |
         | Epiphany  | Off      | Bright   | socket.presence.christmas.state.on  | event.holiday.season.Event.Over      | socket.presence.christmas.state.off |
         | Epiphany  | On       | Bright   | socket.presence.christmas.state.on  | event.holiday.season.Event.Over      | socket.presence.christmas.state.on  |
         | Over      | On       | Bright   | socket.presence.christmas.state.on  | event.presence.Event.Off             | socket.presence.christmas.state.off |
         | Over      | Off      | Bright   | socket.presence.christmas.state.off | event.presence.Event.On              | socket.presence.christmas.state.on  |
         | Over      | On       | Bright   | socket.presence.christmas.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.state.off |
         | Over      | On       | DeepDark | socket.presence.christmas.state.on  | event.holiday.season.Event.Time      | socket.presence.christmas.state.on  |
   
   
     Scenario Outline: The socket's switch forces it, until the socket agrees
       Given A socket.presence.christmas.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <from_state>
       When  it receives a new event <event>
       Then  the appliance new state is <to_state>
   
       Examples:
         | presence | sun      | season | forced | from_state                                 | event                                   | to_state                                   |
         | On       | DeepDark | Time   | Not    | socket.presence.christmas.state.on         | appliance.socket.event.forced.Event.Off | socket.presence.christmas.state.forced.off |
         | On       | DeepDark | Time   | Not    | socket.presence.christmas.state.on         | appliance.socket.event.forced.Event.On  | socket.presence.christmas.state.on         |
         | Off      | Bright   | Time   | Not    | socket.presence.christmas.state.off        | appliance.socket.event.forced.Event.On  | socket.presence.christmas.state.forced.on  |
         | Off      | Bright   | Time   | Not    | socket.presence.christmas.state.off        | appliance.socket.event.forced.Event.Off | socket.presence.christmas.state.off        |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.state.forced.on  | appliance.socket.event.forced.Event.Off | socket.presence.christmas.state.off        |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.state.forced.on  | appliance.socket.event.forced.Event.Not | socket.presence.christmas.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.state.forced.off | appliance.socket.event.forced.Event.On  | socket.presence.christmas.state.on         |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.state.forced.off | appliance.socket.event.forced.Event.Not | socket.presence.christmas.state.on         |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.state.forced.on  | event.sun.brightness.Event.Dark         | socket.presence.christmas.state.forced.on  |
         | On       | Bright   | Time   | On     | socket.presence.christmas.state.forced.on  | event.sun.brightness.Event.DeepDark     | socket.presence.christmas.state.on         |
         | Off      | Bright   | Time   | On     | socket.presence.christmas.state.forced.on  | event.holiday.season.Event.Christmas    | socket.presence.christmas.state.on         |
         | On       | Bright   | Time   | On     | socket.presence.christmas.state.forced.on  | event.presence.Event.Off                | socket.presence.christmas.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.state.forced.off | event.sun.brightness.Event.Bright       | socket.presence.christmas.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.state.forced.off | event.presence.Event.Off                | socket.presence.christmas.state.off        |
         | On       | DeepDark | Time   | Off    | socket.presence.christmas.state.forced.off | event.holiday.season.Event.Christmas    | socket.presence.christmas.state.forced.off |
   
   
     Scenario Outline: The socket shows its is_on property
       Given A socket.presence.christmas.Appliance appliance
       And   the appliance has an internal event.holiday.season state at <season>
       And   the appliance has an internal event.presence state at <presence>
       And   the appliance has an internal event.sun.brightness state at <sun>
       And   the appliance has an internal appliance.socket.event.forced state at <forced>
       And   it's calculated state is <state>
       When  it's asked for its state property is_on
       Then  the response is <response>
   
       Examples:
         | season | presence | sun    | forced | state                                      | response |
         | Over   | Off      | Bright | Not    | socket.presence.christmas.state.off        | False    |
         | Over   | Off      | Bright | On     | socket.presence.christmas.state.forced.on  | True     |
         | Over   | On       | Bright | Not    | socket.presence.christmas.state.on         | True     |
         | Over   | On       | Bright | Off    | socket.presence.christmas.state.forced.off | False    |
