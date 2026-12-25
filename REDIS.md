# What automate-home keeps in Redis

The nodes of a home share one Redis: the **brain** (`python -m home`,
`my_node_name` in its ini), and the nodes that follow it, such as the web UI
(`ws`) and the Prometheus exporter (`prometheus-exporter`). Each node has a
name, and lists the names of the nodes it hears from in
`other_nodes_names`.

This page lists every key and every channel: what is in it, with an
example, who writes it, and who reads it. Times are POSIX timestamps
(seconds since 1970, UTC).

| Key or channel | Kind | Written by | Read by | Kept |
|---|---|---|---|---|
| [`Appliance <name>`](#appliance-name-the-history-of-an-appliance) | sorted set | brain, web UI | brain (at startup), web UI | `records_days` (7), the latest always |
| [`Appliance <name> from <node>`](#appliance-name-from-node-an-appliance-changed) | channel | brain, web UI | the other nodes | — |
| [`Performer <name> from <node>`](#performer-name-from-node) | channel | nobody today | brain, web UI, exporter | — |
| [`config:<node>`](#confignode-the-configuration-a-node-runs) | string + channel | every node | the following nodes, homectl | until replaced |
| [`records:deliveries`](#recordsdeliveries-and-recordschanges-what-the-brain-delivered-and-why) | stream | brain | (the web UI pages of #200) | `records_days` (7) |
| [`records:changes`](#recordsdeliveries-and-recordschanges-what-the-brain-delivered-and-why) | stream | brain | (the web UI pages of #200) | `records_days` (7) |
| [`pending:<node>`](#pendingnode-what-the-brain-has-pending) | string + channel | brain | (the web UI pages of #200) | until replaced |

## Who gets in: the password

Every node connects with Redis's password, when Redis asks for one
(`requirepass`). Give it to each node, and to `homectl`, in the
`REDIS_PASSWORD` environment variable:

```sh
REDIS_PASSWORD=... python -m home -c configuration.ini
```

`--redis-password` gives it too, but a command line shows to every
process on the host (`ps`), and an ini file ends up copied around: keep
it in the environment. With no password, the nodes connect without one.

The password is the only lock: **a client that has it reads and writes
every key and channel**, and an appliance published on a channel is
applied by the brain as if the web UI had changed it. There is no ACL
user per node yet: "Read by" below says who uses a key, not who may.
Keep Redis on a network only the home's nodes reach, too.

What is in Redis is what the brain knows: the appliances' states and
history, what it delivered and why, the configuration with its addresses.
No secret is published: the configuration keeps the names of its
`!secret` values, not the values (see [`config:<node>`](#confignode-the-configuration-a-node-runs)),
and the records hold no user names.

## `Appliance <name>`: the history of an appliance

A sorted set per appliance (`home.redis.gateway.client.appliance.key_of`).
Each entry is `"<timestamp>:<json>"`, the appliance as
`home.redis.gateway.serialization.Encoder` writes it, scored by the
timestamp:

```
ZRANGE "Appliance kitchen light" -1 -1 WITHSCORES

1) "1798200000.123:{\"home.appliance.light.Appliance\": {\"name\": \"kitchen light\",
   \"state\": {\"home.appliance.light.state.forced.on.state.State\": {\"events\": [
   {\"home.event.Enum\": \"home.event.courtesy.Event.Off\"},
   {\"home.event.Enum\": \"home.event.sun.brightness.Event.Bright\"},
   {\"home.event.Enum\": \"home.appliance.light.event.forced.event.Event.On\"}],
   \"events_disabled\": []}}}}"
2) "1798200000.123"
```

- **Written** by whoever changes the appliance: the brain, when a delivery
  changes its state (`Gateway.on_appliance_updated_by_process`), and the
  web UI, when someone changes it there (`Gateway.save`).
- **Read** by the brain when it starts: each appliance takes the state of
  its latest entry (`home.redis.gateway.client.appliance.Client.run`). The web UI reads the latest entries
  for its index (`Gateway.get_history`) and a time range for the history
  page (`Gateway.get_history_range`, with `ZRANGEBYSCORE`: only the entries
  in the range are read).
- **Kept** `records_days` days (`--records-days`, 7 by default):
  `home.redis.history.History`, started by the brain, removes the older
  entries every hour, but never an appliance's latest entry, which its
  state is restored from. Histories written before the entries were scored
  (every score 0) are rescored once, when the brain starts.

## `Appliance <name> from <node>`: an appliance changed

A channel per appliance and node: the node that changed the appliance
publishes it, in the same JSON as the history, on the channel with its own
name (`home.redis.gateway.client.pubsub.Connection.write`):

```
PUBLISH "Appliance kitchen light from brain" "{\"home.appliance.light.Appliance\": {...}}"
```

Each node subscribes to the channels of the nodes in its
`other_nodes_names` (`Connection.subscribe`). With the brain hearing from
`ws, prometheus-exporter` and those hearing from `brain`:

| Channel | Published when | Heard by | What it does there |
|---|---|---|---|
| `Appliance <name> from brain` | a delivery changed the appliance | web UI, exporter | the web UI shows the new state; the exporter pushes its metrics |
| `Appliance <name> from ws` | someone changed it in the web UI | brain | the brain applies it (`WebUI.on_appliance_updated`): state triggers, commands of the performers without triggers, a record |

A node doesn't hear itself, and the web UI and the exporter don't hear
each other.

## `Performer <name> from <node>`

The brain, the web UI and the exporter subscribe to a channel per
performer, for a performer another node ran
(`WebUI.on_performer_updated`). No node publishes on it today: the brain
announces the appliance instead.

## `config:<node>`: the configuration a node runs

A string per node, the JSON of `home.configuration.published.Published`,
and its revision on the channel of the same name
(`home.redis.configuration.publish`):

```
GET config:brain

{"format": ..., "node": "brain", "revision": "e9bebb398ce4...",
 "loaded_at": "2026-12-24T08:00:00+00:00", "directory": "/srv/my-home",
 "files": ["lights.yaml", ...], "sources": {"appliance/kitchen light": ["lights.yaml", 1], ...},
 "resources": [...], "addresses": {...}, "versions": {"automate-home": "...", ...},
 "contracts": {"kitchen light": "...", ...}}

PUBLISH config:brain "e9bebb398ce4..."
```

- **Written** by the brain when it starts, with the configuration it
  loaded; and by each node following it, under its own name, once it runs
  that revision (`home.builder.listener` `_publish`), with its own versions
  and contract fingerprints.
- **Read** by the nodes following the brain (the web UI, the exporter):
  they subscribe to `config:brain`, read it, build the same home and
  reload when a new revision is announced
  (`home.builder.listener.brain`). homectl reads `config:<node>` of each
  node for `homectl status`, `homectl diff` and the commands' `--live`
  (`home.cli.live.fetch`).
- The resources hold the names of the `!secret` values, never the values:
  a follower resolves them with its own `secrets.yaml`.

## `records:deliveries` and `records:changes`: what the brain delivered, and why

Two streams of the records of `home.record`
(`home.redis.records.Records`):

- `records:deliveries`: every delivery to an appliance, whatever it changed;
- `records:changes`: the deliveries that changed a state to another VALUE,
  or a value of a single-state appliance (a thermometer).

An entry's id is the record's id, a stream id (`<milliseconds>-<sequence>`),
and its field `record` is the record's JSON:

```
XRANGE records:deliveries - + COUNT 1

1) 1) "1798200000000-0"
   2) 1) "record"
      2) "{\"id\": \"1798200000000-0\", \"time\": 1798200000.0,
          \"appliance\": \"garden sprinkler\",
          \"source\": {\"name\": \"water the garden\", \"type\": \"cron\",
                       \"performer\": \"garden sprinkler commands\", \"kind\": \"schedule\"},
          \"old_state\": \"Off\", \"new_state\": \"Forced On\",
          \"events\": [{\"name\": \"home.appliance.sprinkler.event.forced.Event.On\",
                       \"value\": null, \"outcome\": \"changed\"}],
          \"changes\": true, \"caused_by\": null, \"commands\": [\"...\"],
          \"armed\": [{\"schedule\": \"stop the sprinkler\",
                      \"performer\": \"garden sprinkler commands\",
                      \"due\": 1798201200.0, \"cancelled_when\": \"exiting\"}],
          \"cancelled\": []}"
```

- `source.kind` says what delivered: `"protocol trigger"` (a message from a
  bus: a button, a sensor, a device's echo), `"schedule"` (a scheduler
  trigger) or `"web UI"`.
- Each event has its `outcome`: `changed` the state, `stored` a value,
  `unchanged`, `ignored`, or `disabled`.
- `caused_by` is the id of the record that led to this one: the timer
  armed above delivers, when it's due, a record whose `caused_by` is
  `1798200000000-0`. A chain starts with `null` (a cron, a button).
- **Written** by the brain for each delivery (`home.process.recorder`). A
  failure is logged, and the delivery goes on.
- **Read** by nobody yet: the web UI pages of homino#200 will read them by
  id (`Records.find`), by time (`Records.between`), the latest
  (`Records.latest`), and follow them (`Records.after`, with `XREAD BLOCK`).
- **Kept** `records_days` days: each write trims the older entries
  (`XADD ... MINID ~`).

## `pending:<node>`: what the brain has pending

A string per brain node, the JSON of `home.pending.Pending`, replaced as a
whole each time it changes, and its time on the channel of the same name
(`home.redis.pending.Publisher`):

```
GET pending:brain

{"node": "brain", "at": 1798200005.2,
 "timers": [{"schedule": "stop the sprinkler", "type": "state.entering.delay",
             "performer": "garden sprinkler commands", "appliance": "garden sprinkler",
             "due": 1798201200.0,
             "deliveries": [{"events": [{"name": "home.appliance.sprinkler.event.forced.Event.Not",
                                         "value": null}],
                             "action": "notify", "when": "fires"}],
             "cancelled_when": "exiting", "caused_by": "1798200000000-0"}],
 "runs": [{"schedule": "at sunset", "type": "sun.sunset",
           "performer": "garden light commands", "appliance": "garden light",
           "at": 1798217040.0,
           "deliveries": [{"events": [{"name": "home.event.sun.phase.Event.Sunset",
                                       "value": null}],
                           "action": "notify", "when": "fires"}]}]}

PUBLISH pending:brain "1798200005.2"
```

- `timers`: the timers delayed triggers armed and that are still pending,
  by when they're due, with the record that armed them (`caused_by`, an id
  of `records:deliveries`) and when they're cancelled before (`exiting`:
  when the appliance leaves the state; `entering`: when it enters it
  again).
- `runs`: the next runs of the time schedules (cron, sun, interval,
  circadian rhythm, date) in the next 24 hours, at most 24 for each, with
  what each delivers. A circadian rhythm's run has the one event it
  delivers then (`"when": "in_turn"`).
- **Written** by the brain when a timer is armed or cancelled and after each
  delivery; the runs are read again every ten minutes.
- **Read** by nobody yet: the web UI pages of homino#200 ("what's next",
  "why didn't it…").
- **Kept** until the brain replaces it; it is written again when the brain
  starts.
