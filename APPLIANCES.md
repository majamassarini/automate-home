# Appliance reference

Every appliance type: what it is for, the events it reacts to, and its
states.

The events tables and the state diagrams are generated from each type's
contract (`homectl describe type TYPE`, `homectl graph type TYPE -o
mermaid`), and a test checks that the diagrams match the code. Events are
named as for that type: `forced.On` is the type's own forced event. An
arrow means that the event **can** lead from one state to the other;
whether it does depends on the other events the appliance keeps, which the
notes under each diagram explain. The events between two states share one
arrow.

Two mechanisms explain most of the arrows leaving a forced state:

- **Unforcing**: `forced.Not`, or the forced event that undoes the state
  (`forced.Off` in Forced On), recomputes the natural state from the
  events the appliance keeps, so it can land in any unforced state.
- **Auto-unlock**: in some forced states, an event that makes the natural
  state agree with the forced one releases it: the appliance moves to the
  natural state, and automation takes over again.

Sensors with a single state (`sensor.anemometer`, `sensor.crepuscular`,
`sensor.luxmeter`, `sensor.powermeter`, `sensor.thermometer`) only keep
their last value, and aren't described here.

## Contents

- Lights: [Light](#light), [Light — Zone](#light--zone), [Light — Zone Hue](#light--zone-hue), [Light — Indoor Dimmerable](#light--indoor-dimmerable), [Light — Indoor Hue](#light--indoor-hue), [Light — Presence](#light--presence)
- Sockets: [Socket — Presence](#socket--presence), [Socket — Presence Christmas](#socket--presence-christmas), [Socket — Energy Guard](#socket--energy-guard)
- Garden: [Sprinkler](#sprinkler)
- Curtains: [Curtain — Indoor Blackout](#curtain--indoor-blackout), [Curtain — Outdoor](#curtain--outdoor), [Curtain — Outdoor Bedroom](#curtain--outdoor-bedroom)
- Heating: [Thermostat — Presence](#thermostat--presence)
- Sound: [Sound Player](#sound-player)
- Sensors: [Sensor — Motion](#sensor--motion), [Sensor — Alarm](#sensor--alarm), [Sensor — Rainmeter](#sensor--rainmeter), [Sensor — Scene](#sensor--scene)

---

## Light

**Type:** `light` (`home.appliance.light.Appliance`)

A courtesy light that follows the sun. It turns on when someone needs
courtesy light and the room is very dark, and off when courtesy ends or
the room gets bright. A forced event overrides the automation in either
direction.

### Events

| Event | Tag | Values |
|---|---|---|
| `courtesy` | `home.event.courtesy.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `forced` | `home.appliance.light.event.forced.Event` | `On`, `Off`, `Not` |

### States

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

- Off → On needs both `courtesy.On` and `sun.brightness.DeepDark`, in any
  order.
- Forced Off unlocks on a brightness change once the natural state is Off.

---

## Light — Zone

**Type:** `light.zone` (`home.appliance.light.zone.Appliance`)

A light for a zone, such as a corridor or a staircase, that also takes
part in the alarm system. It turns on when someone is in the zone
(`presence` or `courtesy`) and it is very dark. While the alarm is armed,
someone in the zone moves it to an alarmed state instead, where `toggle`
switches it between Alarmed On and Alarmed Off, e.g. to make it blink.

### Events

| Event | Tag | Values |
|---|---|---|
| `alarm.armed` | `home.event.alarm.armed.Event` | `On`, `Off` |
| `courtesy` | `home.event.courtesy.Event` | `On`, `Off` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `toggle` | `home.event.toggle.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.event.forced.Event` | `On`, `Off`, `Not` |

### States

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

- Off → On on `presence.On` or `courtesy.On` while it is very dark and the
  alarm is unarmed, or on `sun.brightness.DeepDark` while someone is there.
- Off or On → Alarmed On or Alarmed Off on `presence.On` or `courtesy.On`
  while the alarm is armed: the kept `toggle` picks which.
- On → Off when both presence and courtesy are Off, or when it gets bright.
- Alarmed On or Alarmed Off → On or Off on `alarm.armed.Off`: On if someone
  is still there and it isn't bright.
- Forced On unlocks on `sun.brightness.Bright` or `alarm.armed.On`; Forced
  Off unlocks on any event once the natural state is Off.

---

## Light — Zone Hue

**Type:** `light.zone.hue` (`home.appliance.light.zone.hue.Appliance`)

A zone light (see [Light — Zone](#light--zone)) for a bulb whose
brightness, hue, saturation and colour temperature can be set, such as a
Philips Hue. It has the same states and transitions. Each state reads its
values from its own events. As for every light, a saturation of 0 means
white at the colour temperature, and any other saturation the colour of
the hue.

| State | Brightness, hue, saturation and temperature from |
|---|---|
| On | `circadian_rhythm.*`: the circadian rhythm, scheduled during the day |
| Alarmed On | `alarm.brightness`, `alarm.hue`, `alarm.saturation` (red by default: 100%, 0°, 100%), and `temperature` |
| Forced On, and the off states | `brightness`, `hue`, `saturation`, `temperature`: the user's values |

Unlike the zone light, its forced events are
`home.appliance.light.indoor.dimmerable.event.forced`, the ones the Home
Assistant and KNX triggers of hue lights send. Only `On`, `Off` and `Not`
move it: `CircadianRhythm`, `LuxBalance` and `Show` leave it as it is.

### Events

| Event | Tag | Values |
|---|---|---|
| `alarm.armed` | `home.event.alarm.armed.Event` | `On`, `Off` |
| `courtesy` | `home.event.courtesy.Event` | `On`, `Off` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `toggle` | `home.event.toggle.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.indoor.dimmerable.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `LuxBalance`, `Show`, `Not` |

### States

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

The notes of [Light — Zone](#light--zone) apply.

---

## Light — Indoor Dimmerable

**Type:** `light.indoor.dimmerable` (`home.appliance.light.indoor.dimmerable.Appliance`)

A dimmable light that only the user turns on: it has no automatic On.
Each forced event picks a mode: On, Circadian Rhythm (the brightness
follows the time of day), Lux Balancing (it keeps a target light level)
or Show. `forced.Not` or `forced.Off` turns it off, and so does
`presence.Off`, when everybody leaves.

### Events

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `forced` | `home.appliance.light.indoor.dimmerable.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `LuxBalance`, `Show`, `Not` |

### States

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

---

## Light — Indoor Hue

**Type:** `light.indoor.hue` (`home.appliance.light.indoor.hue.Appliance`)

A dimmable light (see [Light — Indoor
Dimmerable](#light--indoor-dimmerable)) for a bulb whose hue, saturation
and colour temperature can be set too, such as a Philips Hue. It has the
same states and transitions. Forced Circadian Rhythm reads all its values
from `circadian_rhythm.*`, Forced Lux Balancing its brightness from
`lux_balancing.brightness`; the other states read the user's values.

### Events

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `forced` | `home.appliance.light.indoor.dimmerable.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `LuxBalance`, `Show`, `Not` |

### States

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

---

## Light — Presence

**Type:** `light.presence` (`home.appliance.light.presence.Appliance`)

A light that only the user turns on, and that turns itself off when
everybody leaves.

### Events

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.light.event.forced.Event` | `On`, `Off`, `Not` |

### States

<!-- homectl graph type light.presence -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  [*] --> s1
  s1 --> s2 : forced.On
  s2 --> s1 : forced.Not, forced.Off, presence.Off
```

---

## Socket — Presence

**Type:** `socket.presence` (`home.appliance.socket.presence.Appliance`)

A socket that only the user switches on, and that cuts the power when
everybody leaves, so nothing runs in an empty house.

### Events

| Event | Tag | Values |
|---|---|---|
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.socket.event.forced.Event` | `On`, `Off`, `Not` |

### States

<!-- homectl graph type socket.presence -o mermaid -->
```mermaid
stateDiagram-v2
  state "Off" as s1
  state "Forced On" as s2
  [*] --> s1
  s1 --> s2 : forced.On
  s2 --> s1 : forced.Not, forced.Off, presence.Off
```

---

## Socket — Presence Christmas

**Type:** `socket.presence.christmas` (`home.appliance.socket.presence.christmas.Appliance`)

A socket for Christmas lights. It is on during the holidays (Christmas,
New Year's Eve, Epiphany) and, in the Christmas season, in the dark
evenings when someone is at home. It turns off when the holidays are
over, in daylight, or when the house is empty outside a holiday. It
starts On.

### Events

| Event | Tag | Values |
|---|---|---|
| `holiday.christmas` | `home.event.holiday.christmas.Event` | `Day`, `Eve`, `Time`, `Over` |
| `holiday.epiphany` | `home.event.holiday.epiphany.Event` | `Day`, `Eve`, `Over` |
| `holiday.san_silvester` | `home.event.holiday.san_silvester.Event` | `Day`, `Eve`, `Over` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `forced` | `home.appliance.socket.event.forced.Event` | `On`, `Off`, `Not` |

### States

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

- On during a holiday's Eve or Day; in the Christmas season
  (`holiday.christmas.Time`) also when someone is at home and it is very
  dark.
- Off, outside a holiday's Eve and Day, when nobody is at home or it isn't
  very dark, and when every holiday is `Over`.
- Both forced states unlock on most events once the natural state agrees.

---

## Socket — Energy Guard

**Type:** `socket.energy_guard` (`home.appliance.socket.energy_guard.Appliance`)

A socket for a power-hungry appliance, such as a washing machine or a
dishwasher, that can be switched off to shed load. It starts On. When the
house's consumption is high and the guard is enabled, it becomes
Detachable; if the consumption stays high for long, it switches Off, and
back On once the consumption is low again.

### Events

| Event | Tag | Values |
|---|---|---|
| `enable` | `home.event.enable.Event` | `On`, `Off` |
| `power.consumption` | `home.event.power.consumption.Event` | `No`, `Low`, `High` |
| `power.consumption.duration` | `home.event.power.consumption.duration.Event` | `Short`, `Long` |
| `forced` | `home.appliance.socket.event.forced.Event` | `On`, `Off`, `Not` |

### States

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

- On → Detachable needs both `enable.On` and `power.consumption.High`.
- Detachable → On when the consumption drops (`Low`, `No`) or the guard is
  disabled (`enable.Off`); → Off on `power.consumption.duration.Long`.
- Forced On also unlocks on `enable`.

---

## Sprinkler

**Type:** `sprinkler` (`home.appliance.sprinkler.Appliance`)

A garden sprinkler that waters from sunset to sunrise, when enabled. It
waters less (Partially On) when it has rained recently or rain is
forecast, and it stops when it rains. The user can force either mode, or
force it off.

### Events

| Event | Tag | Values |
|---|---|---|
| `enable` | `home.event.enable.Event` | `On`, `Off` |
| `rain` | `home.event.rain.Event` | `No`, `Mist`, `Gentle`, `Heavy`, `Storm` |
| `rain.forecast` | `home.event.rain.forecast.Event` | `On`, `Off` |
| `rain.in_the_past` | `home.event.rain.in_the_past.Event` | `On`, `Off` |
| `sun.phase` | `home.event.sun.phase.Event` | `Sunset`, `Sunrise` |
| `forced` | `home.appliance.sprinkler.event.forced.Event` | `On`, `PartiallyOn`, `Off`, `Not` |

### States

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

- Off → On or Partially On at `sun.phase.Sunset`, if it is enabled and not
  raining: Partially On if `rain.in_the_past.On` or `rain.forecast.On`.
- On and Partially On → Off at sunrise, on `enable.Off`, or when it rains
  (`rain.Gentle`).
- Every forced state ends at sunrise.

---

## Curtain — Indoor Blackout

**Type:** `curtain.indoor.blackout` (`home.appliance.curtain.indoor.blackout.Appliance`)

A blackout curtain for a bedroom. It closes at civil sunset or when the
occupant falls asleep, and opens at civil sunrise once the occupant is
awake or sleepy.

### Events

| Event | Tag | Values |
|---|---|---|
| `sleepiness` | `home.event.sleepiness.Event` | `Asleep`, `Awake`, `Sleepy` |
| `sun.twilight.civil` | `home.event.sun.twilight.civil.Event` | `Sunset`, `Sunrise` |
| `forced` | `home.appliance.curtain.event.forced.Event` | `Opened`, `Closed`, `Not` |

### States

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

- Closed → Opened at `sun.twilight.civil.Sunrise` unless the occupant is
  asleep, or on `sleepiness.Awake` or `Sleepy` after sunrise.
- The forced states unlock when the natural state agrees: Forced Opened at
  sunrise or on waking up, Forced Closed at sunset or on falling asleep.

---

## Curtain — Outdoor

**Type:** `curtain.outdoor` (`home.appliance.curtain.outdoor.Appliance`)

An outdoor curtain that shades a window and protects itself from the
wind. It closes when the bright sun hits the window, and at civil sunset.
It opens at civil sunrise, when the sun leaves the window, when it gets
dark, and always when the wind is strong.

### Events

| Event | Tag | Values |
|---|---|---|
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `sun.hit` | `home.event.sun.hit.Event` | `Sunhit`, `Sunleft` |
| `sun.twilight.civil` | `home.event.sun.twilight.civil.Event` | `Sunset`, `Sunrise` |
| `wind` | `home.event.wind.Event` | `Strong`, `Weak` |
| `forced` | `home.appliance.curtain.event.forced.Event` | `Opened`, `Closed`, `Not` |

### States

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

- Bright sun closes it only while the sun hits the window
  (`sun.hit.Sunhit`), and the other way round.
- It closes only while the wind is weak: `wind.Weak` closes it if a reason
  to close is already there.
- Darkness and `sun.hit.Sunleft` open it only before civil sunset.
- Both forced states unlock on most events once the natural state agrees.

---

## Curtain — Outdoor Bedroom

**Type:** `curtain.outdoor.bedroom` (`home.appliance.curtain.outdoor.bedroom.Appliance`)

An outdoor curtain for a bedroom window. It behaves as the outdoor
curtain, and it also closes when the occupant falls asleep and opens when
they wake up. Strong wind always opens it.

### Events

| Event | Tag | Values |
|---|---|---|
| `sleepiness` | `home.event.sleepiness.Event` | `Asleep`, `Awake`, `Sleepy` |
| `sun.brightness` | `home.event.sun.brightness.Event` | `Bright`, `Dark`, `DeepDark` |
| `sun.hit` | `home.event.sun.hit.Event` | `Sunhit`, `Sunleft` |
| `sun.twilight.civil` | `home.event.sun.twilight.civil.Event` | `Sunset`, `Sunrise` |
| `wind` | `home.event.wind.Event` | `Strong`, `Weak` |
| `forced` | `home.appliance.curtain.event.forced.Event` | `Opened`, `Closed`, `Not` |

### States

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

- `sleepiness.Awake` opens it, unless it is after sunset or the bright sun
  hits the window.
- While the occupant is asleep, darkness and `sun.hit.Sunleft` don't open
  it.
- Both forced states unlock on most events, sleepiness included, once the
  natural state agrees.

---

## Thermostat — Presence

**Type:** `thermostat.presence` (`home.appliance.thermostat.presence.Appliance`)

A thermostat driven by a command and by presence. It starts Keeping: it
holds the keep setpoint, e.g. as a frost guard. `clima.command` chooses
Off, Keeping or On, and On applies only while someone is at home. The
user can force On, Off or Keeping.

### Events

| Event | Tag | Values |
|---|---|---|
| `clima.command` | `home.event.clima.command.Event` | `On`, `Off`, `Keep` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `forced` | `home.appliance.thermostat.presence.event.forced.Event` | `Off`, `On`, `Keep`, `Not` |

### States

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

- On needs both `clima.command.On` and `presence.On`; with the command On
  and nobody at home, it is Keeping.

---

## Sound Player

**Type:** `sound.player` (`home.appliance.sound.player.Appliance`)

A music player that follows the household's sleep. When the occupant
wakes up (`sleepiness.Awake`) it fades in, and when they fall asleep while
it plays, it fades out; `elapsed.On` ends each fade. Each fade plays a
percentage (`volume_scale`) of its own volume, so a fade's steps are
percentages and its full volume is set once per player. The user can
force a playlist at a fixed volume (Forced On), a playlist that follows
the time of day (Forced Circadian Rhythm), or silence (Forced Off, which
also skips the morning's fade in). Forced on while the occupant is sleepy,
it plays at the sleepy volume instead (Sleepy Forced On).

A player can instead **greet** whoever gets up. While `greeting.On` (set
per player and per morning by the configuration), `Awake` doesn't start a
fade in: the player enters Greeting once someone is up (`presence.On`) and
it hasn't played yet (`elapsed.Off`), whichever arrives last. Greeting
plays the regular playlist, from `fade_in.volume` up to `volume`. It has
no end of its own: `greeting.Off`, `forced.Off` or `presence.Off` ends
it.

### Events

| Event | Tag | Values |
|---|---|---|
| `elapsed` | `home.event.elapsed.Event` | `On`, `Off` |
| `greeting` | `home.appliance.sound.player.event.greeting.Event` | `On`, `Off` |
| `presence` | `home.event.presence.Event` | `On`, `Off` |
| `sleepiness` | `home.event.sleepiness.Event` | `Asleep`, `Awake`, `Sleepy` |
| `forced` | `home.appliance.sound.player.event.forced.Event` | `On`, `Off`, `CircadianRhythm`, `Not` |

### States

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

- Off → Fade In on `sleepiness.Awake` only if the fade hasn't run yet
  (`elapsed.Off`) and `greeting.Off`.
- `forced.On` goes to Sleepy Forced On if the occupant is sleepy, to Forced
  On otherwise; `sleepiness.Awake` and `sleepiness.Sleepy` move between the
  two.
- Falling asleep (`sleepiness.Asleep`) while it plays starts a Fade Out if
  someone is at home.
- Unforcing Forced On, Sleepy Forced On or Forced Circadian Rhythm lands in
  Off without replaying the kept events, so an `Awake` kept from the
  morning doesn't restart the fade in. Unforcing Forced Off recomputes the
  natural state: Off, Fade In or Greeting.
- Fade In and Greeting ignore `forced.On` and `forced.CircadianRhythm`,
  because the device echoes its own play as a forced On.

---

## Sensor — Motion

**Type:** `sensor.motion` (`home.appliance.sensor.motion.Appliance`)

Follows a motion detector: Spotted or Missed.

### Events

| Event | Tag | Values |
|---|---|---|
| `motion` | `home.event.motion.Event` | `Spotted`, `Missed` |

### States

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

## Sensor — Alarm

**Type:** `sensor.alarm` (`home.appliance.sensor.alarm.Appliance`)

Follows an alarm zone: Armed when it is armed, Triggered when a sensor
fires while it is armed. When the sensor stops, it goes back to Armed, or
to Unarmed if the alarm was unarmed in the meantime.

### Events

| Event | Tag | Values |
|---|---|---|
| `alarm.armed` | `home.event.alarm.armed.Event` | `On`, `Off` |
| `alarm.triggered` | `home.event.alarm.triggered.Event` | `On`, `Off` |

### States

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

- Arming while a sensor is already firing goes straight to Triggered.

---

## Sensor — Rainmeter

**Type:** `sensor.rainmeter` (`home.appliance.sensor.rainmeter.Appliance`)

Whether it is raining now. The sprinklers react to the same `rain`
event.

### Events

| Event | Tag | Values |
|---|---|---|
| `rain` | `home.event.rain.Event` | `No`, `Mist`, `Gentle`, `Heavy`, `Storm` |

### States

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

## Sensor — Scene

**Type:** `sensor.scene` (`home.appliance.sensor.scene.Appliance`)

Follows a scene: Triggered when it is activated, Untriggered when it is
deactivated.

### Events

| Event | Tag | Values |
|---|---|---|
| `scene` | `home.event.scene.Event` | `Triggered`, `Untriggered` |

### States

<!-- homectl graph type sensor.scene -o mermaid -->
```mermaid
stateDiagram-v2
  state "Untriggered" as s1
  state "Triggered" as s2
  [*] --> s1
  s1 --> s2 : scene.Triggered
  s2 --> s1 : scene.Untriggered
```
