# Appliance reference

Every appliance type: what it is for, the events that change its state,
and its states. This file is generated from the types themselves
(`python -m home.explain.catalogue > APPLIANCES.md`): don't edit it by
hand, change the type's docstring instead.

Events are named as for that type: `forced.On` is the type's own forced
event. In a diagram, an arrow means that the event **can** lead from one
state to the other; whether it does depends on the other events the
appliance keeps, which the notes of each type explain. The events between
two states share one arrow.

Two mechanisms explain most of the arrows leaving a forced state:

- **Unforcing**: `forced.Not`, or the forced event that undoes the state
  (`forced.Off` in Forced On), recomputes the natural state from the
  events the appliance keeps, so it can land in any unforced state.
- **Auto-unlock**: in some forced states, some events make the appliance
  work out what the automation would do; if that is the forced state's
  own decision, the appliance moves to the unforced state, and automation
  takes over again.

Sensors with a single state (`sensor.anemometer`, `sensor.crepuscular`, `sensor.luxmeter`, `sensor.powermeter`, `sensor.thermometer`) only keep their last value, and aren't described here.

## Contents

- Lights: [light](#light), [light.indoor.dimmerable](#lightindoordimmerable), [light.indoor.hue](#lightindoorhue), [light.presence](#lightpresence), [light.zone](#lightzone), [light.zone.hue](#lightzonehue)
- Sockets: [socket.energy_guard](#socketenergy_guard), [socket.presence](#socketpresence), [socket.presence.christmas](#socketpresencechristmas), [socket.presence.christmas.effect](#socketpresencechristmaseffect)
- Garden: [sprinkler](#sprinkler)
- Curtains: [curtain.indoor.blackout](#curtainindoorblackout), [curtain.outdoor](#curtainoutdoor), [curtain.outdoor.bedroom](#curtainoutdoorbedroom)
- Heating: [thermostat.presence](#thermostatpresence)
- Sound: [sound.player](#soundplayer)
- Sensors: [sensor.alarm](#sensoralarm), [sensor.motion](#sensormotion), [sensor.rainmeter](#sensorrainmeter), [sensor.scene](#sensorscene)

---

## light

`home.appliance.light.Appliance`

A courtesy light that follows the sun. It turns on when someone needs
courtesy light and the room is very dark, and off when courtesy ends or
the room gets bright; a forced event overrides the automation in either
direction.

- Off → On needs both `courtesy.On` and `sun.brightness.DeepDark`, in
  any order.
- Forced Off unlocks on a brightness change once the natural state is
  Off.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `courtesy` | `home.event.courtesy.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `forced` | `home.appliance.light.event.forced.Event` | `On`, `Off`, `Not` |

<!-- homectl graph type light -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  state "On" as s3
  state "Forced Off" as s4
  [*] --> s1
  s1 --> s2 : forced.On
  s1 --> s3 : courtesy.On, sun.brightness.DeepDark
  s2 --> s1 : forced.Not, forced.Off
  s2 --> s3 : forced.Not, forced.Off, sun.brightness.DeepDark
  s3 --> s1 : courtesy.Off, sun.brightness.Bright
  s3 --> s4 : forced.Off
  s4 --> s1 : forced.Not, forced.On, sun.brightness.Bright, sun.brightness.Dark, sun.brightness.DeepDark
  s4 --> s3 : forced.Not, forced.On
```

Its behave scenarios: [light.feature](https://automate-home.readthedocs.io/en/latest/features/features.light.feature-file.html).

---

## light.indoor.dimmerable

`home.appliance.light.indoor.dimmerable.Appliance`

A dimmable light that only the user turns on: it has no automatic On.
Each forced event picks a mode, and `forced.Not` or `forced.Off` turns
it off, as does `presence.Off` when everybody leaves. The brightness
each mode uses:

- Forced On: `brightness`, the user's;
- Forced Circadian Rhythm: `circadian_rhythm.brightness`, which a
  schedule changes during the day;
- Forced Lux Balancing: `lux_balancing.brightness`, which a schedule
  sends from a light sensor: the darker the room, the brighter the light;
- Forced Show: a show from `show.starting_brightness` to
  `show.ending_brightness`, lasting `show.period`, repeated
  `show.cycles` times, shaped by `waveform`.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.indoor.dimmerable.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `LuxBalance`, `Show`, `Not` |

<!-- homectl graph type light.indoor.dimmerable -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  state "Forced Circadian Rhythm" as s3
  state "Forced Lux Balancing" as s4
  state "Forced Show" as s5
  [*] --> s1
  s1 --> s2 : forced.On
  s1 --> s3 : forced.CircadianRhythm
  s1 --> s4 : forced.LuxBalance
  s1 --> s5 : forced.Show
  s2 --> s1 : forced.Not, forced.Off, presence.Off
  s3 --> s1 : forced.Not, forced.Off, presence.Off
  s4 --> s1 : forced.Not, forced.Off, presence.Off
  s5 --> s1 : forced.Not, forced.Off, presence.Off
```

Its behave scenarios: [light_indoor_dimmerable.feature](https://automate-home.readthedocs.io/en/latest/features/features.light_indoor_dimmerable.feature-file.html).

---

## light.indoor.hue

`home.appliance.light.indoor.hue.Appliance`

A dimmable light for a bulb whose hue, saturation and colour temperature
can be set too, such as a Philips Hue. It has the same states and
transitions as [light.indoor.dimmerable](#lightindoordimmerable). The values
each mode uses:

- Forced On: `brightness`, `hue`, `saturation` and `temperature`,
  the user's;
- Forced Circadian Rhythm: `circadian_rhythm.brightness`, `.hue`,
  `.saturation` and `.temperature`, which a schedule changes during
  the day;
- Forced Lux Balancing: `lux_balancing.brightness`, and the user's
  colour;
- Forced Show: a show from `show.starting_brightness`,
  `starting_hue` and `starting_saturation` to the `show.ending_*`
  ones, lasting `show.period`, repeated `show.cycles` times, shaped
  by `waveform`.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.indoor.dimmerable.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `LuxBalance`, `Show`, `Not` |

<!-- homectl graph type light.indoor.hue -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  state "Forced Circadian Rhythm" as s3
  state "Forced Lux Balancing" as s4
  state "Forced Show" as s5
  [*] --> s1
  s1 --> s2 : forced.On
  s1 --> s3 : forced.CircadianRhythm
  s1 --> s4 : forced.LuxBalance
  s1 --> s5 : forced.Show
  s2 --> s1 : forced.Not, forced.Off, presence.Off
  s3 --> s1 : forced.Not, forced.Off, presence.Off
  s4 --> s1 : forced.Not, forced.Off, presence.Off
  s5 --> s1 : forced.Not, forced.Off, presence.Off
```

Its behave scenarios: [light_indoor_hue.feature](https://automate-home.readthedocs.io/en/latest/features/features.light_indoor_hue.feature-file.html).

---

## light.presence

`home.appliance.light.presence.Appliance`

A light that only the user turns on, and that turns itself off when
everybody leaves.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.event.forced.Event` | `On`, `Off`, `Not` |

<!-- homectl graph type light.presence -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  [*] --> s1
  s1 --> s2 : forced.On
  s2 --> s1 : forced.Not, forced.Off, presence.Off
```

Its behave scenarios: [light_presence.feature](https://automate-home.readthedocs.io/en/latest/features/features.light_presence.feature-file.html).

---

## light.zone

`home.appliance.light.zone.Appliance`

A light for a zone, such as a corridor or a staircase, that also takes
part in the alarm system. It turns on when someone is in the zone
(`presence` or `courtesy`) and it is very dark. While the alarm is
armed, someone in the zone moves it to an alarmed state instead, where
`toggle` switches it between Alarmed On and Alarmed Off, e.g. to make it
blink.

- Off → On on `presence.On` or `courtesy.On` while it is very dark and
  the alarm is unarmed, or on `sun.brightness.DeepDark` while someone is
  there.
- Off or On → Alarmed On or Alarmed Off on `presence.On` or
  `courtesy.On` while the alarm is armed: the kept `toggle` picks
  which.
- On → Off when both presence and courtesy are Off, or when it gets bright.
- Alarmed On or Alarmed Off → On or Off on `alarm.armed.Off`: On if
  someone is still there and it isn't bright.
- Forced On unlocks on `sun.brightness.Bright` or `alarm.armed.On`;
  Forced Off unlocks on any event once the natural state is Off.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `alarm.armed` | `home.event.alarm.armed.Event` | `On`, `Off` |
| `courtesy` | `home.event.courtesy.Event` | `On`, `Off` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `toggle` | `home.event.toggle.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.event.forced.Event` | `On`, `Off`, `Not` |

<!-- homectl graph type light.zone -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  state "On" as s3
  state "Alarmed On" as s4
  state "Forced Off" as s5
  state "Alarmed Off" as s6
  [*] --> s1
  s1 --> s2 : forced.On
  s1 --> s3 : courtesy.On, presence.On, sun.brightness.DeepDark
  s1 --> s4 : courtesy.On, presence.On
  s1 --> s6 : courtesy.On, presence.On
  s2 --> s1 : alarm.armed.On, forced.Not, forced.Off, sun.brightness.Bright
  s2 --> s3 : forced.Not, forced.Off
  s3 --> s1 : courtesy.Off, presence.Off, sun.brightness.Bright
  s3 --> s4 : courtesy.On, presence.On
  s3 --> s5 : forced.Off
  s3 --> s6 : courtesy.On, presence.On
  s4 --> s1 : alarm.armed.Off
  s4 --> s3 : alarm.armed.Off
  s4 --> s6 : toggle.Off
  s5 --> s1 : alarm.armed.Off, alarm.armed.On, courtesy.Off, courtesy.On, forced.Not, forced.On, presence.Off, presence.On, sun.brightness.Bright, sun.brightness.Dark, toggle.Off, toggle.On
  s5 --> s3 : forced.Not, forced.On
  s6 --> s1 : alarm.armed.Off
  s6 --> s3 : alarm.armed.Off
  s6 --> s4 : toggle.On
```

Its behave scenarios: [light_zone.feature](https://automate-home.readthedocs.io/en/latest/features/features.light_zone.feature-file.html).

---

## light.zone.hue

`home.appliance.light.zone.hue.Appliance`

A zone light for a bulb whose brightness, hue, saturation and colour
temperature can be set, such as a Philips Hue. It has the same states and
transitions as [light.zone](#lightzone). As for every
light, a saturation of 0 means white at the colour temperature, and any
other saturation the colour of the hue.

Each state reads its values from its own events:

- On: `circadian_rhythm.brightness`, `.hue`, `.saturation` and
  `.temperature`, scheduled during the day;
- Alarmed On: `alarm.brightness`, `alarm.hue` and `alarm.saturation`
  (red by default: 100%, 0°, 100%), and `temperature`;
- Forced On and the off states: `brightness`, `hue`, `saturation` and
  `temperature`, the user's values.

Its forced events are `home.appliance.light.indoor.dimmerable.event.forced`,
the ones the Home Assistant and KNX triggers of hue lights send. Only
`On`, `Off` and `Not` move it: `CircadianRhythm`, `LuxBalance`
and `Show` leave it as it is.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `alarm.armed` | `home.event.alarm.armed.Event` | `On`, `Off` |
| `courtesy` | `home.event.courtesy.Event` | `On`, `Off` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `toggle` | `home.event.toggle.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.indoor.dimmerable.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `LuxBalance`, `Show`, `Not` |

<!-- homectl graph type light.zone.hue -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  state "On" as s3
  state "Alarmed On" as s4
  state "Forced Off" as s5
  state "Alarmed Off" as s6
  [*] --> s1
  s1 --> s2 : forced.On
  s1 --> s3 : courtesy.On, presence.On, sun.brightness.DeepDark
  s1 --> s4 : courtesy.On, presence.On
  s1 --> s6 : courtesy.On, presence.On
  s2 --> s1 : alarm.armed.On, forced.Not, forced.Off, sun.brightness.Bright
  s2 --> s3 : forced.Not, forced.Off
  s3 --> s1 : courtesy.Off, presence.Off, sun.brightness.Bright
  s3 --> s4 : courtesy.On, presence.On
  s3 --> s5 : forced.Off
  s3 --> s6 : courtesy.On, presence.On
  s4 --> s1 : alarm.armed.Off
  s4 --> s3 : alarm.armed.Off
  s4 --> s6 : toggle.Off
  s5 --> s1 : alarm.armed.Off, alarm.armed.On, courtesy.Off, courtesy.On, forced.Not, forced.On, presence.Off, presence.On, sun.brightness.Bright, sun.brightness.Dark, toggle.Off, toggle.On
  s5 --> s3 : forced.Not, forced.On
  s6 --> s1 : alarm.armed.Off
  s6 --> s3 : alarm.armed.Off
  s6 --> s4 : toggle.On
```

Its behave scenarios: [light_zone_hue.feature](https://automate-home.readthedocs.io/en/latest/features/features.light_zone_hue.feature-file.html).

---

## socket.energy_guard

`home.appliance.socket.energy_guard.Appliance`

A socket for a power-hungry appliance, such as a washing machine or a
dishwasher, that can be switched off to shed load. When the house's
consumption is high and the guard is enabled, it becomes Detachable; if
the consumption stays high for long, it switches Off, and back On once the
consumption is low again.

- On → Detachable needs both `enable.On` and `power.consumption.High`.
- Detachable → On when the consumption drops (`Low`, `No`) or the
  guard is disabled (`enable.Off`); → Off on
  `power.consumption.duration.Long`.
- Forced On also unlocks on `enable`.

Default state: **On**.

| Event | Tag | Values |
|---|---|---|
| `enable` | `home.event.enable.Event` | `On`, `Off` |
| `power.consumption` | `home.event.power.consumption.Event` | `No`, `Low`, `High` |
| `power.consumption.duration` | `home.event.power.consumption.duration.Event` | `Short`, `Long` |
| `forced` | `home.appliance.socket.event.forced.Event` | `On`, `Off`, `Not` |

<!-- homectl graph type socket.energy_guard -o mermaid -->
```mermaid
stateDiagram-v2
  state "On" as s1
  state "Forced Off" as s2
  state "Detachable" as s3
  state "Off" as s4
  state "Forced On" as s5
  [*] --> s1
  s1 --> s2 : forced.Off
  s1 --> s3 : enable.On, power.consumption.High
  s2 --> s1 : forced.Not, forced.On
  s2 --> s3 : forced.Not, forced.On
  s2 --> s4 : enable.On, forced.Not, forced.On
  s3 --> s1 : enable.Off, power.consumption.Low, power.consumption.No
  s3 --> s2 : forced.Off
  s3 --> s4 : power.consumption.duration.Long
  s3 --> s5 : forced.On
  s4 --> s1 : power.consumption.Low, power.consumption.No
  s4 --> s5 : forced.On
  s5 --> s1 : enable.Off, enable.On, forced.Not, forced.Off
  s5 --> s3 : forced.Not, forced.Off
  s5 --> s4 : forced.Not, forced.Off
```

Its behave scenarios: [socket_energy_guard.feature](https://automate-home.readthedocs.io/en/latest/features/features.socket_energy_guard.feature-file.html).

---

## socket.presence

`home.appliance.socket.presence.Appliance`

A socket that only the user switches on, and that cuts the power when
everybody leaves, so nothing runs in an empty house.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.socket.event.forced.Event` | `On`, `Off`, `Not` |

<!-- homectl graph type socket.presence -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  [*] --> s1
  s1 --> s2 : forced.On
  s2 --> s1 : forced.Not, forced.Off, presence.Off
```

Its behave scenarios: [socket_presence.feature](https://automate-home.readthedocs.io/en/latest/features/features.socket_presence.feature-file.html).

---

## socket.presence.christmas

`home.appliance.socket.presence.christmas.Appliance`

A socket for Christmas lights. It is on during the holidays (Christmas,
New Year's Eve, Epiphany) and, in the Christmas season, in the dark
evenings when someone is at home. It turns off when the holidays are
over, in daylight, or when the house is empty outside a holiday.

- On during a holiday's Eve or Day; in the Christmas season
  (`holiday.christmas.Time`) also when someone is at home and it is very
  dark.
- Off, outside a holiday's Eve and Day, when nobody is at home or it isn't
  very dark, and when every holiday is `Over`.
- Both forced states unlock on most events once the natural state agrees.

Default state: **On**.

| Event | Tag | Values |
|---|---|---|
| `holiday.christmas` | `home.event.holiday.christmas.Event` | `Day`, `Eve`, `Time`, `Over` |
| `holiday.epiphany` | `home.event.holiday.epiphany.Event` | `Day`, `Eve`, `Over` |
| `holiday.san_silvester` | `home.event.holiday.san_silvester.Event` | `Day`, `Eve`, `Over` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `forced` | `home.appliance.socket.event.forced.Event` | `On`, `Off`, `Not` |

<!-- homectl graph type socket.presence.christmas -o mermaid -->
```mermaid
stateDiagram-v2
  state "On" as s1
  state "Off" as s2
  state "Forced Off" as s3
  state "Forced On" as s4
  [*] --> s1
  s1 --> s2 : holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Over, holiday.san_silvester.Over, presence.Off, sun.brightness.Bright, sun.brightness.Dark
  s1 --> s3 : forced.Off
  s2 --> s1 : holiday.christmas.Day, holiday.christmas.Eve, holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Day, holiday.epiphany.Eve, holiday.san_silvester.Day, holiday.san_silvester.Eve, presence.On, sun.brightness.DeepDark
  s2 --> s4 : forced.On
  s3 --> s1 : forced.Not, forced.On
  s3 --> s2 : forced.Not, forced.On, holiday.christmas.Day, holiday.christmas.Eve, holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Over, holiday.san_silvester.Over, presence.Off, presence.On, sun.brightness.Bright, sun.brightness.Dark
  s4 --> s1 : forced.Not, forced.Off, holiday.christmas.Day, holiday.christmas.Eve, holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Day, holiday.epiphany.Eve, holiday.epiphany.Over, holiday.san_silvester.Day, holiday.san_silvester.Eve, holiday.san_silvester.Over, presence.Off, sun.brightness.Bright, sun.brightness.Dark, sun.brightness.DeepDark
  s4 --> s2 : forced.Not, forced.Off, presence.Off
```

Its behave scenarios: [socket_presence_christmas.feature](https://automate-home.readthedocs.io/en/latest/features/features.socket_presence_christmas.feature-file.html).

---

## socket.presence.christmas.effect

`home.appliance.socket.presence.christmas.effect.Appliance`

A socket for Christmas lights that play effects, such as a Twinkly. It
is on and off as a Christmas socket (socket.presence.christmas), and,
while on, its lights play an effect chosen from the holiday and the
weather:

- the Christmas effect on Christmas Eve and Day, the New Year effect on
  New Year's Eve and Day, the Epiphany effect on the Epiphany's Eve and
  Day;
- otherwise the rainy days effect while it rains (any rain.Event but
  No), then the foggy days effect while it is foggy (fog.Event.On);
- otherwise the clear days effect.

Each effect's name, one the lights know, is set with its event, under
`socket.presence.christmas.effect.event.effect`: `clear.Event`,
`fog.Event`, `rain.Event`, `christmas.Event`, `new_year.Event`
and `epiphany.Event`. The weather comes from `home.event.rain.Event`
and `home.event.fog.Event`.

On and Forced On play the chosen effect; Off and Forced Off have none.
The weather and the names never change the state. The contract shows
the clear days effect, the one chosen with the default events.

Default state: **On**.

| Event | Tag | Values |
|---|---|---|
| `holiday.christmas` | `home.event.holiday.christmas.Event` | `Day`, `Eve`, `Time`, `Over` |
| `holiday.epiphany` | `home.event.holiday.epiphany.Event` | `Day`, `Eve`, `Over` |
| `holiday.san_silvester` | `home.event.holiday.san_silvester.Event` | `Day`, `Eve`, `Over` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `forced` | `home.appliance.socket.event.forced.Event` | `On`, `Off`, `Not` |

<!-- homectl graph type socket.presence.christmas.effect -o mermaid -->
```mermaid
stateDiagram-v2
  state "On" as s1
  state "Off" as s2
  state "Forced Off" as s3
  state "Forced On" as s4
  [*] --> s1
  s1 --> s2 : holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Over, holiday.san_silvester.Over, presence.Off, sun.brightness.Bright, sun.brightness.Dark
  s1 --> s3 : forced.Off
  s2 --> s1 : holiday.christmas.Day, holiday.christmas.Eve, holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Day, holiday.epiphany.Eve, holiday.san_silvester.Day, holiday.san_silvester.Eve, presence.On, sun.brightness.DeepDark
  s2 --> s4 : forced.On
  s3 --> s1 : forced.Not, forced.On
  s3 --> s2 : forced.Not, forced.On, holiday.christmas.Day, holiday.christmas.Eve, holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Over, holiday.san_silvester.Over, presence.Off, presence.On, sun.brightness.Bright, sun.brightness.Dark
  s4 --> s1 : forced.Not, forced.Off, holiday.christmas.Day, holiday.christmas.Eve, holiday.christmas.Over, holiday.christmas.Time, holiday.epiphany.Day, holiday.epiphany.Eve, holiday.epiphany.Over, holiday.san_silvester.Day, holiday.san_silvester.Eve, holiday.san_silvester.Over, presence.Off, sun.brightness.Bright, sun.brightness.Dark, sun.brightness.DeepDark
  s4 --> s2 : forced.Not, forced.Off, presence.Off
```

Its behave scenarios: [socket_presence_christmas_effect.feature](https://automate-home.readthedocs.io/en/latest/features/features.socket_presence_christmas_effect.feature-file.html).

---

## sprinkler

`home.appliance.sprinkler.Appliance`

A garden sprinkler that waters from sunset to sunrise, when enabled. It
waters less (Partially On) when it has rained recently or rain is
forecast, and it stops when it rains. The user can force either mode, or
force it off.

- Off → On or Partially On at `sun.phase.Sunset`, if it is enabled and
  not raining: Partially On if `rain.in_the_past.On` or
  `rain.forecast.On`.
- On and Partially On → Off at sunrise, on `enable.Off`, or when it rains
  (`rain.Gentle`).
- Every forced state ends at sunrise.
- On and Forced On water for `duration`, Partially On and Forced
  Partially On for `partially_on.duration`.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `enable` | `home.event.enable.Event` | `On`, `Off` |
| `rain` | `home.event.rain.Event` | `No`, `Mist`, `Gentle`, `Heavy`, `Storm` |
| `rain.forecast` | `home.event.rain.forecast.Event` | `On`, `Off` |
| `rain.in_the_past` | `home.event.rain.in_the_past.Event` | `On`, `Off` |
| `sun.phase` | `home.event.sun.phase.Event` | `Sunset`, `Sunrise` |
| `forced` | `home.appliance.sprinkler.event.forced.Event` | `On`, `PartiallyOn`, `Off`, `Not` |

<!-- homectl graph type sprinkler -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  state "Forced Partially On" as s3
  state "On" as s4
  state "Partially On" as s5
  state "Forced Off" as s6
  [*] --> s1
  s1 --> s2 : forced.On
  s1 --> s3 : forced.PartiallyOn
  s1 --> s4 : enable.On, rain.No, sun.phase.Sunset
  s1 --> s5 : enable.On, rain.No, rain.forecast.Off, rain.in_the_past.Off, sun.phase.Sunset
  s2 --> s1 : forced.Not, forced.Off, sun.phase.Sunrise
  s2 --> s4 : forced.Not, forced.Off
  s2 --> s5 : forced.Not, forced.Off
  s3 --> s1 : forced.Not, forced.Off, sun.phase.Sunrise
  s3 --> s4 : forced.Not, forced.Off
  s3 --> s5 : forced.Not, forced.Off
  s4 --> s1 : enable.Off, rain.Gentle, rain.forecast.On, rain.in_the_past.On, sun.phase.Sunrise
  s4 --> s3 : forced.PartiallyOn
  s4 --> s5 : rain.forecast.On, rain.in_the_past.On
  s4 --> s6 : forced.Off
  s5 --> s1 : enable.Off, rain.Gentle, rain.forecast.On, rain.in_the_past.On, sun.phase.Sunrise
  s5 --> s4 : rain.forecast.Off, rain.in_the_past.Off
  s5 --> s6 : forced.Off
  s6 --> s1 : forced.Not, forced.Off, sun.phase.Sunrise
  s6 --> s2 : forced.On
  s6 --> s3 : forced.PartiallyOn
  s6 --> s4 : forced.Not, forced.Off
  s6 --> s5 : forced.Not, forced.Off
```

Its behave scenarios: [sprinkler.feature](https://automate-home.readthedocs.io/en/latest/features/features.sprinkler.feature-file.html).

---

## curtain.indoor.blackout

`home.appliance.curtain.indoor.blackout.Appliance`

A blackout curtain for a bedroom. It closes at civil sunset or when the
occupant falls asleep, and opens at civil sunrise once the occupant is
awake or sleepy.

- Closed → Opened at `sun.twilight.civil.Sunrise` unless the occupant is
  asleep, or on `sleepiness.Awake` or `Sleepy` after sunrise.
- The forced states unlock when the natural state agrees: Forced Opened at
  sunrise or on waking up, Forced Closed at sunset or on falling asleep.

Default state: **Opened**.

| Event | Tag | Values |
|---|---|---|
| `sleepiness` | `home.event.sleepiness.Event` | `Asleep`, `Awake`, `Sleepy` |
| `sun.twilight.civil` | `home.event.sun.twilight.civil.Event` | `Sunset`, `Sunrise` |
| `forced` | `home.appliance.curtain.event.forced.Event` | `Opened`, `Closed`, `Not` |

<!-- homectl graph type curtain.indoor.blackout -o mermaid -->
```mermaid
stateDiagram-v2
  state "Opened" as s1
  state "Closed" as s2
  state "Forced Closed" as s3
  state "Forced Opened" as s4
  [*] --> s1
  s1 --> s2 : sleepiness.Asleep, sun.twilight.civil.Sunset
  s1 --> s3 : forced.Closed
  s2 --> s1 : sleepiness.Awake, sleepiness.Sleepy, sun.twilight.civil.Sunrise
  s2 --> s4 : forced.Opened
  s3 --> s1 : forced.Not, forced.Opened
  s3 --> s2 : sleepiness.Asleep, sun.twilight.civil.Sunset
  s4 --> s1 : sleepiness.Awake, sleepiness.Sleepy, sun.twilight.civil.Sunrise
  s4 --> s2 : forced.Closed, forced.Not
```

Its behave scenarios: [curtain_indoor_blackout.feature](https://automate-home.readthedocs.io/en/latest/features/features.curtain_indoor_blackout.feature-file.html).

---

## curtain.outdoor

`home.appliance.curtain.outdoor.Appliance`

An outdoor curtain that shades a window and protects itself from the
wind. It closes when the bright sun hits the window, and at civil sunset.
It opens at civil sunrise, when the sun leaves the window, when it gets
dark, and always when the wind is strong.

- Bright sun closes it only while the sun hits the window
  (`sun.hit.Sunhit`), and the other way round.
- It closes only while the wind is weak: `wind.Weak` closes it if a
  reason to close is already there.
- Darkness and `sun.hit.Sunleft` open it only before civil sunset.
- Both forced states unlock on most events once the natural state agrees.

Default state: **Opened**.

| Event | Tag | Values |
|---|---|---|
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `sun.hit` | `home.event.sun.hit.Event` | `Sunhit`, `Sunleft` |
| `sun.twilight.civil` | `home.event.sun.twilight.civil.Event` | `Sunset`, `Sunrise` |
| `wind` | `home.event.wind.Event` | `Strong`, `Weak` |
| `forced` | `home.appliance.curtain.event.forced.Event` | `Opened`, `Closed`, `Not` |

<!-- homectl graph type curtain.outdoor -o mermaid -->
```mermaid
stateDiagram-v2
  state "Opened" as s1
  state "Closed" as s2
  state "Forced Closed" as s3
  state "Forced Opened" as s4
  [*] --> s1
  s1 --> s2 : sun.brightness.Bright, sun.hit.Sunhit, sun.twilight.civil.Sunset, wind.Weak
  s1 --> s3 : forced.Closed
  s2 --> s1 : sun.brightness.Dark, sun.brightness.DeepDark, sun.hit.Sunleft, sun.twilight.civil.Sunrise, wind.Strong
  s2 --> s4 : forced.Opened
  s3 --> s1 : forced.Not, forced.Opened
  s3 --> s2 : forced.Not, forced.Opened, sun.hit.Sunhit, sun.twilight.civil.Sunrise, sun.twilight.civil.Sunset, wind.Weak
  s4 --> s1 : forced.Closed, forced.Not, sun.hit.Sunhit, sun.hit.Sunleft, sun.twilight.civil.Sunrise, wind.Strong, wind.Weak
  s4 --> s2 : forced.Closed, forced.Not
```

Its behave scenarios: [curtain_outdoor.feature](https://automate-home.readthedocs.io/en/latest/features/features.curtain_outdoor.feature-file.html).

---

## curtain.outdoor.bedroom

`home.appliance.curtain.outdoor.bedroom.Appliance`

An outdoor curtain for a bedroom window. It behaves as the outdoor
curtain ([curtain.outdoor](#curtainoutdoor)), and it also
closes when the occupant falls asleep and opens when they wake up. Strong
wind always opens it.

- `sleepiness.Awake` opens it, unless it is after sunset or the bright
  sun hits the window.
- While the occupant is asleep, darkness and `sun.hit.Sunleft` don't open
  it.
- Both forced states unlock on most events, sleepiness included, once the
  natural state agrees.

Default state: **Opened**.

| Event | Tag | Values |
|---|---|---|
| `sleepiness` | `home.event.sleepiness.Event` | `Asleep`, `Awake`, `Sleepy` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `sun.hit` | `home.event.sun.hit.Event` | `Sunhit`, `Sunleft` |
| `sun.twilight.civil` | `home.event.sun.twilight.civil.Event` | `Sunset`, `Sunrise` |
| `wind` | `home.event.wind.Event` | `Strong`, `Weak` |
| `forced` | `home.appliance.curtain.event.forced.Event` | `Opened`, `Closed`, `Not` |

<!-- homectl graph type curtain.outdoor.bedroom -o mermaid -->
```mermaid
stateDiagram-v2
  state "Opened" as s1
  state "Closed" as s2
  state "Forced Closed" as s3
  state "Forced Opened" as s4
  [*] --> s1
  s1 --> s2 : sleepiness.Asleep, sun.brightness.Bright, sun.hit.Sunhit, sun.twilight.civil.Sunset, wind.Weak
  s1 --> s3 : forced.Closed
  s2 --> s1 : sleepiness.Awake, sun.brightness.Dark, sun.brightness.DeepDark, sun.hit.Sunleft, sun.twilight.civil.Sunrise, wind.Strong
  s2 --> s4 : forced.Opened
  s3 --> s1 : forced.Not, forced.Opened
  s3 --> s2 : forced.Not, forced.Opened, sleepiness.Asleep, sleepiness.Awake, sleepiness.Sleepy, sun.hit.Sunhit, sun.twilight.civil.Sunrise, sun.twilight.civil.Sunset, wind.Weak
  s4 --> s1 : forced.Closed, forced.Not, sleepiness.Awake, sleepiness.Sleepy, sun.hit.Sunhit, sun.hit.Sunleft, sun.twilight.civil.Sunrise, wind.Strong, wind.Weak
  s4 --> s2 : forced.Closed, forced.Not
```

Its behave scenarios: [curtain_outdoor_bedroom.feature](https://automate-home.readthedocs.io/en/latest/features/features.curtain_outdoor_bedroom.feature-file.html).

---

## thermostat.presence

`home.appliance.thermostat.presence.Appliance`

A thermostat driven by a command and by presence. `clima.command`
chooses Off, Keeping or On, and On applies only while someone is at home.
The user can force On, Off or Keeping.

- On needs both `clima.command.On` and `presence.On`; with the command
  On and nobody at home, it is Keeping.
- Keeping and Forced Keeping hold `keep.setpoint` (e.g. a frost guard),
  the other states `setpoint`.

Default state: **Keeping**.

| Event | Tag | Values |
|---|---|---|
| `clima.command` | `home.event.clima.command.Event` | `On`, `Off`, `Keep` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.thermostat.presence.event.forced.Event` | `Off`, `On`, `Keep`, `Not` |

<!-- homectl graph type thermostat.presence -o mermaid -->
```mermaid
stateDiagram-v2
  state "Keeping" as s1
  state "Off" as s2
  state "Forced Off" as s3
  state "Forced On" as s4
  state "On" as s5
  state "Forced Keeping" as s6
  [*] --> s1
  s1 --> s2 : clima.command.Off
  s1 --> s3 : forced.Off
  s1 --> s4 : forced.On
  s1 --> s5 : clima.command.On, presence.On
  s2 --> s1 : clima.command.Keep, clima.command.On
  s2 --> s4 : forced.On
  s2 --> s5 : clima.command.On
  s2 --> s6 : forced.Keep
  s3 --> s1 : forced.Not
  s3 --> s2 : clima.command.Off, forced.Not, presence.Off, presence.On
  s3 --> s4 : forced.On
  s3 --> s5 : forced.Not
  s3 --> s6 : forced.Keep
  s4 --> s1 : forced.Not
  s4 --> s2 : forced.Not
  s4 --> s3 : forced.Off
  s4 --> s5 : clima.command.On, forced.Not, presence.On
  s4 --> s6 : forced.Keep
  s5 --> s1 : clima.command.Keep, presence.Off
  s5 --> s2 : clima.command.Off
  s5 --> s3 : forced.Off
  s5 --> s6 : forced.Keep
  s6 --> s1 : clima.command.Keep, clima.command.On, forced.Not, presence.Off, presence.On
  s6 --> s2 : forced.Not
  s6 --> s3 : forced.Off
  s6 --> s4 : forced.On
  s6 --> s5 : forced.Not
```

Its behave scenarios: [thermostat_presence.feature](https://automate-home.readthedocs.io/en/latest/features/features.thermostat_presence.feature-file.html).

---

## sound.player

`home.appliance.sound.player.Appliance`

A music player that follows the household's sleep. When the occupant
wakes up (`sleepiness.Awake`) it fades in, and when they fall asleep
while it plays, it fades out; `elapsed.On` ends each fade. The user can
force a playlist at a fixed volume (Forced On), a playlist that follows
the time of day (Forced Circadian Rhythm), or silence (Forced Off, which
also skips the morning's fade in). Forced on while the occupant is
sleepy, it plays at the sleepy volume instead (Sleepy Forced On).

A player can instead **greet** whoever gets up. While `greeting.On` (set
per player and per morning by the configuration), `Awake` doesn't start
a fade in: the player enters Greeting once someone is up (`presence.On`)
and it hasn't played yet (`elapsed.Off`), whichever arrives last.
Greeting has no end of its own: `greeting.Off`, `forced.Off` or
`presence.Off` ends it.

- Off → Fade In on `sleepiness.Awake` only if the fade hasn't run yet
  (`elapsed.Off`) and `greeting.Off`.
- `forced.On` goes to Sleepy Forced On if the occupant is sleepy, to
  Forced On otherwise; `sleepiness.Awake` and `sleepiness.Sleepy` move
  between the two.
- Falling asleep (`sleepiness.Asleep`) while it plays starts a Fade Out
  if someone is at home.
- Unforcing Forced On, Sleepy Forced On or Forced Circadian Rhythm lands in
  Off without replaying the kept events, so an `Awake` kept from the
  morning doesn't restart the fade in. Unforcing Forced Off recomputes the
  natural state: Off, Fade In or Greeting.
- Fade In and Greeting ignore `forced.On` and `forced.CircadianRhythm`,
  because the device echoes its own play as a forced On.

The playlist and the volume each state plays:

- Forced On, Greeting: `playlist` and `volume`; Greeting ramps from
  `fade_in.volume` to `volume` as `fade_in.volume_scale` goes from 0
  to 100;
- Sleepy Forced On: `playlist` and `sleepy_volume`, played at
  `volume_scale` percent (default 100), to fade it out without losing
  the sleepy volume;
- Forced Circadian Rhythm: `volume`, and the playlist of the current
  `user` (A, B or C) among `forced.circadian_rhythm.playlist_a`,
  `_b` and `_c`, which a schedule changes during the day;
- Fade In: `fade_in.playlist` and `fade_in.volume`, played at
  `fade_in.volume_scale` percent: increasing percentages step the fade
  up;
- Fade Out: `fade_out.playlist` and `fade_out.volume`, played at
  `fade_out.volume_scale` percent: decreasing percentages step it down.

Default state: **Off**.

| Event | Tag | Values |
|---|---|---|
| `elapsed` | `home.event.elapsed.Event` | `On`, `Off` |
| `greeting` | `home.appliance.sound.player.event.greeting.Event` | `On`, `Off` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sleepiness` | `home.event.sleepiness.Event` | `Asleep`, `Awake`, `Sleepy` |
| `forced` | `home.appliance.sound.player.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `Not` |

<!-- homectl graph type sound.player -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Fade In" as s2
  state "Sleepy Forced On" as s3
  state "Forced Circadian Rhythm" as s4
  state "Forced On" as s5
  state "Forced Off" as s6
  state "Greeting" as s7
  state "Fade Out" as s8
  [*] --> s1
  s1 --> s2 : sleepiness.Awake
  s1 --> s3 : forced.On
  s1 --> s4 : forced.CircadianRhythm
  s1 --> s5 : forced.On
  s1 --> s7 : elapsed.Off, greeting.On, presence.On
  s2 --> s1 : elapsed.On, presence.Off
  s2 --> s6 : forced.Off
  s3 --> s1 : forced.Not, forced.Off, presence.Off, sleepiness.Asleep
  s3 --> s4 : forced.CircadianRhythm, sleepiness.Asleep
  s3 --> s5 : sleepiness.Awake
  s3 --> s8 : sleepiness.Asleep
  s4 --> s1 : forced.Not, forced.Off, presence.Off, sleepiness.Asleep
  s4 --> s5 : sleepiness.Asleep
  s4 --> s8 : sleepiness.Asleep
  s5 --> s1 : forced.Not, forced.Off, presence.Off, sleepiness.Asleep
  s5 --> s3 : sleepiness.Sleepy
  s5 --> s4 : sleepiness.Asleep
  s5 --> s8 : sleepiness.Asleep
  s6 --> s1 : forced.Not, presence.Off
  s6 --> s2 : forced.Not
  s6 --> s4 : forced.CircadianRhythm
  s6 --> s5 : forced.On
  s6 --> s7 : forced.Not
  s7 --> s1 : greeting.Off, presence.Off
  s7 --> s6 : forced.Off
  s8 --> s1 : elapsed.On, presence.Off
```

Its behave scenarios: [sound_player.feature](https://automate-home.readthedocs.io/en/latest/features/features.sound_player.feature-file.html).

---

## sensor.alarm

`home.appliance.sensor.alarm.Appliance`

Follows an alarm zone: Armed when it is armed, Triggered when a sensor
fires while it is armed. When the sensor stops, it goes back to Armed, or
to Unarmed if the alarm was unarmed in the meantime. Arming while a sensor
is already firing goes straight to Triggered.

Default state: **Unarmed**.

| Event | Tag | Values |
|---|---|---|
| `alarm.armed` | `home.event.alarm.armed.Event` | `On`, `Off` |
| `alarm.triggered` | `home.event.alarm.triggered.Event` | `On`, `Off` |

<!-- homectl graph type sensor.alarm -o mermaid -->
```mermaid
stateDiagram-v2
  state "Unarmed" as s1
  state "Armed" as s2
  state "Triggered" as s3
  [*] --> s1
  s1 --> s2 : alarm.armed.On
  s1 --> s3 : alarm.armed.On
  s2 --> s1 : alarm.armed.Off
  s2 --> s3 : alarm.triggered.On
  s3 --> s1 : alarm.armed.Off
  s3 --> s2 : alarm.triggered.Off
```

Its behave scenarios: [sensor_alarm.feature](https://automate-home.readthedocs.io/en/latest/features/features.sensor_alarm.feature-file.html).

---

## sensor.motion

`home.appliance.sensor.motion.Appliance`

Follows a motion detector: Spotted or Missed.

Default state: **Missed**.

| Event | Tag | Values |
|---|---|---|
| `motion` | `home.event.motion.Event` | `Spotted`, `Missed` |

<!-- homectl graph type sensor.motion -o mermaid -->
```mermaid
stateDiagram-v2
  state "Missed" as s1
  state "Spotted" as s2
  [*] --> s1
  s1 --> s2 : motion.Spotted
  s2 --> s1 : motion.Missed
```

---

## sensor.rainmeter

`home.appliance.sensor.rainmeter.Appliance`

Whether it is raining now: Gentle raining or Not raining. The sprinklers
react to the same `rain` event.

Default state: **Not raining**.

| Event | Tag | Values |
|---|---|---|
| `rain` | `home.event.rain.Event` | `No`, `Mist`, `Gentle`, `Heavy`, `Storm` |

<!-- homectl graph type sensor.rainmeter -o mermaid -->
```mermaid
stateDiagram-v2
  state "Not raining" as s1
  state "Gentle raining" as s2
  [*] --> s1
  s1 --> s2 : rain.Gentle
  s2 --> s1 : rain.No
```

---

## sensor.scene

`home.appliance.sensor.scene.Appliance`

A scene button: Triggered when it is pressed, Untriggered a few seconds
later or when the scene ends. A scene usually starts on the change from
Untriggered to Triggered.

Default state: **Untriggered**.

| Event | Tag | Values |
|---|---|---|
| `scene` | `home.event.scene.Event` | `Triggered`, `Untriggered` |

<!-- homectl graph type sensor.scene -o mermaid -->
```mermaid
stateDiagram-v2
  state "Untriggered" as s1
  state "Triggered" as s2
  [*] --> s1
  s1 --> s2 : scene.Triggered
  s2 --> s1 : scene.Untriggered
```
