# Schedule reference

Every schedule type: what it delivers, when, and an example. A schedule
delivers its events to the performers of its `for groups` and `for
performers`; its `type` and the type's own fields say when, and which
events. [Wiring](https://automate-home.readthedocs.io/en/latest/concepts/wiring.html)
explains schedules, performers and groups.

This file is generated from the schedule types themselves (`python -m
home.explain.schedules > SCHEDULES.md`): don't edit it by hand, change the
docstring of the type's trigger class instead. Every example is built by
the tests, as the brain builds it.

The events of one delivery reach each performer in the order given here,
and the last one wins: a `protocol.delay` started by a button carrying
`forced.Event.On`, with `notify more events: [forced.Event.Off]`, delivers
`Off` then `On`, and the appliance ends up on.

## Contents

- At given times: [cron](#cron), [date](#date), [interval](#interval), [circadian_rhythm](#circadian_rhythm)
- With the sun: [sun.sunhit](#sunsunhit), [sun.sunleft](#sunsunleft), [sun.sunrise](#sunsunrise), [sun.sunset](#sunsunset), [sun.twilight.astronomical.sunrise](#suntwilightastronomicalsunrise), [sun.twilight.astronomical.sunset](#suntwilightastronomicalsunset), [sun.twilight.civil.sunrise](#suntwilightcivilsunrise), [sun.twilight.civil.sunset](#suntwilightcivilsunset)
- When a device sends a message: [protocol](#protocol), [protocol.delay](#protocoldelay), [protocol.delay.cancellable](#protocoldelaycancellable), [protocol.delay.own_events](#protocoldelayown_events), [protocol.enum](#protocolenum), [protocol.mean.GreaterThan](#protocolmeangreaterthan), [protocol.mean.InBetween](#protocolmeaninbetween), [protocol.mean.LesserThan](#protocolmeanlesserthan), [protocol.multi](#protocolmulti), [protocol.timer](#protocoltimer)
- When an appliance changes state: [state.delay](#statedelay), [state.entering](#stateentering), [state.entering.delay](#stateenteringdelay), [state.entering.delay.duration](#stateenteringdelayduration), [state.entering.delay.enable_events](#stateenteringdelayenable_events), [state.entering.disable_events](#stateenteringdisable_events), [state.entering.enable_events](#stateenteringenable_events), [state.entering.to](#stateenteringto), [state.exiting](#stateexiting), [state.exiting.delay](#stateexitingdelay)
- From a weather forecast: [crawler.osmer_fvg.will_rain.off](#crawlerosmer_fvgwill_rainoff), [crawler.osmer_fvg.will_rain.on](#crawlerosmer_fvgwill_rainon)

---

## cron

`home.scheduler.trigger.cron.Trigger`

Delivers `notify events` at the times it gives, like a line of a crontab:
`year`, `month`, `day`, `week`, `day_of_week`, `hour`,
`minute` and `second`, each optional, with `start_date`, `end_date`
and `timezone`. The fields are those of [APScheduler's CronTrigger](https://apscheduler.readthedocs.io/en/3.x/modules/triggers/cron.html).

```yaml
kind: schedule
name: "wake up on working days"
type: cron
for groups: ["bedroom curtain commands"]
notify events:
  - !home.event.sleepiness.Event.Awake
day_of_week: "mon-fri"
hour: 7
minute: 15
```

---

## date

`home.scheduler.trigger.date.Trigger`

Delivers `notify events` once, at `run_date`: a date, or a date and a
time, with an optional `timezone`.

```yaml
kind: schedule
name: "christmas morning"
type: date
for groups: ["curtain commands"]
notify events:
  - !home.event.sleepiness.Event.Awake
run_date: 2026-12-25 08:00:00
```

---

## interval

`home.scheduler.trigger.interval.Trigger`

Delivers `notify events` over and over, every `weeks`, `days`,
`hours`, `minutes` and `seconds` (each optional, added together),
from `start_date` to `end_date` if given. With no events, it only runs
its performers' commands: a command that always sends, such as a reading
request, polls a device.

```yaml
kind: schedule
name: "read the thermostat"
type: interval
for performers: ["thermostat reading"]
notify events: []
minutes: 5
```

---

## circadian_rhythm

`home.scheduler.trigger.circadian_rhythm.Trigger`

Splits the day, from midnight, into as many equal slots as there are events
in `events_in_a_day`, and at the start of each slot delivers `events`
followed by that slot's event. Twelve events mean one every two hours: a
light's colour temperature can follow the day.

```yaml
kind: schedule
name: "light temperature through the day"
type: circadian_rhythm
for performers: ["bedroom light commands"]
events: []
events_in_a_day:
  - !light.event.circadian_rhythm.temperature.Event { value: 2700 }
  - !light.event.circadian_rhythm.temperature.Event { value: 2700 }
  - !light.event.circadian_rhythm.temperature.Event { value: 3600 }
  - !light.event.circadian_rhythm.temperature.Event { value: 4600 }
  - !light.event.circadian_rhythm.temperature.Event { value: 5600 }
  - !light.event.circadian_rhythm.temperature.Event { value: 6500 }
  - !light.event.circadian_rhythm.temperature.Event { value: 6500 }
  - !light.event.circadian_rhythm.temperature.Event { value: 5600 }
  - !light.event.circadian_rhythm.temperature.Event { value: 4600 }
  - !light.event.circadian_rhythm.temperature.Event { value: 3600 }
  - !light.event.circadian_rhythm.temperature.Event { value: 2700 }
  - !light.event.circadian_rhythm.temperature.Event { value: 2700 }
```

---

## sun.sunhit

`home.scheduler.trigger.sun.sunhit.Trigger`

Delivers `notify more events`, then `sun.hit.Event.Sunhit`, when the
sun enters the part of the sky a window faces: `position` gives its
lowest and highest altitude and its azimuths, in degrees, at the given
`latitude`, `longitude` and `elevation`. Without a light sensor on
the window, it tells when the sun shines in. Pair it with a `sun.sunleft`
for the same position.

```yaml
kind: schedule
name: "sun on the east window"
type: sun.sunhit
for groups: ["east curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
position: !Position
  bottom_altitude: 10
  upper_altitude: 90
  min_azimuth: 45
  max_azimuth: 135
```

---

## sun.sunleft

`home.scheduler.trigger.sun.sunleft.Trigger`

Delivers `notify more events`, then `sun.hit.Event.Sunhit` and
`sun.hit.Event.Sunleft` (the last one wins; the `Sunhit` is a bug,
majamassarini/homino#174), when the sun leaves the part
of the sky given by `position`, as for `sun.sunhit`.

```yaml
kind: schedule
name: "sun off the east window"
type: sun.sunleft
for groups: ["east curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
position: !Position
  bottom_altitude: 10
  upper_altitude: 90
  min_azimuth: 45
  max_azimuth: 135
```

---

## sun.sunrise

`home.scheduler.trigger.sun.sunrise.Trigger`

Delivers `notify more events`, then `sun.phase.Event.Sunrise`, at
sunrise at the given `latitude`, `longitude` and `elevation` (in
metres).

```yaml
kind: schedule
name: "sunrise"
type: sun.sunrise
for groups: ["curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
```

---

## sun.sunset

`home.scheduler.trigger.sun.sunset.Trigger`

Delivers `notify more events`, then `sun.phase.Event.Sunset`, at sunset
at the given `latitude`, `longitude` and `elevation` (in metres).

```yaml
kind: schedule
name: "sunset"
type: sun.sunset
for groups: ["curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
```

---

## sun.twilight.astronomical.sunrise

`home.scheduler.trigger.sun.twilight.astronomical.sunrise.Trigger`

Delivers `notify more events`, then `sun.phase.Event.Sunrise` and
`sun.twilight.astronomical.Event.Sunrise`, when the morning astronomical
twilight starts at the given `latitude`, `longitude` and `elevation`
(in metres). The `sun.phase` event is a bug
(majamassarini/homino#229).

```yaml
kind: schedule
name: "first light"
type: sun.twilight.astronomical.sunrise
for groups: ["curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
```

---

## sun.twilight.astronomical.sunset

`home.scheduler.trigger.sun.twilight.astronomical.sunset.Trigger`

Delivers `notify more events`, then `sun.phase.Event.Sunset` and
`sun.twilight.astronomical.Event.Sunset`, when the evening astronomical
twilight ends at the given `latitude`, `longitude` and `elevation`
(in metres). The `sun.phase` event is a bug
(majamassarini/homino#229).

```yaml
kind: schedule
name: "full night"
type: sun.twilight.astronomical.sunset
for groups: ["curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
```

---

## sun.twilight.civil.sunrise

`home.scheduler.trigger.sun.twilight.civil.sunrise.Trigger`

Delivers `notify more events`, then `sun.phase.Event.Sunrise` and
`sun.twilight.civil.Event.Sunrise`, when the morning civil twilight
starts at the given `latitude`, `longitude` and `elevation` (in
metres). The `sun.phase` event is a bug
(majamassarini/homino#229).

```yaml
kind: schedule
name: "dawn"
type: sun.twilight.civil.sunrise
for groups: ["curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
```

---

## sun.twilight.civil.sunset

`home.scheduler.trigger.sun.twilight.civil.sunset.Trigger`

Delivers `notify more events`, then `sun.phase.Event.Sunset` and
`sun.twilight.civil.Event.Sunset`, when the evening civil twilight ends
at the given `latitude`, `longitude` and `elevation` (in metres). The `sun.phase` event is a bug
(majamassarini/homino#229).

```yaml
kind: schedule
name: "dusk"
type: sun.twilight.civil.sunset
for groups: ["curtain commands"]
notify more events: []
latitude: 45.65
longitude: 13.77
elevation: 280
```

---

## protocol

`home.scheduler.trigger.protocol.Trigger`

Delivers `notify more events`, then the events of the protocol trigger
that fired, every time one of the protocol triggers of `when triggered
performers` (a performer or a group) fires. One device's message reaches
many appliances: here a KNX anemometer's strong wind reaches every curtain.

```yaml
kind: schedule
name: "strong wind to the curtains"
type: protocol
for groups: ["curtain commands"]
notify more events: []
when triggered performers: "strong wind performer"
```

---

## protocol.delay

`home.scheduler.trigger.protocol.delay.Trigger`

Like `protocol`, but delivers `and timeout expires` seconds after the
protocol trigger fires; firing again restarts the timer. It delivers
`notify more events`, then the protocol trigger's events **again**: use
it only when that replay is wanted, as here, where it only postpones a
motion sensor's `courtesy.Event.Off`. When the delayed events undo what
the protocol trigger did, a button's `forced.Event.On` replayed after a
`forced.Event.Off` switches the appliance back on: use
`protocol.delay.own_events`.

```yaml
kind: schedule
name: "courtesy off after 3 minutes"
type: protocol.delay
for groups: ["corridor light commands"]
notify more events: []
when triggered performers: "corridor motion off"
and timeout expires: 180
```

---

## protocol.delay.cancellable

`home.scheduler.trigger.protocol.delay.cancellable.Trigger`

Like `protocol.delay.own_events`, and a protocol trigger of `unless
before triggered performers` cancels the pending timer. A motion sensor
sends *off* when it stops seeing someone and *on* when it sees them again:
the light goes off 10 seconds after *off*, unless *on* comes first.

```yaml
kind: schedule
name: "presence off from the entrance"
type: protocol.delay.cancellable
for groups: ["zone light commands"]
notify events:
  - !home.event.presence.Event.Off
when triggered performers: "entrance motion off"
and timeout expires: 10
unless before triggered performers: "entrance motion on"
```

---

## protocol.delay.own_events

`home.scheduler.trigger.protocol.delay.own_events.Trigger`

Delivers `notify events`, and only those, `and timeout expires` seconds
after one of the protocol triggers of `when triggered performers` fires;
firing again restarts the timer. Use it for a delayed action that changes
what the protocol trigger did, such as switching off, one hour later, a
player a button forced on.

```yaml
kind: schedule
name: "player off after 1 hour"
type: protocol.delay.own_events
for groups: ["player commands"]
notify events:
  - !home.appliance.sound.player.event.forced.Event.Off
when triggered performers: "force on player"
and timeout expires: 3600
```

---

## protocol.enum

`home.scheduler.trigger.protocol.enum.Trigger`

Steps through the values of an event, one per firing of the protocol
triggers of `when triggered performers`: it delivers `notify more
events`, the protocol trigger's events, then the value after (`or:
"next"`) or before (`or: "previous"`) the one it delivered last,
starting from `plus selected event`, going round at the end. Here an
up/down button chooses whose playlist a player plays.

```yaml
kind: schedule
name: "choose the next user"
type: protocol.enum
for performers: ["player commands"]
notify more events: []
plus selected event: !home.event.user.Event.A
or: "next"
when triggered performers: "next user button"
```

---

## protocol.mean.GreaterThan

`home.scheduler.trigger.protocol.mean.GreaterThan`

Keeps the mean of the last `num of samples` values read by the protocol
triggers of `when triggered performers`. While the mean is greater than
`hit value`, it delivers `notify more events` at each new reading, and
every `timeout seconds` even when the sensor is silent. A mean of many
samples keeps a passing cloud or a gust from moving the curtains.

```yaml
kind: schedule
name: "bright sun (slowly changing)"
type: protocol.mean.GreaterThan
for groups: ["curtain commands"]
notify more events:
  - !home.event.sun.brightness.Event.Bright
when triggered performers: "luxmeter"
num of samples: 250
hit value: 40000
timeout seconds: 60
```

---

## protocol.mean.InBetween

`home.scheduler.trigger.protocol.mean.InBetween`

Keeps the mean of the last `num of samples` values read by the protocol
triggers of `when triggered performers`. While the mean is between `min
value` and `max value`, it delivers `notify more events` at each new
reading, and every `timeout seconds` even when the sensor is silent. A
mean of many samples keeps a passing cloud or a gust from moving the
curtains.

```yaml
kind: schedule
name: "dark (slowly changing)"
type: protocol.mean.InBetween
for groups: ["curtain commands"]
notify more events:
  - !home.event.sun.brightness.Event.Dark
when triggered performers: "luxmeter"
num of samples: 250
min value: 10000
max value: 20000
timeout seconds: 60
```

---

## protocol.mean.LesserThan

`home.scheduler.trigger.protocol.mean.LesserThan`

Keeps the mean of the last `num of samples` values read by the protocol
triggers of `when triggered performers`. While the mean is lesser than
`hit value`, it delivers `notify more events` at each new reading, and
every `timeout seconds` even when the sensor is silent. A mean of many
samples keeps a passing cloud or a gust from moving the curtains.

```yaml
kind: schedule
name: "weak wind (slowly changing)"
type: protocol.mean.LesserThan
for groups: ["curtain commands"]
notify more events:
  - !home.event.wind.Event.Weak
when triggered performers: "anemometer"
num of samples: 250
hit value: 1
timeout seconds: 60
```

---

## protocol.multi

`home.scheduler.trigger.protocol.multi.Trigger`

Waits for two conditions, A and B, each set by a protocol trigger and reset
by another, all four named by performers: `when A is triggered by
performer`, `and A is not reset by performer`, `and B is triggered by
performer`, `and B is not reset by performer`. Once both are set, it
delivers the protocol triggers' events and `notify more events`, and
starts over. Each performer must have exactly one protocol trigger.

```yaml
kind: schedule
name: "door open while the alarm is armed"
type: protocol.multi
for groups: ["siren commands"]
notify more events: []
when A is triggered by performer: "alarm armed"
and A is not reset by performer: "alarm disarmed"
and B is triggered by performer: "door opened"
and B is not reset by performer: "door closed"
```

---

## protocol.timer

`home.scheduler.trigger.protocol.timer.Trigger`

When one of the protocol triggers of `when triggered performers` fires,
delivers `notify more events` and the protocol trigger's events at once,
and arms a timer: `wait for seconds` later it delivers `and notify new
events` to `to performers`. The timer can't be reset: every firing arms
another one. Here a scene button closes a curtain and, three seconds later,
ends the scene.

```yaml
kind: schedule
name: "study mood for the curtain"
type: protocol.timer
for groups: ["study curtain commands"]
notify more events:
  - !home.appliance.curtain.event.forced.Event.Closed
when triggered performers: "study mood button"
wait for seconds: 3
and notify new events:
  - !home.event.scene.Event.Untriggered
to performers: "study mood button"
```

---

## state.delay

`home.scheduler.trigger.state.delay.Trigger`

Delivers `notify events` `and timeout expires` seconds after an event
leaves the appliance in the state `when appliance is`, unchanged. Each
such event restarts the timer; leaving the state cancels it.

```yaml
kind: schedule
name: "unforce after an hour on"
type: state.delay
for performers: ["cellar light commands"]
notify events:
  - !home.appliance.light.event.forced.Event.Not
when appliance is: "Forced On"
and timeout expires: 3600
```

---

## state.entering

`home.scheduler.trigger.state.entering.Trigger`

Delivers `notify events` when the appliance it reaches enters the state
`when appliance state became`. Here a player starts fading in at the
lowest volume.

```yaml
kind: schedule
name: "fade in from volume 1"
type: state.entering
for performers: ["bathroom player fade"]
notify events:
  - !sound.player.event.fade_in.volume.Event { value: 1 }
when appliance state became: "Fade In"
```

---

## state.entering.delay

`home.scheduler.trigger.state.entering.delay.Trigger`

Delivers `notify events` `and timeout expires` seconds after the
appliance enters the state `when appliance state became`. Entering it
again restarts the timer; leaving it cancels the timer, so nothing is
delivered: a volume step of a fade in doesn't happen once the player has
been forced off.

```yaml
kind: schedule
name: "fade in to volume 5"
type: state.entering.delay
for performers: ["bathroom player fade"]
notify events:
  - !sound.player.event.fade_in.volume.Event { value: 5 }
when appliance state became: "Fade In"
and timeout expires: 10
```

---

## state.entering.delay.duration

`home.scheduler.trigger.state.entering.delay.duration.Trigger`

Like `state.entering.delay`, with the timeout read from the state's own
`duration` when the appliance enters `when appliance state became (and
appliance state duration elapsed)`: a sprinkler runs as long as its
configuration says.

```yaml
kind: schedule
name: "sprinkler done"
type: state.entering.delay.duration
for performers: ["sprinkler commands"]
notify events:
  - !home.event.enable.Event.Off
when appliance state became (and appliance state duration elapsed): "On"
```

---

## state.entering.delay.enable_events

`home.scheduler.trigger.state.entering.delay.enable_events.Trigger`

Enables `enable events` on the appliance `and timeout expires` seconds
after it enters the state `when appliance state became`: the second half
of an echo filter (see `state.entering.disable_events`). Unlike the other
delayed state triggers, leaving the state doesn't cancel the timer, or the
events would stay disabled for good.

```yaml
kind: schedule
name: "accept stops again after fading in"
type: state.entering.delay.enable_events
for performers: ["bathroom player triggers"]
enable events:
  - !home.appliance.sound.player.event.forced.Event.Off
when appliance state became: "Fade In"
and timeout expires: 8
```

---

## state.entering.disable_events

`home.scheduler.trigger.state.entering.disable_events.Trigger`

Disables `disable events` on the appliance when it enters the state
`when appliance state became`: the appliance ignores them until they are
enabled again, usually by a `state.entering.delay.enable_events`.

Together they filter echoes. When a Sonos player is told to play, it
answers with a *stop* that arrives as `forced.Event.Off` and would take
the player straight back out of the state it has just entered. Disabling
`forced.Event.Off` on entering the state, and enabling it 8 seconds
later, ignores the echo and still lets a real *stop* through afterwards.

```yaml
kind: schedule
name: "ignore the stop echo on fading in"
type: state.entering.disable_events
for performers: ["bathroom player triggers"]
disable events:
  - !home.appliance.sound.player.event.forced.Event.Off
when appliance state became: "Fade In"
```

---

## state.entering.enable_events

`home.scheduler.trigger.state.entering.enable_events.Trigger`

Meant to enable `enable events` on the appliance as soon as it enters
the state `when appliance state became`; today it **notifies** them
instead (majamassarini/homino#174). To lift an echo filter, use
`state.entering.delay.enable_events`, which enables them.

```yaml
kind: schedule
name: "accept stops again when off"
type: state.entering.enable_events
for performers: ["bathroom player triggers"]
enable events:
  - !home.appliance.sound.player.event.forced.Event.Off
when appliance state became: "Off"
```

---

## state.entering.to

`home.scheduler.trigger.state.entering.to.Trigger`

Delivers `and notify new events` to `to performers` when the
appliance of the performers it is scheduled for enters the state
`when appliance state became`. Those performers' own appliance gets
nothing: it is only watched. Here a scene switches a light on, whether
its button or the web UI triggered it.

```yaml
kind: schedule
name: "watch tv switches the lamp on"
type: state.entering.to
for performers: ["watch tv button"]
when appliance state became: "Triggered"
and notify new events:
  - !home.appliance.light.event.forced.Event.On
to performers: "lamp commands"
```

---

## state.exiting

`home.scheduler.trigger.state.exiting.Trigger`

Delivers `notify events` when the appliance it reaches leaves the state
`when appliance state is no more`. Here a player that stops greeting, for
whatever reason, records that the greeting is over.

```yaml
kind: schedule
name: "greeting over"
type: state.exiting
for groups: ["greeting players"]
notify events:
  - !home.event.elapsed.Event.On
when appliance state is no more: "Greeting"
```

---

## state.exiting.delay

`home.scheduler.trigger.state.exiting.delay.Trigger`

Delivers `notify events` `and timeout expires` seconds after the
appliance leaves the state `when appliance state is no more`. Leaving it
again restarts the timer; entering it again cancels the timer. Here a
player forced on goes back to its usual volume a minute after it stops
playing.

```yaml
kind: schedule
name: "usual volume after the party"
type: state.exiting.delay
for performers: ["lounge player commands"]
notify events:
  - !sound.player.event.volume.Event { value: 10 }
when appliance state is no more: "Forced On"
and timeout expires: 60
```

---

## crawler.osmer_fvg.will_rain.off

`home.scheduler.trigger.crawler.osmer_fvg.will_rain.off.Trigger`

Every day at 14:00, reads the weather forecast of [OSMER FVG](https://www.meteo.fvg.it) at `url` for `zone` (from 1, the whole
region, to 14) and, when the probability of rain is no more than
`probability` per cent, delivers `notify more events`, then
`rain.forecast.Event.Off`. A sprinkler can skip a day that rain will
water anyway.

```yaml
kind: schedule
name: "rain not expected"
type: crawler.osmer_fvg.will_rain.off
for performers: ["sprinkler commands"]
notify more events: []
url: "https://dev.meteo.fvg.it/xml/previsioni/"
zone: 7
probability: 60
```

---

## crawler.osmer_fvg.will_rain.on

`home.scheduler.trigger.crawler.osmer_fvg.will_rain.on.Trigger`

Every day at 14:00, reads the weather forecast of [OSMER FVG](https://www.meteo.fvg.it) at `url` for `zone` (from 1, the whole
region, to 14) and, when the probability of rain is more than
`probability` per cent, delivers `notify more events`, then
`rain.forecast.Event.On`. A sprinkler can skip a day that rain will water
anyway.

```yaml
kind: schedule
name: "rain tomorrow"
type: crawler.osmer_fvg.will_rain.on
for performers: ["sprinkler commands"]
notify more events: []
url: "https://dev.meteo.fvg.it/xml/previsioni/"
zone: 7
probability: 60
```
