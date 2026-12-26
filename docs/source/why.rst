automate-home vs Home Assistant
###############################

A natural question is: *why not just do all of this in Home Assistant?*

Home Assistant is unmatched as a **device gateway**: it discovers and talks to an enormous
range of hardware, ships a polished UI, mobile app, dashboards and voice-assistant
integration — things this project would have to reinvent and would never do as well.
This is exactly why an `automate-home-assistant-plugin <https://github.com/majamassarini/automate-home-assistant-plugin>`_ exists: let Home
Assistant be the gateway to the device world, and let *Appliances* be the **behaviour**
on top of it.

Where this project shines, by contrast, is in modelling **genuinely stateful appliance
behaviour** — the kind that reacts to several independent event sources (presence,
sleepiness, elapsed timers, user-forced commands, device echoes) and needs to combine
them into a small number of *explicit, named states*. Two things make this tractable
here in a way that plain Home Assistant automations make hard:

- **Reuse through real class hierarchies.** An *Appliance* type — say
  ``sound.player.Appliance`` — is written **once**: its states, its transitions, its
  guards. Every physical instance reuses that exact same, already-debugged logic; only
  the *wiring* to the physical device (performers, protocol commands/triggers) is
  per-instance. In a pure Home Assistant setup that same behaviour would have to be
  either copy-pasted per device in YAML, or hand-rolled into a templated *blueprint* —
  a far weaker reuse mechanism than class inheritance, and one that mixes behaviour and
  wiring back together.

- **Behaviour-driven tests as a regression net.** Every *Appliance* state and transition
  is covered by behave scenarios (``home/features/``) — hundreds of scenarios that run in
  seconds and pin down exactly how the appliance reacts to every event in every state.
  This is what let real, subtle bugs surface and get fixed with confidence while
  developing the sound player's *Sleepy Forced On* state: a stale-event replay that
  spuriously re-triggered a fade-in on unforce, and a device-echo race where the
  appliance bounced itself back to *Off* milliseconds after entering the new state.
  Both are the kind of timing- and ordering-sensitive bugs that are painful to even
  *notice*, let alone fix and keep fixed, when the only way to test an automation is to
  poke a real device and watch what happens.

- **A richer vocabulary for reacting to raw bus data.** *Protocol Triggers* are a
  first-class, YAML-wireable concept here: you can react not just to a single message on
  the bus, but to *patterns* in a stream of them. In a real configuration this looks like:

    - ``protocol.mean.GreaterThan`` / ``LesserThan`` / ``InBetween`` — average a sensor's
      readings over a rolling window and fire only once the *mean* crosses a threshold,
      e.g. treating wind speed or outdoor light level as "strong"/"weak"/"in between" so a
      single noisy reading doesn't flip an appliance back and forth;
    - ``protocol.multi.Trigger`` — combine several independent triggers with
      positive/negative logic, e.g. turning four separate zone sensors into a single
      "this zone just became occupied/empty" event;
    - ``protocol.enum.Trigger`` — step through a small enum of events each time a message
      arrives, e.g. a wall button cycling through "next/previous user" so the same
      physical control drives different people's preferences;
    - ``protocol.timer.Trigger`` — fire a follow-up event some seconds after the original
      one, e.g. a "watch tv" scene that, once triggered, schedules the lights to switch
      off again later on its own.

  In a pure Home Assistant setup this kind of stream-level reasoning is integration-internal
  Python that users don't get to wire themselves; here it's an open, composable layer you
  can build new appliance behaviour on without writing a plugin.

- **One Appliance, several cooperating protocols, one coherent state.** Because an
  *Appliance* only knows *what* it should be (e.g. "the light should be on"), and the
  *Performer* layer is what maps that to actual protocol commands and reads protocol
  feedback back, a single *Appliance* can be wired to devices speaking entirely different
  protocols — say a bulb on one wireless protocol switched by a wall unit on a wired bus —
  and the end user still sees and interacts with **one** light, with one well-defined
  state. In a pure Home Assistant setup the unit of modelling is the *entity*, normally
  one per device/integration; presenting such a pair as a single coherent thing means
  hand-building a `group` or a templated entity (with its own scripts to reconcile both
  devices' states) and an automation to keep them in sync — the same
  assemble-it-yourself-and-hope-it-stays-in-sync pattern, now applied to *cross-protocol*
  composition rather than to a single device's behaviour, and just as exercised by the
  BDD suite as everything else.

In short: reach for Home Assistant (or its plugin here) for **connectivity** — discovering
and commanding devices, dashboards, notifications, voice. Reach for an *Appliance* when
the **behaviour** itself is the hard part: when you have several states, several event
sources, and edge cases worth getting right and keeping right over time.
