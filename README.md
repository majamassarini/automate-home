# Automate home

[![Tests](https://github.com/majamassarini/automate-home/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/majamassarini/automate-home/actions/workflows/test.yml)
[![codecov](https://codecov.io/gh/majamassarini/automate-home/branch/main/graph/badge.svg)](https://codecov.io/gh/majamassarini/automate-home)
[![Documentation Status](https://readthedocs.org/projects/automate-home/badge/?version=latest)](https://automate-home.readthedocs.io/en/latest/?badge=latest)

![](icon_128x128.png)


Yet another home automation (iot) project because a **smart light is more than just on or off**.

## Overview

Home automation projects generally aim at one (or both) of two goals:

1. let a user interact with their home devices through many interfaces, locally or remotely;
2. let devices interact with each other and let the system change their state on its own.

Most home automation projects nail the first goal. This project focuses on the second one: **automation**.

The key difference is in how an *Appliance* — a light, a curtain, a sound player, anything with a state — is modelled.

Other projects model a device as a deterministic state machine: a light with on/off physical states has just two model states, on and off.

This project models it as a [non-deterministic state machine](https://en.wikipedia.org/wiki/Nondeterministic_finite_automaton): the same on/off light can have **more model states than physical states** — for example an *alarmed* state in which it blinks, layered on top of its physical on/off.

### Behaviour-driven development

Automations are the building blocks of a smart home system, but they are notoriously hard to build, debug and share. Grouping all of an *Appliance*'s logic into one state machine **simplifies both debugging and reuse**.

Every *Appliance* state and transition is covered by [BDD](https://en.wikipedia.org/wiki/Behavior-driven_development) style tests — see [an example](https://automate-home.readthedocs.io/en/latest/features/features.light_presence.feature-file.html) — which make it easy to understand exactly how an *Appliance* behaves in every state, and **shareable** as a behavioural model rather than just a pile of YAML.

## automate-home vs Home Assistant

A natural question is: *why not just do all of this in Home Assistant?*

Home Assistant is unmatched as a **device gateway** — discovering and talking to an
enormous range of hardware, with a polished UI, mobile app, dashboards and voice
integration that this project would never match. That's exactly why an
[automate-home-assistant-plugin](https://github.com/majamassarini/automate-home-assistant-plugin)
exists: let Home Assistant be the gateway to the device world, and let *Appliances* be
the **behaviour** on top of it. This project ships its own native plugins for
[KNX](https://github.com/majamassarini/automate-knx-plugin),
[Lifx](https://github.com/majamassarini/automate-lifx-plugin) and
[Sonos](https://github.com/majamassarini/automate-sonos-plugin) — the protocols it talks
to most directly — and relies on the Home Assistant plugin for everything else.

Where automate-home shines is modelling **genuinely stateful appliance behaviour** —
reacting to several independent event sources (presence, sleepiness, timers, user-forced
commands, device echoes) and combining them into a small number of explicit, named
states. A few things make that tractable here:

- **Reuse through real class hierarchies.** An *Appliance* type is written **once** —
  its states, transitions and guards — and every physical instance reuses that same,
  already-debugged logic; only the wiring to the physical device changes. In plain Home
  Assistant that behaviour ends up copy-pasted per device in YAML, or hand-rolled into a
  templated blueprint, mixing behaviour and wiring back together.

- **BDD tests as a regression net.** Every *Appliance* state and transition is covered
  by BDD style tests — hundreds of scenarios that pin down exactly how it reacts to every
  event in every state, the kind of timing- and ordering-sensitive coverage that's nearly
  impossible to get from poking a real device and watching what happens.

- **A richer vocabulary for reacting to raw bus data.** *Protocol Triggers* are a
  first-class, YAML-wireable concept here: you react not just to a single message on the
  bus, but to *patterns* in a stream of them. For example:

    - `protocol.mean.GreaterThan` / `LesserThan` / `InBetween` — average a sensor's
      readings over a rolling window and fire only once the *mean* crosses a threshold
      (e.g. wind speed or outdoor light level as "strong"/"weak"/"in between"), so a
      single noisy reading doesn't flip an appliance back and forth;
    - `protocol.multi.Trigger` — combine several independent triggers with
      positive/negative logic, e.g. turning separate zone sensors into a single "this
      zone just became occupied/empty" event;
    - `protocol.enum.Trigger` — step through a small enum of events each time a message
      arrives, e.g. a wall button cycling through "next/previous user";
    - `protocol.timer.Trigger` — fire a follow-up event some seconds after the original
      one, e.g. a scene that, once triggered, schedules itself to be undone later.

  In a pure Home Assistant setup this kind of stream-level reasoning is
  integration-internal Python that users don't get to wire themselves; here it's an open,
  composable layer you can build new appliance behaviour on without writing a plugin.

- **One Appliance, several cooperating protocols, one coherent state.** An *Appliance*
  only knows *what* it should be (e.g. "the light should be on"); the *Performer* layer
  maps that to actual protocol commands and reads protocol feedback back. So a single
  *Appliance* can be wired to devices speaking entirely different protocols — say a bulb
  on one wireless protocol switched by a wall unit on a wired bus — and the end user still
  sees and interacts with **one** light, with one well-defined state. In a pure Home
  Assistant setup the unit of modelling is the *entity*, normally one per
  device/integration; presenting such a pair as a single coherent thing means
  hand-building a group or templated entity (with its own scripts to reconcile both
  devices' states) plus an automation to keep them in sync — the same
  assemble-it-yourself-and-hope-it-stays-in-sync pattern, now applied to *cross-protocol*
  composition, and just as exercised by the BDD suite as everything else.

- **A UI generated from the same wiring that drives the automation.**
  [automate-ws](https://github.com/majamassarini/automate-ws) renders, for every
  *Appliance*, a details page built directly from its live state plus the very same
  Performer/Trigger configuration that drives it: an **Inputs** section listing every
  trigger and the protocol address it listens on, an **Outputs** section listing every
  command and the protocol address it writes to, and a filterable history of the events
  that led to the current state. There's no separate dashboard to design or keep in sync
  — the UI **is** the wiring, always up to date, and it answers "why is this appliance in
  this state?" directly. In Home Assistant, dashboards are a separate artifact from
  automations: a Lovelace card shows an entity's current state and history, but to see
  *which automation is watching it and what it would do next* means going to read the
  automation configuration separately.

In short: reach for Home Assistant (or its plugin here) for **connectivity** — discovering
and commanding devices, dashboards, notifications, voice. Reach for an *Appliance* when
the **behaviour** itself is the hard part.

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
