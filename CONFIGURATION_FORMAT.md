# Configuration format

**Status: proposed.** The loader doesn't read this format yet; it still
expects the fixed layout (`appliances.yaml`, `performer/`, `performers/`,
`scheduler_triggers/`, `scheduler/`). This document is the target of the
unified loader (majamassarini/homino#151) and of the `ah` CLI
(majamassarini/homino#143). The design discussion is in
majamassarini/homino#149.

## Resources

A home is described by **resources** of four kinds:

| Kind | What it is | Today |
|---|---|---|
| `appliance` | a device and its state machine type | an entry of `appliances.yaml` |
| `performer` | protocol triggers and commands for one appliance | a `!Performer` in `performer/` |
| `group` | a named channel that schedules send events to | a key of a `performers/` file |
| `schedule` | events sent when something happens, and who receives them | a scheduler trigger in `scheduler_triggers/` plus its `!schedule` entries in `scheduler/` |

Every resource has a `kind` and a `name`:

```yaml
kind: appliance
name: Sonos Bagno
type: sound.player
collection: Sound Players
```

There is no `metadata` and no `apiVersion`. There is one home, so there are
no namespaces, and nothing else needs a label. The appliance type and the
wiring are kept compatible by a generated contract lock
(majamassarini/homino#156), not by stamps in the resources.

## Files

- A configuration is a directory. The loader reads every `*.yaml` file under
  it, at any depth.
- **The layout means nothing.** Any number of resources go in any file, in
  any order. An appliance, its performers, its groups and its schedules can
  share one file, or each can have its own.
- A file holds one or more YAML documents, separated by `---`. A document is
  either **one resource** or **a list of resources**:

  ```yaml
  kind: group
  name: fade commands for wakeup bath
  ---
  - kind: group
    name: sound players commands
  - kind: group
    name: sound players commands for wakeup
  ```

- Files are plain YAML. There are no Jinja templates, loops or includes.
  Protocol addresses and secrets are tags resolved at load time
  (majamassarini/homino#150):
  - `!address sonos.bagno` comes from the addresses file;
  - `!secret latitude` comes from the secrets file.

## Common rules

- **Names are unique within a kind.** An appliance and a performer can have
  the same name; two performers can't.
- **Resources refer to each other by name.** References are listed for each
  kind below.
- **Field names are today's.** Fields keep their current spelling, spaces
  included (`for appliance`, `notify events`, `when appliance state became`).
  New fields follow the same style (`in groups`, `for groups`).
- **Values keep their tags.** A protocol trigger, a command or an event
  inside a resource carries its tag as it does today. A tag means "build this
  Python class", for example
  `!home.appliance.sound.player.event.forced.Event.On`. A resource kind is not
  a class, so it is a plain `kind:` field and not a tag.

## Kinds

### `appliance`

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | unique appliance name |
| `type` | yes | appliance type: today's tag without `!` and `.Appliance` (`!sound.player.Appliance` → `sound.player`) |
| `collection` | yes | the collection the web UI groups it under (today's top-level key in `appliances.yaml`) |
| `events` | no, default `[]` | the events that initialize its state (today's `events`) |
| `events_disabled` | no, default `[]` | events that initialize its state and are never updated afterwards (today's `events_disabled`) |

`collection` has no default: the web UI lists appliances only through their
collection, so an appliance without one would not appear there. `events` is
empty for most appliances (97 of homino's 112), so it is left out unless the
appliance starts from given events.

### `performer`

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | unique performer name |
| `for appliance` | yes | the appliance it belongs to |
| `in groups` | no, default `[]` | the groups it receives events from |
| `triggers` | yes | protocol triggers, as today |
| `commands` | yes | protocol commands, as today |

**References:** `for appliance` names an `appliance`, and every name in
`in groups` names a `group`.

### `group`

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | unique group name |
| `description` | no | what the group is for |

A group lists no members. Performers join it with `in groups`, and schedules
send to it with `for groups`.

### `schedule`

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | unique schedule name |
| `type` | yes | scheduler trigger type: today's tag without `!` and `.Trigger` (`!state.entering.delay.Trigger` → `state.entering.delay`) |
| `for groups` | no, default `[]` | groups whose performers receive the events |
| `for performers` | no, default `[]` | performers that receive the events directly |
| *the type's own fields* | as today | `notify events`, `when appliance state became`, `and timeout expires`, `when triggered performers`, cron fields, … unchanged |

**References:**
- every name in `for groups` names a `group`;
- every name in `for performers` names a `performer`;
- the type's own performer references name a performer or a group, as
  today: `when triggered performers`, `unless before triggered performers`,
  `to performers`, `when A is triggered by performer`, `and B is triggered by
  performer`, `and A is not reset by performer` and `and B is not reset by
  performer`. These fields say which performers' protocol triggers start the
  schedule, not who receives its events, so they keep their meaning.

A schedule with both lists empty sends to nobody; `ah validate` warns about it.

## Who receives a schedule's events

A schedule sends its events to:
- every performer whose `in groups` contains one of the schedule's
  `for groups`;
- every performer in its `for performers`.

Each link delivers separately, as today's `!schedule` entries do. A
performer reached through two links receives the events twice, and
`ah validate` warns about it.

The order in which different performers receive the same events is not
defined. Only the commands inside one performer are ordered, as today. When
one performer must act after another, use a `state.entering.delay` schedule.

### Two ways to reach a performer, each with one meaning

- **`for groups`: a channel.** Use it when several performers, possibly of
  different appliances, receive the same events, or may in the future. A new
  appliance joins existing behaviour from its own file, through its
  performers' `in groups`, without editing the schedule.
- **`for performers`: a direct target.** Use it when the schedule exists for
  one performer, e.g. the "next user" button of one player. Today this is
  done through the implicit one-performer group every performer gets
  (`home/my_home.py`), used by 190 of homino's 483 `!schedule` entries. The
  new format has no implicit groups.

## Validation

The loader and `ah validate` (majamassarini/homino#155) report, with file
and line:

**Errors**
- a duplicate name within a kind;
- a reference to a resource that doesn't exist: an appliance, a performer,
  or a group in `in groups` or `for groups` that no `group` resource
  declares. Group names are free text, so this is what catches a typo, which
  would otherwise silently create an empty channel;
- an unknown `kind` or `type`.

**Warnings**
- a group nobody sends to, or one no performer joins;
- a schedule with empty `for groups` and `for performers`;
- a performer reached by the same schedule through more than one link.

## Source, live, revision

These words have the same meaning in the CLI and every related document:

- **source**: the configuration files in the working tree. The CLI writes
  them and never commits.
- **live**: the configuration loaded in the running brain and its
  listeners.
- **revision**: the hash of the normalized resource set. Resources are
  sorted by kind and name, and their file locations are left out. Source
  and live compute it the same way, so equal revisions mean the same
  configuration.

## From today's layout

| Today | Here |
|---|---|
| `appliances.yaml`: `Sound Players:` → `- !sound.player.Appliance {name, events}` | `kind: appliance`, `type: sound.player`, `collection: Sound Players`, `events` |
| `!Performer {name, for appliance, triggers, commands}` | `kind: performer`, same fields, plus `in groups` |
| `performers/x.yaml`: `group name: [performer, …]` | `kind: group` + `in groups: [group name]` on each listed performer |
| `- !cron.Trigger {name, …}` | `kind: schedule`, `type: cron`, same fields |
| `!schedule {trigger: T, for performers: G}` where `G` is a group | `for groups: [G]` on schedule `T` |
| `!schedule {trigger: T, for performers: P}` where `P` is a performer | `for performers: [P]` on schedule `T` |
| `{{ addresses.sonos.bagno }}` | `!address sonos.bagno` |
| `{{ secrets.latitude }}` | `!secret latitude` |

## Example: Sonos Bagno

Today, the bathroom Sonos player is spread over seven files:
- `appliances.yaml`;
- `performer/sonos/player/bagno.yaml.j2`;
- `performers/sonos.yaml`;
- `scheduler_triggers/fade.yaml`, `calendario.yaml`, `greeting.yaml` and
  `pulsanti_sonos.yaml`;
- and the matching files in `scheduler/`.

Here it is one file holding what only the player uses, plus a shared file
for what it shares with the other players and appliances. The split is a
choice: both files could be one, or each resource could have its own file.

### `sonos_bagno.yaml`

The appliance, its ten performers, the two groups only it joins, and the
schedules only it receives. This is an excerpt: of each family of
same-shaped schedules, one or two are shown.

```yaml
kind: appliance
name: Sonos Bagno
type: sound.player
collection: Sound Players
events:
  - !sound.player.event.playlist.Event
    value: "RAI Radio 2"
  - !sound.player.event.fade_in.volume.Event
    value: 10
  - !sound.player.event.volume.Event
    value: 15
  - !sound.player.event.fade_out.volume.Event
    value: 20
  - !sound.player.event.fade_in.playlist.Event
    value: "Fade In"
  - !sound.player.event.fade_out.playlist.Event
    value: "Fade Out"
  - !sound.player.event.forced.circadian_rhythm.playlist_a.Event
    value: "Night Maja"
  - !sound.player.event.forced.circadian_rhythm.playlist_b.Event
    value: "Night Alja"
  - !sound.player.event.forced.circadian_rhythm.playlist_c.Event
    value: "Night Alessandro"

---
# Performers: a list in one document, as in today's performer files.
- kind: performer
  name: sonos triggers bath
  for appliance: Sonos Bagno
  commands: []
  triggers:
    - !soco_plugin.trigger.play.Trigger
      addresses: [!address sonos.bagno]
      events:
        - !home.appliance.sound.player.event.forced.Event.On
    - !soco_plugin.trigger.stop.Trigger
      addresses: [!address sonos.bagno]
      events:
        - !home.appliance.sound.player.event.forced.Event.Off
    - !soco_plugin.trigger.pause.Trigger
      addresses: [!address sonos.bagno]
      events:
        - !home.appliance.sound.player.event.forced.Event.Off
    - !soco_plugin.trigger.volume.Trigger
      addresses: [!address sonos.bagno]

- kind: performer
  name: sonos commands bath
  for appliance: Sonos Bagno
  in groups:
    - sound players commands
    - sound players commands for wakeup
    - sound players commands for wakeup bath
    - sound players commands for wakeup bath double room
    - sound players commands for greeting
    - sound players commands for greeting coordinators
  commands:
    - !soco_plugin.command.pause.Command { addresses: [!address sonos.bagno] }
    - !soco_plugin.command.playlist.Command { addresses: [!address sonos.bagno] }
    - !soco_plugin.command.volume.absolute.Command { addresses: [!address sonos.bagno] }
    - !soco_plugin.command.play.Command { addresses: [!address sonos.bagno] }
  triggers: []

- kind: performer
  name: force sonos bath circadian rhythm
  for appliance: Sonos Bagno
  commands:
    - !soco_plugin.command.mode.Command
      addresses: [!address sonos.bagno]
      fields: { "mode": "SHUFFLE" }
    - !soco_plugin.command.playlist.Command
      addresses: [!address sonos.bagno]
    - !soco_plugin.command.volume.absolute.Command
      addresses: [!address sonos.bagno]
    - !soco_plugin.command.play.Command
      addresses: [!address sonos.bagno]
  triggers:
    - !knx_plugin.trigger.dpt_scene_control.Activate # scene button
      addresses: [!address knx.scenario_show_philips_hue_bagno]
      number: 15
      events:
        - !home.appliance.sound.player.event.forced.Event.CircadianRhythm
    - !knx_plugin.trigger.dpt_start.Start
      addresses: [!address knx.pulsante_user_control_sonos_bagno] # user control bath / short pressure (up)
      events:
        - !home.appliance.sound.player.event.forced.Event.CircadianRhythm

- kind: performer
  name: force on sonos bath
  for appliance: Sonos Bagno
  commands:
    - !soco_plugin.command.mode.Command
      addresses: [!address sonos.bagno]
      fields: { "mode": "REPEAT_ALL" }
    - !soco_plugin.command.playlist.Command
      addresses: [!address sonos.bagno]
    - !soco_plugin.command.volume.absolute.Command
      addresses: [!address sonos.bagno]
    - !soco_plugin.command.play.Command
      addresses: [!address sonos.bagno]
  triggers:
    - !knx_plugin.trigger.dpt_switch.On # volume control bath / short pressure (up)
      addresses: [!address knx.pulsante_volume_control_sonos_bagno]
      events:
        - !home.appliance.sound.player.event.forced.Event.On

- kind: performer
  name: unforce sonos bath
  for appliance: Sonos Bagno
  commands:
    - !soco_plugin.command.pause.Command { addresses: [!address sonos.bagno] }
  triggers:
    - !knx_plugin.trigger.dpt_scene_control.Activate # scene button exit
      addresses: [!address knx.scenario_circadian_philips_hue_bagno]
      number: 16
      events:
        - !home.appliance.sound.player.event.forced.Event.Not
    - !knx_plugin.trigger.dpt_switch.Off # volume control bath / short pressure (down)
      addresses: [!address knx.pulsante_volume_control_sonos_bagno]
      events:
        - !home.appliance.sound.player.event.forced.Event.Not
    - !knx_plugin.trigger.dpt_start.Stop # user control bath / short pressure (down)
      addresses: [!address knx.pulsante_user_control_sonos_bagno]
      events:
        - !home.appliance.sound.player.event.forced.Event.Not
    - !knx_plugin.trigger.dpt_switch.Off # uscita dal bagno
      addresses: [!address knx.luce_42_secondo_piano_bagno]
      events:
        - !home.appliance.sound.player.event.forced.Event.Not

- kind: performer
  name: next user sonos bath
  for appliance: Sonos Bagno
  triggers:
    - !knx_plugin.trigger.dpt_updown.Up
      addresses: [!address knx.pulsante_next_user_sonos_bagno]
  commands: []

- kind: performer
  name: previous user sonos bath
  for appliance: Sonos Bagno
  triggers:
    - !knx_plugin.trigger.dpt_updown.Down
      addresses: [!address knx.pulsante_next_user_sonos_bagno]
  commands: []

- kind: performer
  name: sonos relative volume command up bath
  for appliance: Sonos Bagno
  triggers:
    - !knx_plugin.trigger.dpt_control_dimming.step.up.Trigger
      addresses: [!address knx.pulsante_volume_dimming_sonos_bagno]
  commands:
    - !soco_plugin.command.volume.relative.Command
      addresses: [!address sonos.bagno]
      fields: { "delta": 5 }

- kind: performer
  name: sonos relative volume command down bath
  for appliance: Sonos Bagno
  triggers:
    - !knx_plugin.trigger.dpt_control_dimming.step.down.Trigger
      addresses: [!address knx.pulsante_volume_dimming_sonos_bagno]
  commands:
    - !soco_plugin.command.volume.relative.Command
      addresses: [!address sonos.bagno]
      fields: { "delta": -5 }

- kind: performer
  name: fade ramp sonos bath
  for appliance: Sonos Bagno
  in groups:
    - fade commands for wakeup
    - fade commands for wakeup bath
    - fade commands for greeting
  commands:
    - !soco_plugin.command.volume.ramp.Command
      addresses: [!address sonos.bagno]
      fields: { "ramp_type": "SLEEP_TIMER_RAMP_TYPE" }
  triggers: []

---
# Groups only this player joins.
- kind: group
  name: sound players commands for wakeup bath
  description: Bagno's own wake up and greeting window
- kind: group
  name: fade commands for wakeup bath
  description: Bagno's fade in volume steps

---
# The user buttons: one schedule per performer, so a direct target.
- kind: schedule
  name: choose next user bath
  type: protocol.enum
  notify more events: []
  plus selected event: !home.event.user.Event.A
  or: "next"
  when triggered performers: "next user sonos bath"
  for performers: [sonos commands bath]

- kind: schedule
  name: choose previous user bath
  type: protocol.enum
  notify more events: []
  plus selected event: !home.event.user.Event.A
  or: "previous"
  when triggered performers: "previous user sonos bath"
  for performers: [sonos commands bath]

---
# On working days Bagno, the coordinator of the second floor, wakes up from
# 7:00 to 7:30: from volume 3 to 10, linearly, one step every 3m45s.
# (vol 5 … vol 9 bagno: same shape, 225 s apart.)
- kind: schedule
  name: fade in vol 4 bagno
  type: state.entering.delay
  notify events:
    - !sound.player.event.fade_in.volume_scale.Event { value: 40 } # 4
  when appliance state became: "Fade In"
  and timeout expires: 225
  for groups: [fade commands for wakeup bath]

- kind: schedule
  name: fade in vol 10 bagno
  type: state.entering.delay
  notify events:
    - !sound.player.event.fade_in.volume_scale.Event { value: 100 } # 10
  when appliance state became: "Fade In"
  and timeout expires: 1575
  for groups: [fade commands for wakeup bath]

- kind: schedule
  # Stop at 30 minutes (7:30).
  name: fade in elapsed bagno
  type: state.entering.delay
  notify events:
    - !home.event.elapsed.Event.On
  when appliance state became: "Fade In"
  and timeout expires: 1810
  for groups: [sound players commands for wakeup bath]

---
# Bagno greets on holidays.
- kind: schedule
  name: sonos bagno greeting window opens festivi
  type: cron
  notify events:
    - !home.event.elapsed.Event.Off
    - !sound.player.event.fade_in.volume_scale.Event { value: 0 }
    - !home.appliance.sound.player.event.greeting.Event.On
  day_of_week: "sat-sun"
  hour: 5
  minute: 0
  for groups: [sound players commands for wakeup bath]
```

### `shared/sound_players.yaml`

An excerpt of what Bagno shares with the other players and appliances.
Groups are declared once. Each performer joins them from its own file, so
adding a seventh player doesn't touch this file.

```yaml
- kind: group
  name: sound players commands
  description: Every player's play, pause, playlist and volume commands
- kind: group
  name: sound players commands for wakeup
  description: The players woken up with a fade in
- kind: group
  name: fade commands for wakeup
  description: Volume ramps of the players woken up with a fade in

---
# Sent to every player and to the first floor's lights and sockets.
- kind: schedule
  name: qualcuno al piano giorno
  type: protocol
  notify more events:
    - !home.event.presence.Event.On
  when triggered performers: "zona partizione piano giorno staccata"
  for groups:
    - comando prese primo piano
    - comando prese secondo piano
    - comando luci non di zona primo piano
    - comando luci non di zona secondo piano
    - comando dimmers
    - comando rgbs
    - sound players commands

- kind: schedule
  name: fade in starting volume
  type: state.entering
  notify events:
    - !sound.player.event.fade_in.volume_scale.Event { value: 30 } # 3
  when appliance state became: "Fade In"
  for groups: [sound players commands for wakeup]

# Shared with Cucina and Sala, so it lives here rather than in sonos_bagno.yaml.
- kind: schedule
  name: giorni festivi pre wakeup time
  type: cron
  notify events:
    - !home.event.sleepiness.Event.Awake
  day_of_week: "sat-sun"
  hour: 8
  minute: 45
  for groups:
    - sound players commands for wakeup bath
    - sound players commands for wakeup cucina sala
```
