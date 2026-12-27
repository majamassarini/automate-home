# Automate home

[![Tests](https://github.com/majamassarini/automate-home/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/majamassarini/automate-home/actions/workflows/test.yml)
[![codecov](https://codecov.io/gh/majamassarini/automate-home/branch/main/graph/badge.svg)](https://codecov.io/gh/majamassarini/automate-home)
[![Documentation Status](https://readthedocs.org/projects/automate-home/badge/?version=latest)](https://automate-home.readthedocs.io/en/latest/?badge=latest)

![](icon_128x128.png)


Yet another home automation (iot) project because a **smart light is more than just on or off**.

## Why automate-home

automate-home has one goal: **automations**. It started for a simple reason:
everyone who lives in an automated home should understand what it does, not
only the person who wrote the logic. When a curtain went up, nobody could say
why. Was it the wind? Was the light getting low? Had someone moved it by hand?
automate-home makes the answer easy to find.

### Who it is for

- **People who build automations for others**, first of all. Named states, the
  Why page and what can happen next show the people living in the home how the
  logic works, so they can easily ask for changes, and when something doesn't
  work, finding out why is much easier.
- **Everyone who lives in an automated home**: to understand why the home did
  something, what it will do next, and to override it with a button.
- **Anyone who wants to share an automation**, or find one and adapt it,
  without untangling it from someone else's wiring.
- **Contributors**: a state, a type or a trigger written once serves every home.

### What makes it different

- **A home everyone can understand.** Each appliance is a state machine with
  named states that tell more than the device can: a curtain motor knows up and
  down, the curtain appliance is Opened, Closed, Forced Opened or Forced
  Closed. Every event is recorded with its cause, and the web UI shows why a
  change happened and what can happen next.
- **Your choice wins, from the house itself.** A wall button, a switch or the
  device's own app forces an appliance, and the automation steps aside: no web
  page to open, no special gesture. Any event can also be disabled for a while
  from the web UI, for example the wake-up on the bedroom curtains during the
  holidays.
- **Automations to share and find.** An automation is an appliance type: its
  states, transitions and events in one place, with behave scenarios that test
  it, a state diagram generated from it, and a contract each home locks.
  Protocol triggers (a sensor's mean crossing a threshold, several sensors
  combined, a delayed event) are written once and reused by any home.
- **Easy to read and to check, for people and for AI.** Every type is written
  the same way, and every change, by a person or an AI assistant, is checked by
  the scenarios and by `homectl` before it reaches the house.
- **The wiring stays yours.** The behaviour is shared; which device does what,
  with which commands, is each home's own YAML. One appliance can be built from
  several devices, even on different protocols, such as a LIFX bulb powered by
  a KNX actuator.
- **For free.** Add an appliance to the configuration, and its web UI pages and
  its metrics come with it, with nothing more to set up.

### automate-home and Home Assistant

You don't have to choose. With the
[Home Assistant plugin](https://github.com/majamassarini/automate-home-assistant-plugin),
Home Assistant keeps talking to the devices, and automate-home runs the logic
on top of them. Keep Home Assistant for what it does best, the devices, and let
automate-home handle the logic: your home becomes easier to understand, to
change and to share, for everyone who lives in it.

The [Why automate-home](https://automate-home.readthedocs.io/en/latest/why.html)
page explains each point, with examples.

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
