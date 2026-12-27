automate-home
=============

automate-home is a Python library that automates a home. Each appliance (a
light, a curtain, a sound player…) is a state machine with its behaviours
built in, and plugins connect it to the devices.

Install it with ``pip install automate-home`` (Python 3.12 or later).

The other projects:

- `automate-knx-plugin <https://github.com/majamassarini/automate-knx-plugin>`_: KNX,
  on `knx-stack <https://github.com/majamassarini/knx-stack>`_
- `automate-lifx-plugin <https://github.com/majamassarini/automate-lifx-plugin>`_: LIFX,
  on `lifx-lib <https://github.com/majamassarini/lifx-lib>`_
- `automate-sonos-plugin <https://github.com/majamassarini/automate-sonos-plugin>`_: Sonos
- `automate-home-assistant-plugin <https://github.com/majamassarini/automate-home-assistant-plugin>`_: Home Assistant
- `automate-ws <https://github.com/majamassarini/automate-ws>`_: the web UI
- `automate-prometheus-exporter <https://github.com/majamassarini/automate-prometheus-exporter>`_: metrics for Grafana

.. toctree::
   :maxdepth: 2

   why
   concepts
   appliances
   homectl
   web_ui
   home_assistant
   reference
   api
