# automate-home

[![Tests](https://github.com/majamassarini/automate-home/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/majamassarini/automate-home/actions/workflows/test.yml)
[![codecov](https://codecov.io/gh/majamassarini/automate-home/branch/main/graph/badge.svg)](https://codecov.io/gh/majamassarini/automate-home)
[![Documentation Status](https://readthedocs.org/projects/automate-home/badge/?version=latest)](https://automate-home.readthedocs.io/en/latest/?badge=latest)

Home automations that everyone in the house can understand, because a
**smart light is more than just on or off**.

**[Documentation](https://automate-home.readthedocs.io/en/latest/)** ·
**[Installation](#installation)** · **[homectl](#homectl)** ·
**[License](#license)**: AGPL-3.0, or a commercial license

<!-- why-start -->
## Why automate-home
<!-- why-title-end -->

automate-home has one goal: **automations**. It started for a simple
reason: everyone who lives in an automated home should understand what it
does, not only the person who wrote the logic. When a curtain went up,
nobody could say why. Was it the wind? Was the light getting low? Had
someone moved it by hand? The answer was buried in rules and logs.
automate-home makes it easy to find.

In this section:

- [Who it is for](#who-it-is-for)
- [A home everyone can understand and control](#a-home-everyone-can-understand-and-control):
  named states, the Why page, what can happen next
- [A place to share and find automations](#a-place-to-share-and-find-automations)
- [Easy to read and to check, for people and for AI](#easy-to-read-and-to-check-for-people-and-for-ai)
- [Customising on the fly](#customising-on-the-fly): forcing and
  disabling events, without touching the configuration
- [The wiring stays yours](#the-wiring-stays-yours): the behaviour is
  shared, the devices are yours
- [Devices that build one behaviour together](#devices-that-build-one-behaviour-together)
- [What you get for free](#what-you-get-for-free): the Why page, the
  appliance page and metrics, for every appliance
- [automate-home and Home Assistant](#automate-home-and-home-assistant)
  - [The logic in one place](#the-logic-in-one-place)
  - [Overrides without editing](#overrides-without-editing)
  - [Sharing the behaviour, not the wiring](#sharing-the-behaviour-not-the-wiring)
  - [Checks of the behaviour](#checks-of-the-behaviour): where the web UI
    won't do what a button does
  - [Devices kept in step](#devices-kept-in-step): several protocols, no
    echo loops
  - [Both together](#both-together)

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
Scheduler triggers, which decide when events are sent to the appliances,
are powerful, tested pieces of code. They aren't tied to any protocol or
device, so they are simple to reuse. Some react to patterns in a stream of
device messages, and send the result straight to the appliance, or later:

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
"the curtain should be opened". Its [performers](https://automate-home.readthedocs.io/en/latest/concepts/wiring.html#performers)
turn that into protocol commands, and protocol messages back into events.
So one appliance can be built from several devices, even on different
protocols, each doing the part it can do, and the user sees **one**
appliance with one state.

**Example: one light, two protocols.** A LIFX bulb is powered by a KNX
switch actuator. KNX switches it on and off, from the wall switch or from
the automation; LIFX sets its brightness and colour through the day,
following the circadian rhythm. It is one `light.indoor.hue` appliance,
with one state.

Each appliance has one **main** performer, which sends every change of
the appliance once, whatever caused it: a button, a schedule, a sensor
or the web UI. **Input** performers only report what devices say, and
**action** performers send what isn't a change of the appliance, such as a
volume up button or a setting sent again once a bulb has booted
([Designing performers](https://automate-home.readthedocs.io/en/latest/concepts/designing_performers.html)).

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
  and its readings as values, so a Grafana board can show every appliance
  of a type, and how long each spent in each state;
- **forcing and disabling events** (see [Customising on the fly](#customising-on-the-fly)).

The pages come from the web UI,
[automate-ws](https://github.com/majamassarini/automate-ws), described
[page by page](https://automate-home.readthedocs.io/en/latest/web_ui.html),
and the metrics from
[automate-prometheus-exporter](https://github.com/majamassarini/automate-prometheus-exporter).
There is nothing to design per appliance, and once you have learnt to read
one page, you can read them all: every behaviour is shown the same way.

### automate-home and Home Assistant

A natural question is: *why not just do all of this in Home Assistant?*

You don't have to choose. Home Assistant is a gateway and an interface over
many protocols and devices, with apps, dashboards and voice; automate-home
is built for automations only. With the [Home Assistant plugin](https://github.com/majamassarini/automate-home-assistant-plugin), Home
Assistant keeps talking to the devices, and automate-home runs the
behaviour on top of them. What changes is where the logic lives, and that
changes a lot.

#### The logic in one place

In Home Assistant, the logic of a curtain is spread over several
automations, each with its own triggers, conditions and actions.
[Traces](https://www.home-assistant.io/docs/automation/troubleshooting/)
show each run in detail, and the activity log names the automation that
moved the curtain; but to know why the curtain is where it is, and what
would move it next, you read each automation and work out how they
interact. Handed to automate-home, the same curtain becomes one appliance
with named states: its Why page answers the first question, and its page
the second, for anyone in the house.

#### Overrides without editing

Bending the logic for a while gets easier too. In Home Assistant, keeping
the curtains closed during the holidays means editing the automations,
switching them off, or having planned for it with a helper (an
`input_boolean`) that every automation checks, and a manual override
needs the same kind of planning. In automate-home the switch on the wall
already forces the curtain, and an event can be disabled from the web UI,
without touching the configuration.

#### Sharing the behaviour, not the wiring

The same goes for sharing. A Home Assistant
[blueprint](https://www.home-assistant.io/docs/blueprint/) is "a script,
automation, or template entity configuration where some parts have been
left blank": its behaviour and its wiring come together. A device that
lacks a service the blueprint calls, or offers one worth using, means
editing a copy, and the copy no longer follows the original. Helpers such
as [Statistics](https://www.home-assistant.io/integrations/statistics/),
[Threshold](https://www.home-assistant.io/integrations/threshold/) and
[Group](https://www.home-assistant.io/integrations/group/) cover part of
what scheduler triggers do, but each is a separate entity that every
automation has to connect. In automate-home the behaviour is shared in a
type, tested by its scenarios, and the wiring stays yours. Logic written
one way, in one place, is also what an AI assistant follows best, and its
changes can be checked before they reach the house.

#### Checks of the behaviour

Some checks look at behaviour, not only at syntax. In Home
Assistant a button's automation can turn a light on and switch it off a
minute later, while the same light turned on from the dashboard stays on:
the dashboard calls the light, not the automation, and nothing says so. In
automate-home `homectl validate` tries each button on a copy of the
appliance, and warns where setting the same state from the web UI won't send
the same commands or start the same timers; for a timer, it says which
schedule would.

#### Devices kept in step

Several devices behind one behaviour follow the same pattern. In Home
Assistant the unit is the entity, usually one per device: a
[light group](https://www.home-assistant.io/integrations/group/)
controls several lights as a whole, but splitting a job across devices,
power from one and colour from another, is up to the automations, and a
dashboard showing it is designed by hand, card by card. In automate-home
it is one appliance with one state, and its page and its history come with
it. Keeping devices in step is the engine's job too: in Home Assistant, two
automations that copy a KNX switch to a Hue bulb and back fire each other
on every echo, unless each one checks where the change came from. In
automate-home a message from any device changes the appliance once, and its
commands go to the other devices without echoing the message back.

#### Both together

Keep Home Assistant for what it does best, the devices, and let
automate-home handle the logic: your home becomes easier to understand, to
change and to share, for everyone who lives in it.
<!-- why-end -->

## Installation

automate-home needs Python 3.12 or later. Install it with the plugins of
your devices, and the web UI:

```shell
pip install automate-home automate-ws
pip install automate-knx-plugin automate-sonos-plugin  # the plugins you need
```

| Plugin | Devices |
|---|---|
| [automate-knx-plugin](https://github.com/majamassarini/automate-knx-plugin) | KNX, through USB or KNXnet/IP |
| [automate-lifx-plugin](https://github.com/majamassarini/automate-lifx-plugin) | LIFX bulbs |
| [automate-sonos-plugin](https://github.com/majamassarini/automate-sonos-plugin) | Sonos players |
| [automate-home-assistant-plugin](https://github.com/majamassarini/automate-home-assistant-plugin) | whatever Home Assistant reaches |

The brain and the web UI talk through a [Redis](https://redis.io) server,
so start one first. Then run them, and for Grafana the
[exporter](https://github.com/majamassarini/automate-prometheus-exporter),
all with the same `configuration.ini`:

```shell
python -m home --configuration-file configuration.ini                 # the brain
python -m ws --configuration-file configuration.ini                   # the web UI
python -m prometheus_exporter --configuration-file configuration.ini  # optional
```

[`home/example.ini`](home/example.ini) is a starting `configuration.ini`.
Its `[project]` section says where your configuration is and where Redis
is; each plugin, the web UI and the exporter have a section of their own,
and a plugin is used only when its section is there.

Your configuration describes your appliances and how they are wired to
your devices. To write it, start from the
[concepts](https://automate-home.readthedocs.io/en/latest/concepts.html) and
[CONFIGURATION_FORMAT.md](CONFIGURATION_FORMAT.md); `homectl` can create
appliances and their wiring for you. A starter project to copy is on its way
([homino#214](https://github.com/majamassarini/homino/issues/214)).

## homectl

<!-- homectl-start -->
`homectl` is automate-home's command-line tool for the people who write a
home's configuration. It answers questions about your automations: which
appliances there are and how they are wired, what an event will do, why an
appliance did or didn't react, whether the configuration is right. It also
adds devices and wiring for you, checked before they are written.

It works on the configuration files and the appliance types, **without
running the home**: no brain, no Redis, no devices are needed, so it runs on
a laptop or in CI. Only `homectl status` and `homectl diff` ask the running
home, through its Redis, what each node runs. Every answer points to the
file and the line it comes from, so the next step is an edit, not a search.

```shell
pip install automate-home
homectl --help
```

### Why homectl

The command-line tools of other home automation systems answer questions
about **devices**. Home Assistant's
[`hass-cli`](https://github.com/home-assistant-ecosystem/home-assistant-cli)
lists the entities, states, areas and devices of a running server. The
[openHAB console](https://www.openhab.org/docs/administration/console.html)
is a shell on the running server (`openhab:items list`, `openhab:send`).
[FHEM](https://fhem.de/commandref.html) is driven entirely by commands
(`list`, `get`, `set`, `define`). Home Assistant's `ha core check` and
[ESPHome](https://esphome.io/guides/cli.html)'s `esphome config` check that
a configuration is well formed.

Whoever builds automations, for themselves or for others, asks questions
about the **automations**. homectl answers them:

1. **Why did it do that? Why doesn't it react?** `homectl describe
   appliance NAME` shows, state by state, the events that change it, where
   they lead and who sends them, and the events nothing sends
   ([more](https://automate-home.readthedocs.io/en/latest/homectl.html#what-does-it-do-with-what-it-is-sent)).
2. **What will this event do?** `homectl events EVENT` lists every sender
   and receiver of an event, and the changes of state it causes; a value
   sent in a state that takes it from another event is marked
   ([more](https://automate-home.readthedocs.io/en/latest/homectl.html#who-sends-which-event-to-whom)).
3. **If I change this, what else is affected?** `homectl describe
   performer|group|schedule NAME` shows who uses it, and which appliances
   it reaches ([more](https://automate-home.readthedocs.io/en/latest/homectl.html#a-performer-a-group-a-schedule)).
4. **Is my configuration right?** `homectl validate` finds the mistakes
   before the home runs them, and exits with 1 on an error, so it can block
   CI ([more](https://automate-home.readthedocs.io/en/latest/homectl.html#what-is-wrong)).
5. **How do I add a device without copying files?** `homectl create`,
   `add`, `join` and `apply` build the wiring around an appliance, checked
   before it is written; `homectl lint --duplication` shows where the
   wiring repeats itself ([more](https://automate-home.readthedocs.io/en/latest/homectl.html#building-around-an-appliance)).
6. **What does the home run?** `homectl status` and `homectl diff` show
   the revision each node runs, and what differs from your files
   ([more](https://automate-home.readthedocs.io/en/latest/homectl.html#what-the-brain-runs)).
7. **Does my wiring still fit after upgrading automate-home?** `homectl
   contract check` lists, for each appliance, what its type changed and
   which of your wiring that affects ([more](https://automate-home.readthedocs.io/en/latest/homectl.html#upgrading-automate-home)).

### A short tour

```shell
homectl get appliances --type light                 # list, with kubectl-style kinds
homectl get performers --appliance "Sonos Bagno"    # what is wired to an appliance
homectl describe appliance "Sonos Bagno"            # state by state: what changes it, who sends it
homectl events forced.On                            # every sender and receiver of an event
homectl graph appliance "Sonos Bagno" -o mermaid    # the same, as a graph
homectl describe type light.presence                # an appliance type, with no configuration
homectl validate --strict                           # what is wrong, as file:line: level: message
homectl lint --duplication                          # where the wiring repeats itself
homectl create appliance "luce cucina" --type light --collection Lights
homectl add trigger "pulsante luce cucina" --message knx_plugin.trigger.dpt_switch.On \
    --address knx.luce_cucina --event forced.Event.On
homectl apply -f wake-up.yaml --dry-run             # what would change, as a diff per file
homectl contract check                              # does the wiring fit the installed automate-home
homectl --ini configuration.ini status              # the revision each node runs
homectl get appliances -o json | jq '.[].name'      # -o table, yaml, json or names
```
<!-- homectl-end -->

The [homectl documentation](https://automate-home.readthedocs.io/en/latest/homectl.html)
has every command, with examples, and each command's options.

## Documentation

Start with the [documentation](https://automate-home.readthedocs.io/en/latest/).
It explains the ideas behind automate-home, describes every appliance
type, and shows how to use homectl, the web UI and Home Assistant.

Some references live next to the code, so they change with it:

| File | What it tells you |
|---|---|
| [APPLIANCES.md](APPLIANCES.md) | every appliance type: its states, and the events that move it between them |
| [SCHEDULES.md](SCHEDULES.md) | every schedule type: the events it delivers, and when |
| [CONFIGURATION_FORMAT.md](CONFIGURATION_FORMAT.md) | how a configuration is written: its resources and their fields |
| [PROCESS.md](PROCESS.md) | how the brain handles a message from a device, a timer or another node |
| [REDIS.md](REDIS.md) | what the nodes of a home keep in Redis, and share through it |

APPLIANCES.md and SCHEDULES.md are generated from the code, and a test
fails when they no longer match it.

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
