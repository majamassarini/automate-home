# The Process Package

`home/process/` is the central runtime orchestrator.  It owns the single
asyncio event loop and routes every event — whether it comes from a protocol
bus, a scheduled timer, or a Redis broadcast from another node — through the
appliance state machines.

`home.process.Process` only wires the parts together, one module each:

| Module | Class | What it does |
|---|---|---|
| `protocol` | `ProtocolTriggers` | a message from a bus: the protocol schedules it starts, the performers listening to it |
| `scheduler` | `SchedulerTriggers` | the scheduler triggers' deliveries, one at a time |
| `web_ui` | `WebUI` | an appliance changed by another node, the web UI |
| `state` | `StateReactions` | the state scheduler triggers a change starts, whatever made it; the timers they fork |
| `deliveries` | `Deliveries`, `Origin` | the queue of the scheduler triggers' deliveries, and where each comes from |
| `recorder` | `Recorder` | makes the records of the deliveries and keeps them |
| `writers` | `Writers` | sends the commands' messages through each protocol gateway |

Each class has a doctest showing what it does with a small home, built from
configuration resources (`home.configuration`).

## Architecture overview

```
Protocol gateways ──► ProtocolTriggers.on_event()
                            │
                            ├─► ProtocolTriggers.schedule()   (protocol schedules)
                            └─► ProtocolTriggers.update()
                                        │
                                        ├─ performer.update_by(trigger)   (state update)
                                        ├─ StateReactions.react()          (state triggers)
                                        ├─ performer.execute()             (bus messages)
                                        └─ redis_gateway.on_appliance_updated_by_process()

APScheduler ────────► Deliveries.schedule()  ──► queue
                                            │
                                    SchedulerTriggers.run() takes one at a time
                                            │
                                    SchedulerTriggers.deliver():
                                    performer.notify(events)
                                    StateReactions.react()
                                    redis_gateway.on_performer_updated_by_process()
                                    performer.execute()   (bus messages)
                                    StateReactions.fork()

Redis (remote node) ─► WebUI.on_changes()
                            │
                            ├─ each event asked: appliance.notify(event),
                            │  then as below (main, or trigger-less performers)
                            ├─ each enable / disable: applied
                            └─ redis_gateway.save() and notify()

Redis (older remote node) ─► WebUI.on_appliance_updated()
                            │
                            ├─ old_appliance.update(new_appliance)
                            ├─ StateReactions.react()
                            └─ performer.execute() for trigger-less performers
```

## Event sources

### 1. Protocol bus events (KNX, Lifx, Sonos …)

Each registered protocol gateway runs in its own asyncio task
(`gateway.run([callback])`).  When a bus message arrives the gateway decodes it
into a protocol trigger and calls the callback, which invokes
`ProtocolTriggers.on_event`.

`ProtocolTriggers.on_event` does two things **synchronously** (no queue):

1. **`ProtocolTriggers.schedule`** — walks every registered scheduler
   trigger and enqueues those that match the incoming protocol trigger (protocol
   scheduler triggers, e.g. a schedule of `type: protocol`).  The matching
   performers are notified *asynchronously* later by `SchedulerTriggers`.

2. **`ProtocolTriggers.update`** — finds every performer whose
   own protocol trigger matches the bus message, calls `performer.update_by()`,
   evaluates state-based scheduler triggers, sends bus messages, and tells Redis
   about the state change.  This path is **synchronous** in the sense that the
   state update and Redis save happen before the coroutine returns.

### 2. Scheduler / timer events (APScheduler)

APScheduler calls `schedule(performer, trigger)` when a job fires.  This puts a
`(performer, trigger, trigger.events, origin)` tuple onto the unbounded async
queue of `Deliveries`.

`SchedulerTriggers.run` takes them one at a time, and `SchedulerTriggers.deliver`
delivers each:

```
performer, trigger, events, origin = await deliveries.next()
```

Dispatch rules inside `SchedulerTriggers.deliver`:

| Trigger type | Action |
|---|---|
| `state.entering.disable_events.Trigger` | Calls `appliance.disable(event)` for each event — prevents those events from being processed by the state machine |
| `date.enable_events.Trigger` | Calls `appliance.enable(event)` for each event — reverses a previous disable |
| Everything else | `performer.notify(events)` → state update → Redis save → bus messages → `StateReactions.react` |

After processing (whether successful or not), `StateReactions.fork` is
called if the trigger is still enabled.  This re-arms recurring triggers
(e.g. `date.resettable.Trigger`) by registering their next fire time with
APScheduler.

#### What a delayed protocol trigger delivers

A `protocol.delay.Trigger` delivers nothing when its protocol trigger fires;
its `fork` arms a `date.resettable.Trigger` that delivers, when it expires,
**its own events followed by the protocol trigger's events**, all in one
notification. The performer applies them in that order, so the last one wins:

| Schedule | Button's protocol trigger | Delivered after the timeout |
|---|---|---|
| `type: protocol.delay`, `notify more events: [forced.Event.Off]` | `[forced.Event.On]` | `[Off, On]`: switched off and **on again** |
| `type: protocol.delay.own_events`, `notify events: [forced.Event.Off]` | `[forced.Event.On]` | `[Off]` |

Every scheduler trigger describes this itself: `trigger.deliveries()`
(`home/scheduler/delivery.py`) lists the events it delivers, in order, and
when (when it fires, after a timeout, on entering a state, …), so a tool
that explains or simulates a configuration reads it instead of repeating
these rules.

Use `protocol.delay.Trigger` only when the replay is wanted:

- the trigger has no events of its own and exists to postpone the button's
  events (`notify more events: []`);
- each of the protocol triggers of one performer (e.g. a KNX switch's On and
  Off triggers) arms its own delay, and the replayed event is what makes the
  last press win when both timers fire.

Otherwise, and always for a delayed action that undoes what the button did
(switch off, reset a volume, change a scale), use
`protocol.delay.own_events.Trigger`.

Only the delay's own protocol trigger restarts its timer. When a different
message has to stop it, e.g. a motion sensor's *on* arriving before the delayed
`presence.Event.Off` started by its *off*, use
`protocol.delay.cancellable.Trigger` (an own_events delay, with `notify
events`) and `unless before triggered performers`:
its builder also creates a `Canceller` with the same name, so the same
schedule binds it to the same performers, and the `Canceller`'s `fork`
disables their pending timers.

### 3. Changes asked by remote nodes

The web UI (the `ws` web server) asks the brain for changes on the channel
`Changes <appliance>`: a list of `[change, event]`, where change is `notify`,
`enable` or `disable` (`home.redis.gateway.client.appliance`).
`WebUI.on_changes` applies them in order. Each event notified is a change of
its own, run as any other: the state reactions, and the main performer (or,
without roles, the trigger-less performers below), and a record. Then the
brain saves and publishes the appliance, so the web UI shows what came of
the changes, even when an event was disabled and changed nothing.

An older web UI publishes the whole appliance instead:
`WebUI.on_appliance_updated` is called.  It:

1. Updates the local appliance to match the received state.
2. Calls `StateReactions.react` so state-based scheduler triggers fire.
3. Executes all **trigger-less** performers for that appliance and sends the
   resulting bus messages.  Performers that have their own protocol triggers are
   skipped here — they will react on their own when the bus confirms the change.

Each protocol writer call is wrapped in `asyncio.wait_for` (`Writers.send`) so
a slow or stalled gateway (e.g. Home Assistant websocket) cannot block the
remaining writers.

## Appliances whose performers have roles

When every performer of an appliance has a `role:` (homino#91), its changes
go through `home.process.steps.Steps`, whatever caused them. The same change
then sends the same commands, from a schedule, a bus button or the web UI:

| Cause | What runs |
|---|---|
| a schedule | reaches the appliance once, through its main performer; each action performer it names on its own. Events are applied one at a time: for each, the action performer delivered to sends its commands (changed or not), then the main performer sends the change |
| a bus message | one delivery per appliance: the performers listening to it change the appliance, in trigger order, as one change; the action performers among them send their commands, then the main performer sends the change, except to the device the message came from (same protocol and address). One record names them all |
| the web UI | each event asked is a change of its own: the main performer sends it; action performers don't run |

The state reactions run once per change. An appliance with a performer
without a role runs as described above, so a configuration can be migrated
one appliance at a time.

## State-trigger evaluation

`StateReactions.react(scheduler, appliance, old_state, new_state, record)` is
called after **every** state change, regardless of the event source.  It scans
every state-type scheduler trigger registered for the appliance's performers
and fires those whose `is_triggered(old_state, new_state)` returns `True`.
All matching triggers are pushed onto the `Deliveries` queue for `SchedulerTriggers` to deliver.
Delayed variants (e.g. `state.entering.delay.duration.Trigger`) also call
`StateReactions.fork` to register a one-shot timer with APScheduler.

A pending timer belongs to the visit of the state that started it. Before
looking for triggers to fire, `StateReactions.react` cancels the timer
of every delayed state trigger whose visit the change ends, and logs it at
INFO (`cancelled "fade in join group" for …: … went from Fade In to Forced Off`):

| Trigger | Its pending timer is cancelled when the appliance |
|---|---|
| `state.delay`, `state.entering.delay`, `state.entering.delay.duration` | leaves the state |
| `state.exiting.delay` | enters the state again |
| `state.entering.delay.enable_events` | never: the events it re-enables would stay disabled for good |

A cancelled timer is disabled and dropped by `SchedulerTriggers` when it expires, as one
superseded by a newer fork of the same trigger is.

## Records: what was delivered, and why

Every delivery of events to an appliance gets a record (`home.record.Record`),
written at the moment the brain knows its cause:

- **the source:** a protocol trigger (performer, trigger, message type), a
  schedule (name, type, performer), or the web UI. No user is named: a
  button names none either;
- **the events, in order,** each with what it did: `changed` the state,
  `stored` a value, `unchanged`, `ignored` (the state neither reacts to it nor
  keeps it), or `disabled`;
- **the state before and after,** the **commands sent**, the **timers armed**
  (with when they're due and when they're cancelled) and **cancelled**;
- **`caused_by`:** the id of the record that led to it. A state trigger
  started by a change delivers with that change's id, a delayed one when its
  timer fires: such deliveries are queued by `Deliveries.schedule_from(origin, performer,
  trigger)`, with an `Origin` (the schedule as configured, and the record id);
  APScheduler calls it for a forked timer with its `Origin` bound. The jobs of
  the configuration's own triggers call `Deliveries.schedule(performer, trigger)`, led to
  by no record. A cron, a sun trigger, a button or a
  protocol schedule starts a new chain.

The three paths build their record from their own information: the protocol
trigger's matching triggers, the queue item's `Origin`, or the event the web
UI asked for (the difference between the snapshots, from an older web UI);
only a change is recorded.
`StateReactions.react` adds the timers it arms and cancels.

`Process(my_home, redis_gateway, records_kept)` writes them to
`home.redis.records.Nowhere` (a node keeping none) or to
`home.redis.records.Records`: the Redis streams `records:deliveries` (every
record) and `records:changes` (a state with another VALUE, or a value of a
single-state type such as a thermometer). A record's id is its entries' id;
the streams keep `records_days` days (7 by default, `[project]` section of the
ini), trimmed on each write. A record that can't be written is logged, and the
delivery goes on.

The appliances' history (a sorted set per appliance, read by the web UI's
history page) is kept as long: `home.redis.history.History` trims it every
hour, always keeping each appliance's latest entry, which its state is
restored from. Its entries are scored by the time they were saved, so a time
range reads only the entries in it; a history saved before then is rescored
once, when the brain starts.

## What is pending

`home.redis.pending.Publisher`, started by the brain, publishes under
`pending:<node>` (replaced as a whole, its time announced on the channel of
the same name) what the node has pending (`home.pending.Pending`):

- **the timers** armed by delayed triggers, still enabled: the schedule, the
  performer and appliance, when it's due, what it delivers, when it's
  cancelled, and the record that armed it (`caused_by`);
- **the next runs** of the time schedules (cron, sun, interval, circadian
  rhythm, date) in the next 24 hours, with what they deliver. State and
  protocol triggers have none.

`StateReactions` raises `process.changes` (`home.process.changes.Changes`)
when it arms or cancels a timer, and `SchedulerTriggers` after each delivery
(a job fired): the publisher then publishes again. The timers are read again
each time; the runs every ten minutes (a sun trigger logs each run it's
asked for), the ones gone dropped meanwhile. The runs are asked to a copy of
each trigger: a circadian rhythm picks its next event when asked. They are read
one schedule at a time, letting the event loop run between them: a sun
position trigger (`sunhit`, `sunleft`) takes tens of milliseconds.

Not recorded: the echo filters' disabling and re-enabling of events
(`disable_events`, `enable_events`), which deliver nothing.

## Lifecycle

```python
process = Process(my_home, redis_gateway, records_kept)
process.add(knx_gateway)   # repeat for each protocol
process.run(scheduler)     # blocks until KeyboardInterrupt
```

`run()` obtains the event loop, calls `create_tasks()` (which creates the `SchedulerTriggers.run`
task and one task per protocol gateway), starts the scheduler via
`loop.call_soon(scheduler.start)`, then connects the Redis gateway and enters
`loop.run_forever()`.  On `KeyboardInterrupt` it disconnects all gateways and
closes the loop.

## Key invariants

* **One queue, one consumer.** All APScheduler-generated events flow through
  the `Deliveries` queue and are delivered sequentially by `SchedulerTriggers`.  This eliminates data
  races between timed events.

* **A protocol message is applied once to each performer listening to it,**
  however many groups the performer is in (each performer is a group of its
  own too).

* **Protocol events are processed outside the queue.** `ProtocolTriggers.on_event` runs
  directly in the gateway callback, so a KNX telegram is reflected in the state
  and sent to Redis before any pending queue items are processed.

* **Redis is the source of truth for remote nodes.** When `SchedulerTriggers` calls
  `redis_gateway.on_performer_updated_by_process`, the gateway serialises the
  appliance state and publishes it so every other node can synchronise.

* **All events come from outside the dispatch loop.** Every state machine
  transition happens through events that arrive from the protocol bus,
  APScheduler, or Redis.  State-based scheduler triggers (including
  `state.entering.disable_events.Trigger`) are always queued for `SchedulerTriggers`
  to deliver after the current dispatch completes.  This ensures every transition
  is visible to `StateReactions.react` and saved to Redis.

* **A writer timeout on every bus send.** All three paths send through
  `Writers.send`, which wraps each protocol writer call in
  `asyncio.wait_for(..., timeout=protocol.WRITER_TIMEOUT)` and catches the
  resulting exception per writer.  A stalled gateway therefore blocks its own
  writer for at most its timeout and never prevents other gateways from
  sending.
