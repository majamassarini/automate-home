# Automate home

[![Tests](https://github.com/majamassarini/automate-home/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/majamassarini/automate-home/actions/workflows/test.yml)
[![codecov](https://codecov.io/gh/majamassarini/automate-home/branch/main/graph/badge.svg)](https://codecov.io/gh/majamassarini/automate-home)
[![Documentation Status](https://readthedocs.org/projects/automate-home/badge/?version=latest)](https://automate-home.readthedocs.io/en/latest/?badge=latest)

![](icon_128x128.png)


Yet another home automation (iot) project because a **smart light is more than just on or off**.

<!-- why-start -->
## Why automate-home
<!-- why-title-end -->

automate-home has one goal: **automations**. It started for a simple
reason: everyone who lives in an automated home should understand what it
does, not only the person who wrote the logic. When a curtain went up,
nobody could say why. Was it the wind? Was the light getting low? Had
someone moved it by hand? The answer was buried in rules and logs.
automate-home makes it easy to find.

### Who it is for

- People who build automations for others, first of all. They get many
  ways to show the people living in the home how the logic works: named
  states, the Why page, what can happen next. So those people can easily
  ask for the changes they want, and when something doesn't work, finding
  out why is much easier.
- Everyone who lives in an automated home, not only the person who set it
  up: to understand why the home did something, what it will do next, and
  to override it with a button.
- Anyone who wants to share an automation, or find one and adapt it,
  without untangling it from someone else's wiring.
- Contributors: a state, a type or a trigger written once serves every
  home.

### A home everyone can understand and control

Each appliance is a state machine with **named states**, and these states
tell more than the device can. A curtain motor only knows up and down; the
curtain appliance is Opened, Closed, Forced Opened or Forced Closed. The
name of the state already explains a lot: Forced Closed means someone
closed the curtain by hand, and the automation is leaving it alone.

What an appliance does next depends on its state and on everything it knows
at that moment. From Opened, the curtain goes to Closed when the bright sun
hits the window, but only if the wind is weak, and to Forced Closed when
someone presses its button. Because a manual choice is a state of its own,
the system knows when people disagree with the automation, and respects
their choice.

Every event is recorded: where it came from, what it did to the appliance
(it changed the state, stored a value, or was ignored or disabled), and
what caused it, across appliances and timers. The web UI, built
automatically from the appliances' state machines, turns these records
into answers (see [What you get for free](#what-you-get-for-free)).

**Example.** The outdoor curtain went up. Its Why page shows the event that
moved it from Closed to Opened: `wind.Strong`, sent by the wind sensor,
and not the light getting low. Its appliance page shows what would close
it again: weak wind, while the bright sun hits the window.

### A place to share and find automations

In automate-home an automation is an **appliance type**: one class with its
states, its transitions and the events it reacts to, in one place, with
nothing that depends on one house. Each type comes with:

- **behave scenarios** that describe, in plain tables, how it reacts to
  each event in each state, and test it;
- a **state diagram**, generated from its contract when the documentation
  is built, so it can't drift from the code;
- a **contract** that every home locks: when the type changes,
  `homectl contract check` tells each home what changed for its wiring.

This is what makes a type easy to share. To find the right one, look at
its states and its diagram; to understand exactly what it does, read its
scenarios; to use it, wire it to your devices.

Appliances are not the only thing that is easy to understand and share.
Protocol triggers, which turn the messages from the devices into events for
the appliances, are powerful, tested pieces of code. They aren't tied to
any protocol or device, so they are simple to reuse. They react to
patterns in a stream of protocol messages, and send the result straight to
the appliance, or later:

- `protocol.mean.GreaterThan`, `LesserThan`, `InBetween`: the mean of
  a sensor's readings crossing a threshold, so one noisy reading doesn't
  flip a curtain back and forth;
- `protocol.multi.Trigger`: several triggers combined with positive and
  negative logic, for example four zone sensors into one "the zone is
  occupied, or empty" event;
- `protocol.enum.Trigger`: a button stepping through a list of events;
- `protocol.timer.Trigger`: a follow-up event a few seconds later, for
  example a scene that undoes itself;
- `protocol.delay.Trigger` and its variants: the events sent after a
  delay, which restarts if the message comes again, or is cancelled by
  another message, for example a speaker switched off an hour after its
  button was pressed.

That is why contributing pays off: a new state, type or trigger, written
and tested once, is there for every home, ready to reuse.

### Easy to read and to check, for people and for AI

Writing an appliance type is harder than writing an automation in a UI.
But every type is written the same way: Python classes for its states,
events and transitions, with their scenarios next to them, in one
repository. Read one type, and you know how they are all built.

This makes the code easy for an AI assistant too: it can explain a
behaviour, and help write a new state or type. And its work can be
checked: the scenarios test the type, `homectl validate` and
`homectl contract check` test the wiring, before anything reaches the
house. Some behaviours are subtle; the tests are what make them safe to
change.

### Customising on the fly

A behaviour written by someone else rarely fits every day of every home.
automate-home gives two ways to bend it, without touching the
configuration. Both come for free: they are built into the appliance
types, so wiring an appliance is all it takes to have them.

**Forcing, from the house itself.** Every appliance that drives a device
(lights, sockets, curtains, speakers, sprinklers, thermostats) has forced
states, and you reach them by simply using the house: a wall button, a
switch, the device's own app. Pressing stop on a speaker, or in its app,
moves it to Forced Off; a curtain's switch moves it to Forced Opened or
Forced Closed. Sensors and schedules leave it there, unless its type says
otherwise. No web page to open, no special gesture: people just do what
they always did, and the automation steps aside. This is one of the biggest
benefits of automate-home.

**Example.** Someone switches the hall light on from the wall button,
because they are coming back in a minute. The light goes to Forced On, and
stays on while the presence sensor sees people come and go. The web UI can
force an appliance too, but nobody has to use it.

**Disabling an event, from the web UI.** Any event any appliance reacts to
can be disabled, and enabled again, from its page in the web UI. A disabled
event still arrives and is recorded, but the appliance ignores it. The
appliance keeps the last value it had, and that value can be set from the
web UI too.

**Example: holidays.** The bedroom blackout curtains open when the
occupant wakes up (`sleepiness.Awake`), sent by the wake-up schedules.
On holiday, disable `sleepiness.Awake` on those curtains: they stay
closed in the morning until someone opens them. The schedules don't
change, and after the holidays the event is enabled again.

**Example: overriding a safety rule.** Imagine a curtain type written to be
safe: strong wind opens it even when someone forced it closed. One day you
know better. On its page, set the wind to `wind.Weak` and disable the wind
event: the curtain behaves as if the wind were calm, and your choice holds
until you enable the event again. The type's logic didn't change; you
chose which of its inputs to trust.

### The wiring stays yours

A home has two parts: the **behaviour**, what an appliance does and when,
and the **wiring**, which device does what, with which commands. The
behaviour can be shared; the wiring is hard to make common. It depends on
what the devices can do, and even two versions of the same device can
differ. It also depends on taste: one home sends a shuffle command when a
speaker starts its circadian rhythm, and not when it wakes someone up;
another has speakers that can't shuffle at all.

automate-home keeps the two apart. The behaviour lives in the appliance
types, shared by every home. The wiring is each home's own YAML, in git,
for example one file per appliance. Changing the wiring never changes a
type, and the same type fits homes with very different devices.

You could even wire only part of what a device can do. Take an indoor
blackout curtain in front of a window that opens inwards: if it came down
while the window was open, it would hit the open sash, and could damage
the curtain, its motor or the window. Without a sensor that says whether
the window is open, closing it automatically wouldn't be safe. So you
could wire only the **up** command to the motor: the automation would open
the curtain, and closing it would be left to a person. When the curtain
should close, its state would become Closed, and someone would close it by
hand. The wall switch would still report both up and down, and nothing in
the type would have to change.

Since the wiring is yours, so are its mistakes, and `homectl` catches
them before they reach the house. It writes and changes the wiring without
editing YAML by hand, and checks it against the types: an event sent to an
appliance whose type ignores it, a value sent in a state that takes it
from another event, a schedule waiting for a state the appliance doesn't
have. `homectl describe appliance NAME` shows, for each state, the
events it reacts to, who sends them, and those that nothing sends.

### Devices that build one behaviour together

An appliance only knows **what** it should be: "the light should be on",
"the curtain should be opened". Its [performers](https://automate-home.readthedocs.io/en/latest/concepts/performer.html)
turn that into protocol commands, and protocol messages back into events.
So one appliance can be built from several devices, even on different
protocols, each doing the part it can do, and the user sees **one**
appliance with one state.

**Example: one light, two protocols.** A LIFX bulb is powered by a KNX
switch actuator. KNX switches it on and off, from the wall switch or from
the automation; LIFX sets its brightness and colour through the day,
following the circadian rhythm. It is one `light.indoor.hue` appliance,
with one state.

### What you get for free

Add an appliance to the configuration, and all of this comes with it, with
nothing more to set up:

- **Why:** the chain of causes behind a change, and everything the change
  caused in turn;
- **the appliance page:** what can happen next from the current state, who
  sends each event and when it's due, and which events nothing sends; the
  history of the events that led to the current state; its **Inputs** and
  **Outputs**, every protocol trigger and command with their addresses,
  straight from the configuration that drives it;
- **What's next:** the timers armed and the scheduled runs, live;
- **metrics:** each appliance's state is exported to Prometheus by name,
  ready for a Grafana board that shows every appliance of a type, and the
  time each spent in each state;
- **forcing and disabling events** (see [Customising on the fly](#customising-on-the-fly)).

The pages come from the web UI, [automate-ws](https://github.com/majamassarini/automate-ws), and the metrics from
[automate-prometheus-exporter](https://github.com/majamassarini/automate-prometheus-exporter). There is
nothing to design per appliance, and once you have learnt to read one page,
you can read them all: every behaviour is shown the same way.

### automate-home and Home Assistant

A natural question is: *why not just do all of this in Home Assistant?*

You don't have to choose. Home Assistant is a gateway and an interface over
many protocols and devices, with apps, dashboards and voice; automate-home
is built for automations only. With the [Home Assistant plugin](https://github.com/majamassarini/automate-home-assistant-plugin), Home
Assistant keeps talking to the devices, and automate-home runs the
behaviour on top of them. What changes is where the logic lives, and that
changes a lot.

In Home Assistant, the logic of a curtain is spread over several
automations, each with its own triggers, conditions and actions.
[Traces](https://www.home-assistant.io/docs/automation/troubleshooting/)
show each run in detail, and the activity log names the automation that
moved the curtain; but to know why the curtain is where it is, and what
would move it next, you read each automation and work out how they
interact. Handed to automate-home, the same curtain becomes one appliance
with named states: its Why page answers the first question, and its page
the second, for anyone in the house.

Bending the logic for a while gets easier too. In Home Assistant, keeping
the curtains closed during the holidays means editing the automations,
switching them off, or having planned for it with a helper (an
`input_boolean`) that every automation checks, and a manual override
needs the same kind of planning. In automate-home the switch on the wall
already forces the curtain, and an event can be disabled from the web UI,
without touching the configuration.

The same goes for sharing. A Home Assistant
[blueprint](https://www.home-assistant.io/docs/blueprint/) is "a script,
automation, or template entity configuration where some parts have been
left blank": its behaviour and its wiring come together. A device that
lacks a service the blueprint calls, or offers one worth using, means
editing a copy, and the copy no longer follows the original. Helpers such
as [Statistics](https://www.home-assistant.io/integrations/statistics/),
[Threshold](https://www.home-assistant.io/integrations/threshold/) and
[Group](https://www.home-assistant.io/integrations/group/) cover part of
what protocol triggers do, but each is a separate entity that every
automation has to connect. In automate-home the behaviour is shared in a
type, tested by its scenarios, and the wiring stays yours. Logic written
one way, in one place, is also what an AI assistant follows best, and its
changes can be checked before they reach the house.

Several devices behind one behaviour follow the same pattern. In Home
Assistant the unit is the entity, usually one per device: a
[light group](https://www.home-assistant.io/integrations/group/)
controls several lights as a whole, but splitting a job across devices,
power from one and colour from another, is up to the automations, and a
dashboard showing it is designed by hand, card by card. In automate-home
it is one appliance with one state, and its page and its history come with
it.

Keep Home Assistant for what it does best, the devices, and let
automate-home handle the logic: your home becomes easier to understand, to
change and to share, for everyone who lives in it.
<!-- why-end -->

## Documentation

For a deep dive into this project see the [documentation](https://automate-home.readthedocs.io/en/latest/?badge=latest).

For a minute guide to this project see the [landing page](https://majamassarini.github.io/automate-home).

For understanding how state machines process events and why some transitions may not work as expected, see [State Machine Event Processing](STATE_MACHINE_EVENT_PROCESSING.md).

For a detailed description of the runtime event loop and how protocol events, scheduler timers, and Redis broadcasts are routed through the appliance state machines, see [The Process Module](PROCESS.md).

## Installation

Install the Python packages with pip:

```shell
pip install automate-ws automate-graphite-feeder  # graphite_feeder is optional, for event graphs in the UI

python -m home --configuration-file configuration.ini             # the automation engine
python -m ws --configuration-file configuration.ini               # the web UI
python -m graphite_feeder --configuration-file configuration.ini  # optional: feeds event graphs to the UI
```

Each process reads the same `configuration.ini`; its `[project] project_dir` points at
the directory holding your YAML *Appliances*, *Performers* and *Scheduler Triggers*.
[`home/example.ini`](home/example.ini) is a good starting template — see the
[documentation](https://automate-home.readthedocs.io/en/latest/?badge=latest) for the
full configuration file layout.

## homectl

`homectl` reads a configuration without running it, and lists the appliance
types and events automate-home defines. Every value points to the file and
line it comes from.

```shell
homectl --config my-home get appliances
```

```
source: my-home (revision bc860677b149)
NAME         TYPE          COLLECTION     SOURCE
Sonos Bagno  sound.player  Sound Players  appliances.yaml:1
luce bagno   light         Lights         appliances.yaml:5
```

### Around one appliance

```shell
homectl get appliance "luce bagno" -o yaml          # one appliance, tags as written
homectl get performers --appliance "Sonos Bagno"    # its performers: triggers and commands
homectl get groups --appliance "Sonos Bagno"        # the groups its performers join
homectl get schedules --appliance "Sonos Bagno"     # the schedules that reach it
homectl get performers --appliance "Sonos Bagno" -o yaml   # the full wiring, with source:line
```

### What an appliance does with what it is sent

```shell
homectl describe appliance "Sonos Bagno"            # state by state: what changes it, who sends it
homectl describe appliance "Sonos Bagno" -o yaml    # the same, as data
homectl get appliance "Sonos Bagno" --related -o yaml   # it and everything around it, one YAML stream
homectl get appliance "Sonos Bagno" --related -o names  # just their kinds and names
```

```
States (initial Off):
  Off  is_on: false  is_fading: false  is_circadian_rhythm: false
    reacts to: home.event.sleepiness.Event, home.event.presence.Event, …
    nothing here sends: home.event.presence.Event, …
    home.event.sleepiness.Event.Awake -> Fade In
      sonos/wakeup.yaml:1  schedule 'wake up' (cron, through 'sound players commands for wakeup bath')
    volume: sound.player.event.volume.Event
      sonos/wakeup.yaml:15  schedule 'evening volume' (cron, through 'sonos commands bath')
  ...
  Sleepy Forced On  is_on: true  is_fading: false  is_circadian_rhythm: false
    volume: sound.player.event.sleepy_volume.Event
      nothing here sets it: its default
```

For each state: the event types it reacts to, and those nothing in the
configuration sends; the events that change it, where they lead and who
sends them; the event that sets each property (a volume, a brightness…) in that
state, and who sends it; then the events sent that its type ignores.

### Who sends which event to whom

```shell
homectl events forced.On                         # every sender and receiver of an event
homectl events --appliance "Sonos Bagno"         # what it receives, what it starts, its commands
homectl events volume -o yaml                    # the same, as data
homectl graph appliance "Sonos Bagno" -o mermaid # as a graph: text, mermaid or dot
```

`events` builds the home as the brain does, without running it, so it shows
what each schedule really delivers and in which order (a `protocol.Trigger`
adds its protocol trigger's events). A `!` marks a delivery the appliance
ignores and a property event sent in a state that takes the property from
another event. It needs the plugins of the configuration installed; secrets
are placeholders.

### Describing the rest

```shell
homectl describe performer "sonos commands bath"    # triggers, commands, what it receives, what it starts
homectl describe group "sound players commands for wakeup bath"  # its performers and what they receive
homectl describe schedule "wake up"                 # what it sends, which appliances it reaches, who starts it
homectl describe type light.presence                # states, the events each reacts to, changes, properties
homectl describe event home.event.presence.Event    # what every appliance type does with it
```

An event a schedule sends that the type of an appliance it reaches
ignores is marked, e.g. `ignored by light.indoor.dimmerable: luce cucina`.

### Checking the configuration

```shell
homectl validate [--strict]                         # what is wrong: file:line: level: message
homectl lint --duplication [--appliance NAME]       # where the wiring repeats itself
homectl contract check                              # does the wiring fit the installed automate-home
homectl contract accept --all                       # after review, update contracts.lock.yaml
```

`validate` exits with 1 on an error (with `--strict`, on a warning too), so
it can block CI. `lint` is a report and always exits with 0. `contract
check` exits with 1 when an appliance's contract changed since it was
accepted: after upgrading automate-home, fix the wiring it reports, then
`contract accept`.

### What the brain runs

```shell
homectl --ini configuration.ini status                  # the source's revision, and the one each node runs
homectl --ini configuration.ini diff [--names]          # from live to the source, resource by resource
homectl --ini configuration.ini get appliances --live   # what the brain runs, from Redis
homectl --ini configuration.ini describe appliance "Sonos Bagno" --live
```

The brain publishes the configuration it loaded in Redis at its start;
the `configuration.ini` gives Redis's address, which answers only on the
home network. The source is the configuration directory homectl reads, as
for every other command: homectl can't tell whether it is a working tree or
the files on the host. `diff` exits with 1 when live and the source differ.

### Changing the configuration

```shell
homectl get schedule "wake up" -o yaml > wake-up.yaml   # take a resource, edit it
homectl apply -f wake-up.yaml --dry-run                 # what would change, as a diff per file
homectl apply -f wake-up.yaml                           # write it
homectl apply -f new.yaml --into shared/luci.yaml       # new resources into a file of your choice
homectl apply -f -                                      # the resources from the standard input
homectl edit appliance "Sonos Bagno"                    # the appliance and what's around it, in $EDITOR
homectl delete schedule "wake up"                       # delete a resource nothing refers to
homectl delete appliance "Sonos Bagno" --cascade        # and what needs it; lists it and asks first
```

### Building around an appliance

```shell
homectl create appliance "luce cucina" --type light --collection Lights
homectl add performer "luce cucina" "comando luce cucina"      # remove performer to delete it
homectl create group "luci" [--description D]
homectl join "comando luce cucina" "luci"                      # leave: the performer's in groups
homectl create schedule "sera" --type cron --group "luci" --set "hour=20"
homectl publish|unpublish "sera" "luci"                        # the schedule's for groups
homectl target|untarget "sera" "comando luce cucina"           # the schedule's for performers
homectl explain knx_plugin.trigger.dpt_switch.On               # its fields; explain knx_plugin lists them all
homectl add trigger "pulsante luce cucina" --message knx_plugin.trigger.dpt_switch.On \
    --address knx.luce_cucina --event forced.Event.On
homectl add command "comando luce cucina" --message knx_plugin.command.dpt_switch.OnOff --address knx.luce_cucina
homectl remove trigger "pulsante luce cucina" --event forced.Event.On
```

Each adds one resource, one name to a list, or one protocol trigger or
command, where `apply` would write it, and lands the same way: checked
first, `--dry-run` to see the diff. A warning the change adds is shown.
On a terminal they ask for what is missing (`homectl add trigger "pulsante
luce cucina"` offers the plugins' triggers, the addresses and the events the
appliance accepts); in a script they fail and name the missing option.

`apply` creates or updates resources by kind and name, and writes only what
changed: a resource that exists is rewritten where it is, field by field,
so the other fields and their comments stay as they are. A new resource
goes next to what it is for (a performer in its appliance's file, a
schedule in its performer's or group's), or to `--into`. Nothing is written
if the change adds an error that `validate` would report, and `apply` never
runs git: review the diff and commit it yourself.

`edit` opens what `get appliance NAME --related -o yaml` shows and writes
back what changed, as `apply` does. `delete` refuses a resource something
refers to; with `--cascade` it also deletes what needs it, takes its name
out of the lists naming it, and deletes the schedules and groups left
empty. Both check and land their changes as `apply` does.

### Filtering

```shell
homectl get appliances --type light                 # a type and its subtypes
homectl get appliances --collection Lights          # one collection of the web UI
homectl get schedules --collection Lights -o yaml   # the schedules sending to a collection
homectl get schedules --type protocol               # protocol.Trigger, protocol.delay…
homectl get performers --collection "Sound Players"
```

### Types and events

These come from the installed automate-home and need no configuration.

```shell
homectl get types                                   # every appliance type, with its summary
homectl get types --type light                      # the light types
homectl get type sound.player -o yaml               # its states, events and transitions
homectl graph type sound.player -o mermaid          # its states as a diagram, as in APPLIANCES.md
homectl get events                                  # every event, with its values
homectl get event sound.player.event.volume.Event   # a valued event: int, float or str
homectl get events -o names | grep volume           # the tag to write in a configuration
```

Event names are the YAML tags, as you write them in a configuration
(`!home.appliance.light.event.forced.Event.On`, `!sound.player.event.volume.Event`).

### Scripting

```shell
homectl get appliances -o names                     # one name per line
homectl get appliances --type light -o names | wc -l
homectl get performers --appliance "Sonos Bagno" -o json | jq '.[].name'
homectl get type light.presence -o json | jq '.[0].transitions[]'
```

With `-o json` and `-o names` the `source:` line goes to the standard error,
so the standard output can be piped. An unknown kind, a missing resource or
a filter a kind doesn't support exit with status 1.

### Options

Kinds are `appliances`, `performers`, `groups`, `schedules`, `types` and
`events` (singular or plural); `-o` is `table` (the default), `yaml`, `json`
or `names`, and `-o json` is always a list. The configuration directory is
`--config` (before or after the command), else
`$HOMECTL_CONFIG`, else the `project_dir` of `configuration.ini` (`--ini`, or
the one in the current directory), else the current directory. Every output
starts with what it reads, e.g. `source: my-home (revision bc860677b149)`;
when the configuration has problems (a performer for an appliance that
doesn't exist, a group nobody declares…), a warning on the standard error
says how many, and the first one. See the
[homectl documentation](https://automate-home.readthedocs.io/en/latest/homectl.html)
for more.

## Contributing

Pull requests are welcome! Read [CONTRIBUTING.md](CONTRIBUTING.md) first:
contributors accept the [Contributor License Agreement](CLA.md) once, by
ticking a box in their first pull request.

## License

automate-home is free software, licensed under the GNU Affero General Public
License v3 (`AGPL-3.0-only`, see [COPYING](COPYING)). If you run a modified
version for other people, for example as a service, you must offer them its
source code.

It is also available under a **commercial license**, for those who can't
meet the AGPL's terms: contact the maintainer, Maja Massarini, through a
GitHub issue.

The project follows the [REUSE](https://reuse.software) specification: every
source file starts with

```python
# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices
```

where the year is the one the file was created in. `REUSE.toml` covers the
files that can't carry a header (images, generated docs). `reuse lint`, and a
check that new files carry the year they were added, run in pre-commit and CI.
