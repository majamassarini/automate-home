# The Process Module

`home/process.py` is the central runtime orchestrator.  It owns the single
asyncio event loop and routes every event — whether it comes from a protocol
bus, a scheduled timer, or a Redis broadcast from another node — through the
appliance state machines.

## Architecture overview

```
Protocol gateways ──► _on_protocol_event()
                            │
                            ├─► _schedule_by_protocol_trigger()   (scheduler triggers)
                            └─► _update_performers_by_protocol_trigger()
                                        │
                                        ├─ performer.update_by(trigger)   (state update)
                                        ├─ _schedule_by_appliance_state() (state triggers)
                                        ├─ performer.execute()             (bus messages)
                                        └─ redis_gateway.on_appliance_updated_by_process()

APScheduler ────────► schedule()  ──► _queue.put()
                                            │
                                    _run() drains queue
                                            │
                                    performer.notify(events)
                                    redis_gateway.on_performer_updated_by_process()
                                    performer.execute()   (bus messages)
                                    _schedule_by_appliance_state()

Redis (remote node) ─► _on_appliance_updated_by_redis()
                            │
                            ├─ old_appliance.update(new_appliance)
                            ├─ _schedule_by_appliance_state()
                            └─ performer.execute() for trigger-less performers
```

## Event sources

### 1. Protocol bus events (KNX, Lifx, Sonos …)

Each registered protocol gateway runs in its own asyncio task
(`gateway.run([callback])`).  When a bus message arrives the gateway decodes it
into a protocol trigger and calls the callback, which invokes
`_on_protocol_event`.

`_on_protocol_event` does two things **synchronously** (no queue):

1. **`_schedule_by_protocol_trigger`** — walks every registered scheduler
   trigger and enqueues those that match the incoming protocol trigger (protocol
   scheduler triggers, e.g. a schedule of `type: protocol`).  The matching
   performers are notified *asynchronously* later by `_run`.

2. **`_update_performers_by_protocol_trigger`** — finds every performer whose
   own protocol trigger matches the bus message, calls `performer.update_by()`,
   evaluates state-based scheduler triggers, sends bus messages, and tells Redis
   about the state change.  This path is **synchronous** in the sense that the
   state update and Redis save happen before the coroutine returns.

### 2. Scheduler / timer events (APScheduler)

APScheduler calls `schedule(performer, trigger)` when a job fires.  This puts a
`(performer, trigger, trigger.events)` tuple onto the unbounded async queue
`_queue`.

The `_run` coroutine drains the queue one item at a time:

```
performer, trigger, events = await _queue.get()
```

Dispatch rules inside `_run`:

| Trigger type | Action |
|---|---|
| `state.entering.disable_events.Trigger` | Calls `appliance.disable(event)` for each event — prevents those events from being processed by the state machine |
| `date.enable_events.Trigger` | Calls `appliance.enable(event)` for each event — reverses a previous disable |
| Everything else | `performer.notify(events)` → state update → Redis save → bus messages → `_schedule_by_appliance_state` |

After processing (whether successful or not), `_schedule_by_trigger_fork` is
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

### 3. Redis broadcasts from remote nodes

When another node (e.g. the `ws` web server) publishes a state change via Redis,
`_on_appliance_updated_by_redis` is called.  It:

1. Updates the local appliance to match the received state.
2. Calls `_schedule_by_appliance_state` so state-based scheduler triggers fire.
3. Executes all **trigger-less** performers for that appliance and sends the
   resulting bus messages.  Performers that have their own protocol triggers are
   skipped here — they will react on their own when the bus confirms the change.

Each protocol writer call is wrapped in `asyncio.wait_for(..., timeout=1.0)` so
a slow or stalled gateway (e.g. Home Assistant websocket) cannot block the
remaining writers.

## State-trigger evaluation

`_schedule_by_appliance_state(scheduler, appliance, old_state, new_state)` is
called after **every** state change, regardless of the event source.  It scans
every state-type scheduler trigger registered for the appliance's performers
and fires those whose `is_triggered(old_state, new_state)` returns `True`.
All matching triggers are pushed onto `_queue` for `_run` to process.
Delayed variants (e.g. `state.entering.delay.duration.Trigger`) also call
`_schedule_by_trigger_fork` to register a one-shot timer with APScheduler.

A pending timer belongs to the visit of the state that started it. Before
looking for triggers to fire, `_schedule_by_appliance_state` cancels the timer
of every delayed state trigger whose visit the change ends, and logs it at
INFO (`cancelled "fade in join group" for …: … went from Fade In to Forced Off`):

| Trigger | Its pending timer is cancelled when the appliance |
|---|---|
| `state.delay`, `state.entering.delay`, `state.entering.delay.duration` | leaves the state |
| `state.exiting.delay` | enters the state again |
| `state.entering.delay.enable_events` | never: the events it re-enables would stay disabled for good |

A cancelled timer is disabled and dropped by `_run` when it expires, as one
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
  timer fires: such deliveries are queued by `schedule_from(origin, performer,
  trigger)`, with an `Origin` (the schedule as configured, and the record id);
  APScheduler calls it for a forked timer with its `Origin` bound. The jobs of
  the configuration's own triggers call `schedule(performer, trigger)`, led to
  by no record. A cron, a sun trigger, a button or a
  protocol schedule starts a new chain.

The three paths build their record from their own information: the protocol
trigger's matching triggers, the queue item's `Origin`, or the difference
between the snapshots for a web UI change (only when the state changed).
`_schedule_by_appliance_state` adds the timers it arms and cancels.

`Process(my_home, redis_gateway, records_kept)` writes them to
`home.redis.records.Nowhere` (a node keeping none) or to
`home.redis.records.Records`: the Redis streams `records:deliveries` (every
record) and `records:changes` (a state with another VALUE, or a value of a
single-state type such as a thermometer). A record's id is its entries' id;
the streams keep `records_days` days (7 by default, `[project]` section of the
ini), trimmed on each write. A record that can't be written is logged, and the
delivery goes on.

Not recorded: the echo filters' disabling and re-enabling of events
(`disable_events`, `enable_events`), which deliver nothing.

## Lifecycle

```python
process = Process(my_home, redis_gateway, records_kept)
process.add(knx_gateway)   # repeat for each protocol
process.run(scheduler)     # blocks until KeyboardInterrupt
```

`run()` obtains the event loop, calls `create_tasks()` (which creates the `_run`
task and one task per protocol gateway), starts the scheduler via
`loop.call_soon(scheduler.start)`, then connects the Redis gateway and enters
`loop.run_forever()`.  On `KeyboardInterrupt` it disconnects all gateways and
closes the loop.

## Key invariants

* **One queue, one consumer.** All APScheduler-generated events flow through
  `_queue` and are processed sequentially by `_run`.  This eliminates data
  races between timed events.

* **A protocol message is applied once to each performer listening to it,**
  however many groups the performer is in (each performer is a group of its
  own too).

* **Protocol events are processed outside the queue.** `_on_protocol_event` runs
  directly in the gateway callback, so a KNX telegram is reflected in the state
  and sent to Redis before any pending queue items are processed.

* **Redis is the source of truth for remote nodes.** When `_run` calls
  `redis_gateway.on_performer_updated_by_process`, the gateway serialises the
  appliance state and publishes it so every other node can synchronise.

* **All events come from outside the dispatch loop.** Every state machine
  transition happens through events that arrive from the protocol bus,
  APScheduler, or Redis.  State-based scheduler triggers (including
  `state.entering.disable_events.Trigger`) are always queued for `_run` to
  process after the current dispatch completes.  This ensures every transition
  is visible to `_schedule_by_appliance_state`, saved to Redis, and observable
  by `_on_appliance_updated_by_redis` — which is the path that sends bus
  commands for trigger-less performers.

* **1-second writer timeout on every bus send.** All three dispatch paths
  (`_run`, `_update_performers_by_protocol_trigger`, `_on_appliance_updated_by_redis`,
  `_on_performer_updated_by_redis`) wrap each protocol writer call in
  `asyncio.wait_for(..., timeout=1.0)` and catch the resulting exception
  per-writer.  A stalled gateway therefore blocks its own writer for at most
  one second and never prevents other gateways from sending.
