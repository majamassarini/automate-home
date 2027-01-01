Using Home Assistant
====================

`Home Assistant <https://www.home-assistant.io>`_ talks to a great many
devices. automate-home can use it as its gateway to them: Home Assistant
keeps the devices, automate-home runs the logic. The
`Home Assistant plugin
<https://github.com/majamassarini/automate-home-assistant-plugin>`_ connects
the two, over Home Assistant's websocket API.

Connecting
----------

The brain connects to Home Assistant when its ``configuration.ini`` has a
``[home_assistant]`` section:

.. code-block:: ini

    [home_assistant]
    host = 192.168.1.10
    port = 8123
    logging_level = INFO

It also needs a long-lived access token, which you create from your
profile in Home Assistant. Keep it out of the file: set the
``HOME_ASSISTANT_TOKEN`` environment variable instead.

Home Assistant as the devices
-----------------------------

A Philips Hue light, paired with Home Assistant, becomes an automate-home
appliance like any other. One performer sends it the commands, using the
light's ``entity_id`` in Home Assistant; another reads its changes back, so
that a light switched from the Hue app or from Home Assistant's dashboard
is seen by automate-home too:

.. code-block:: yaml

    - kind: appliance
      name: "corridor light"
      type: light.zone.hue
      collection: Lights
      events: []

    - kind: performer
      name: "corridor light commands"
      role: main
      for appliance: "corridor light"
      triggers: []
      commands:
        - !home_assistant_plugin.service.light.command.TurnOn
          entity_id: "light.corridor"
        - !home_assistant_plugin.service.light.command.TurnOff
          entity_id: "light.corridor"
        - !home_assistant_plugin.service.light.command.BrightnessChanged
          entity_id: "light.corridor"
        - !home_assistant_plugin.service.light.command.ColorChanged
          entity_id: "light.corridor"

    - kind: performer
      name: "corridor light changes"
      role: input
      for appliance: "corridor light"
      commands: []
      triggers:
        - !home_assistant_plugin.service.light.trigger.On
          entity_id: "light.corridor"
        - !home_assistant_plugin.service.light.trigger.Off
          entity_id: "light.corridor"
        - !home_assistant_plugin.service.light.trigger.Brightness
          entity_id: "light.corridor"
        - !home_assistant_plugin.service.light.trigger.Color
          entity_id: "light.corridor"

The light's behaviour (when it switches on, how bright, which colour when
the alarm goes off) comes from its type, ``light.zone.hue``, not from Home
Assistant.

Its sensors as events
---------------------

A Home Assistant sensor can feed an appliance too. Here a weather
station's wind speed reaches an anemometer: every reading is recorded, and
above 6 m/s it also becomes the ``wind.Event.Strong`` event, which the
outdoor curtains react to by opening:

.. code-block:: yaml

    - kind: performer
      name: "wind speed"
      for appliance: "anemometer"
      commands: []
      triggers:
        - !home_assistant_plugin.service.sensor.float.trigger.Always
          entity_id: "sensor.wind_speed"

    - kind: performer
      name: "strong wind"
      for appliance: "anemometer"
      commands: []
      triggers:
        - !home_assistant_plugin.service.sensor.float.trigger.GreaterThan
          entity_id: "sensor.wind_speed"
          value: 6.0
          events:
            - !home.event.wind.Event.Strong

Giving values back to Home Assistant
------------------------------------

It works the other way round as well. A device only automate-home can
reach, such as a power meter on the KNX bus, can copy its readings into a
Home Assistant number helper (``input_number``), where Home Assistant's
dashboards and integrations can use them, for example to charge an
electric car with the solar surplus:

.. code-block:: yaml

    - kind: performer
      name: "publish the power meter"
      for appliance: "power meter"
      commands:
        - !home_assistant_plugin.service.input_number.command.SetValue
          entity_id: "input_number.power_meter"
      triggers:
        - !knx_plugin.trigger.dpt_value_power.Always
          addresses: [!address knx.power_meter]

History, without setting it up
------------------------------

In Home Assistant, the history shows what you have chosen to record and
display: to follow an attribute such as a light's colour over time, you
usually create a template sensor or customise a dashboard first, and only
from then on is it there.

automate-home records every event each appliance receives and every value
it takes, from the moment the appliance is in the configuration. When a
question comes up later, "why was the corridor red last night?", the
answer is already on the appliance's page and on its Why page in the
:doc:`web_ui`, with nothing to prepare in advance.
