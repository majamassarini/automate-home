# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``homectl graph appliance NAME``: the events flowing through one
appliance, as a graph. ``homectl graph type NAME``: an appliance type's
states and transitions (:class:`StateGraph`).

Edges go sender → event → appliance → commands:

- a sender (a performer's protocol trigger, or a schedule through a group
  or a performer) sends an event; the edge says when (``60 s after
  'pulsante' fires``, ``on entering 'Fade In'``), its value, and its place
  when the delivery has more than one event (the last one wins);
- the event reaches the appliance; the edge says what it does there: the
  changes of state, from the type's contract, or the property it sets;
- the appliance runs the commands of its performers;
- its protocol triggers start schedules, which send events to appliances
  (its own or others).

An edge with a mistake (:mod:`home.explain.flow`) is marked with ``!``, and
drawn red. ``-o text`` is a tree, ``-o mermaid`` a Mermaid flowchart and
``-o dot`` a Graphviz graph.
"""

import argparse
import enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, TextIO, Tuple

from home.cli import built, target
from home.explain.events import event_name, event_type, short
from home.cli.flow import finding_text, sender_text
from home.explain import flow
from home.explain.contracts import contract_of
from home.configuration.resource import Appliance

FORMATS = ("text", "mermaid", "dot")
KINDS = ("appliance", "type")


class Kind(enum.Enum):
    SENDER = "sender"
    EVENT = "event"
    APPLIANCE = "appliance"
    COMMANDS = "commands"
    STARTED = "started"
    REACHED = "reached"


# Each kind of node has its own id prefix: s1, e1, a1, …
PREFIXES = {
    Kind.SENDER: "s",
    Kind.EVENT: "e",
    Kind.APPLIANCE: "a",
    Kind.COMMANDS: "c",
    Kind.STARTED: "t",
    Kind.REACHED: "r",
}


@dataclass(frozen=True)
class Node:
    id: str
    kind: Kind
    label: str


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    label: str
    findings: Tuple[str, ...] = ()


@dataclass
class ApplianceGraph:
    """The nodes and edges around one appliance, in the order they are
    met."""

    appliance: Appliance
    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)

    def node(self, kind: Kind, label: str) -> str:
        """The id of the node of that kind and label, added if new."""
        for found in self.nodes:
            if found.kind is kind and found.label == label:
                return found.id
        node_id = "{}{}".format(
            PREFIXES[kind], sum(1 for n in self.nodes if n.kind is kind) + 1
        )
        self.nodes.append(Node(node_id, kind, label))
        return node_id

    def edge(self, edge: Edge) -> None:
        """Add an edge, or merge it into the one between the same nodes:
        their labels and findings, each once."""
        for number, found in enumerate(self.edges):
            if (found.source, found.target) == (edge.source, edge.target):
                self.edges[number] = Edge(
                    found.source,
                    found.target,
                    ", ".join(
                        _unique(
                            found.label.split(", ") + edge.label.split(", ")
                        )
                    ),
                    tuple(_unique(list(found.findings) + list(edge.findings))),
                )
                return
        self.edges.append(edge)

    def label(self, node_id: str) -> str:
        return next(n.label for n in self.nodes if n.id == node_id)

    def kind(self, node_id: str) -> Kind:
        return next(n.kind for n in self.nodes if n.id == node_id)

    @classmethod
    def of(cls, graph: flow.Graph, appliance: Appliance) -> "ApplianceGraph":
        """
        >>> from home.tests.cli.test_flow import built_example
        >>> graph = flow.Graph(built_example())
        >>> light = graph.to("luce bagno")[0].appliance
        >>> found = ApplianceGraph.of(graph, light)
        >>> for edge in found.edges[:3]:
        ...     print(found.label(edge.source), "->", found.label(edge.target),
        ...         repr(edge.label))
        performer 'pulsante bagno' (home.tests.configuration.test_build.Trigger test.switch) -> forced.On ''
        forced.On -> luce bagno (light) 'Off -> Forced On, Forced Off -> Off, Forced Off -> On'
        schedule 'sera' (cron, through 'luci') -> forced.Off ''
        """
        found = cls(appliance)
        kind = appliance.type
        center = found.node(
            Kind.APPLIANCE, "{} ({})".format(appliance.name, kind)
        )
        for sent in graph.to(appliance.name):
            sender = found.node(Kind.SENDER, sender_text(sent.sender))
            for number, event in enumerate(sent.events):
                name = short(event_name(event), kind)
                event_node = found.node(Kind.EVENT, name)
                found.edge(
                    Edge(
                        sender,
                        event_node,
                        _sent(sent, event, number),
                        tuple(
                            finding_text(f)
                            for f in graph.findings(sent, event)
                        ),
                    )
                )
                found.edge(
                    Edge(
                        event_node, center, _reaction(graph, appliance, event)
                    )
                )
        for performer, commands in graph.commands(appliance.name):
            found.edge(
                Edge(
                    center,
                    found.node(
                        Kind.COMMANDS,
                        "{}: {}".format(performer.name, ", ".join(commands)),
                    ),
                    "runs",
                )
            )
        for sent in graph.started_by(appliance.name):
            started = found.node(Kind.STARTED, sender_text(sent.sender))
            found.edge(Edge(center, started, "starts"))
            reached = found.node(
                Kind.REACHED,
                "{} ({})".format(sent.appliance.name, sent.appliance.type),
            )
            if reached != center:
                found.edge(
                    Edge(
                        started,
                        reached,
                        ", ".join(sent.names(sent.appliance.type)),
                    )
                )
        return found


def _unique(words: List[str]) -> List[str]:
    """
    >>> _unique(["= 30", "", "= 40", "= 30"])
    ['= 30', '= 40']
    """
    found: List[str] = []
    for word in words:
        if word and word not in found:
            found.append(word)
    return found


def _sent(sent: flow.Flow, event: Any, number: int) -> str:
    """What the edge from a sender to an event says: its place in the
    delivery when it has more than one event, its value, and what is
    done with it when it isn't notified."""
    words = []
    if len(sent.events) > 1:
        words.append("{} of {}".format(number + 1, len(sent.events)))
    if not isinstance(event, enum.Enum) and hasattr(event, "value"):
        words.append("= {}".format(event.value))
    if sent.action is not flow.Action.NOTIFY:
        words.append(sent.action.name.lower() + "s it")
    return ", ".join(words)


def _reaction(graph: flow.Graph, appliance: Appliance, event: Any) -> str:
    """What the event does to the appliance: the changes of state it
    causes, the property it sets, the states keeping it, or nothing."""
    changes = graph.reaction(appliance, event)
    if changes:
        return ", ".join(
            "{} -> {}".format(t.source, t.target) for t in changes
        )
    found_contract = contract_of(appliance.type)
    if found_contract is None:
        return ""
    sent = event_type(event)
    properties: Dict[str, List[str]] = {}
    for state in found_contract.states.values():
        for attribute, backing in state.attributes.items():
            if backing == sent:
                properties.setdefault(attribute, []).append(state.name)
    if properties:
        return "; ".join(
            "the {} of {}".format(attribute, ", ".join(states))
            for attribute, states in properties.items()
        )
    if any(sent in state.stores for state in found_contract.states.values()):
        return "kept"
    return "ignored"


def text(found: ApplianceGraph) -> str:
    """
    The graph as a tree: the appliance, each event with what it does and
    its senders, the commands, and what it starts.

    >>> from home.tests.cli.test_flow import built_example
    >>> graph = flow.Graph(built_example())
    >>> player = graph.to("Sonos Bagno")[0].appliance
    >>> print(text(ApplianceGraph.of(graph, player)), end="")
    Sonos Bagno (sound.player)
      volume: the volume of Off, Forced Circadian Rhythm, Forced On, Forced Off, Greeting
        <- schedule 'volume assonnato' (state.entering, through 'comando sonos', on entering 'Sleepy Forced On'): = 8
           ! in 'Sleepy Forced On' the volume comes from sleepy_volume, not volume
      runs: comando sonos: home.tests.configuration.test_build.Command
    """
    center = next(n for n in found.nodes if n.kind is Kind.APPLIANCE)
    lines = [center.label]
    for node in found.nodes:
        if node.kind is not Kind.EVENT:
            continue
        [reaction] = [e for e in found.edges if e.source == node.id] or [
            Edge(node.id, center.id, "")
        ]
        lines.append("  {}: {}".format(node.label, reaction.label or "-"))
        for edge in found.edges:
            if edge.target != node.id:
                continue
            sender = found.label(edge.source)
            lines.append(
                "    <- {}{}".format(
                    sender, ": " + edge.label if edge.label else ""
                )
            )
            for finding in edge.findings:
                lines.append("       ! " + finding)
    for edge in found.edges:
        if edge.source != center.id:
            continue
        if found.kind(edge.target) is Kind.COMMANDS:
            lines.append("  runs: " + found.label(edge.target))
        else:
            reached = [e for e in found.edges if e.source == edge.target]
            lines.append(
                "  starts: {}{}".format(
                    found.label(edge.target),
                    "".join(
                        " -> {}: {}".format(found.label(e.target), e.label)
                        for e in reached
                    ),
                )
            )
    return "\n".join(lines) + "\n"


MERMAID_SHAPES = {
    Kind.SENDER: '{}["{}"]',
    Kind.EVENT: '{}(["{}"])',
    Kind.APPLIANCE: '{}[["{}"]]',
    Kind.COMMANDS: '{}[/"{}"/]',
    Kind.STARTED: '{}["{}"]',
    Kind.REACHED: '{}[["{}"]]',
}


def _mermaid_text(words: str) -> str:
    """
    >>> _mermaid_text("schedule 'a \\"b\\"' <x>")
    "schedule 'a #quot;b#quot;' #lt;x#gt;"
    """
    return (
        words.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")
    )


def mermaid(found: ApplianceGraph) -> str:
    """
    The graph as a Mermaid flowchart, left to right. Edges with a mistake
    are red.

    >>> from home.tests.cli.test_flow import built_example
    >>> graph = flow.Graph(built_example())
    >>> player = graph.to("Sonos Bagno")[0].appliance
    >>> print(mermaid(ApplianceGraph.of(graph, player)), end="")
    flowchart LR
      a1[["Sonos Bagno (sound.player)"]]
      s1["schedule 'volume assonnato' (state.entering, through 'comando sonos', on entering 'Sleepy Forced On')"]
      e1(["volume"])
      c1[/"comando sonos: home.tests.configuration.test_build.Command"/]
      s1 -->|"= 8 ! in 'Sleepy Forced On' the volume comes from sleepy_volume, not volume"| e1
      e1 -->|"the volume of Off, Forced Circadian Rhythm, Forced On, Forced Off, Greeting"| a1
      a1 -->|"runs"| c1
      linkStyle 0 stroke:red,color:red
    """
    lines = ["flowchart LR"]
    for node in found.nodes:
        lines.append(
            "  "
            + MERMAID_SHAPES[node.kind].format(
                node.id, _mermaid_text(node.label)
            )
        )
    red = []
    for number, edge in enumerate(found.edges):
        label = " ".join(
            [edge.label] + ["! " + finding for finding in edge.findings]
        ).strip()
        arrow = '-->|"{}"|'.format(_mermaid_text(label)) if label else "-->"
        lines.append("  {} {} {}".format(edge.source, arrow, edge.target))
        if edge.findings:
            red.append(str(number))
    if red:
        lines.append(
            "  linkStyle {} stroke:red,color:red".format(",".join(red))
        )
    return "\n".join(lines) + "\n"


DOT_SHAPES = {
    Kind.SENDER: "box",
    Kind.EVENT: "ellipse",
    Kind.APPLIANCE: "box3d",
    Kind.COMMANDS: "component",
    Kind.STARTED: "box",
    Kind.REACHED: "box3d",
}


def _dot_text(words: str) -> str:
    r"""
    >>> print(_dot_text('schedule "a"\\b'))
    "schedule \"a\"\\b"
    """
    return '"{}"'.format(words.replace("\\", "\\\\").replace('"', '\\"'))


def dot(found: ApplianceGraph) -> str:
    """
    The graph for Graphviz, left to right. Edges with a mistake are red.

    >>> from home.tests.cli.test_flow import built_example
    >>> graph = flow.Graph(built_example())
    >>> player = graph.to("Sonos Bagno")[0].appliance
    >>> print(dot(ApplianceGraph.of(graph, player)), end="")
    digraph "Sonos Bagno" {
      rankdir=LR;
      a1 [shape=box3d, label="Sonos Bagno (sound.player)"];
      s1 [shape=box, label="schedule 'volume assonnato' (state.entering, through 'comando sonos', on entering 'Sleepy Forced On')"];
      e1 [shape=ellipse, label="volume"];
      c1 [shape=component, label="comando sonos: home.tests.configuration.test_build.Command"];
      s1 -> e1 [label="= 8\\n! in 'Sleepy Forced On' the volume comes from sleepy_volume, not volume", color=red, fontcolor=red];
      e1 -> a1 [label="the volume of Off, Forced Circadian Rhythm, Forced On, Forced Off, Greeting"];
      a1 -> c1 [label="runs"];
    }
    """
    lines = [
        "digraph {} {{".format(_dot_text(found.appliance.name)),
        "  rankdir=LR;",
    ]
    for node in found.nodes:
        lines.append(
            "  {} [shape={}, label={}];".format(
                node.id, DOT_SHAPES[node.kind], _dot_text(node.label)
            )
        )
    for edge in found.edges:
        label = "\n".join(
            ([edge.label] if edge.label else [])
            + ["! " + finding for finding in edge.findings]
        )
        attributes = []
        if label:
            attributes.append(
                "label={}".format(_dot_text(label).replace("\n", "\\n"))
            )
        if edge.findings:
            attributes.extend(["color=red", "fontcolor=red"])
        lines.append(
            "  {} -> {}{};".format(
                edge.source,
                edge.target,
                " [{}]".format(", ".join(attributes)) if attributes else "",
            )
        )
    lines.append("}")
    return "\n".join(lines) + "\n"


RENDERERS = {"text": text, "mermaid": mermaid, "dot": dot}


@dataclass(frozen=True)
class StateEdge:
    source: str
    target: str
    events: Tuple[str, ...]

    @property
    def label(self) -> str:
        return ", ".join(self.events)


@dataclass
class StateGraph:
    """
    An appliance type's state machine, from its contract
    (:mod:`home.appliance.contract`): its states and the transitions
    observed between them, the events of the transitions between two
    states on one edge, named as for that type (``forced.On``).

    It needs no configuration: it is the same for every appliance of the
    type.

    >>> light = StateGraph.of("light")
    >>> light.initial, light.states
    ('Off', ['Off', 'Forced On', 'On', 'Forced Off'])
    >>> for edge in light.edges[:3]:
    ...     print(edge.source, "->", edge.target, ":", edge.label)
    Off -> Forced On : forced.On
    Off -> On : courtesy.On, sun.brightness.DeepDark
    Forced On -> Off : forced.Not, forced.Off
    """

    type: str
    initial: str
    states: List[str]
    edges: List[StateEdge]

    @classmethod
    def of(cls, type_name: str) -> Optional["StateGraph"]:
        """The graph of a type, by name, or None when there's no such
        type.

        >>> print(StateGraph.of("lamp"))
        None
        """
        found = contract_of(type_name)
        if found is None:
            return None
        events: Dict[Tuple[str, str], List[str]] = {}
        for transition in found.transitions:
            names = events.setdefault(
                (transition.source, transition.target), []
            )
            name = short(transition.event, type_name)
            if name not in names:
                names.append(name)
        return cls(
            type_name,
            found.initial,
            list(found.states),
            [
                StateEdge(source, target, tuple(sorted(names)))
                for (source, target), names in events.items()
            ],
        )

    def _id(self, state: str) -> str:
        return "s{}".format(self.states.index(state) + 1)

    def text(self) -> str:
        """
        Each state with where each event leads it.

        >>> print(StateGraph.of("sensor.motion").text(), end="")
        sensor.motion, initially Missed
          Missed -> Spotted: motion.Spotted
          Spotted -> Missed: motion.Missed
        """
        lines = ["{}, initially {}".format(self.type, self.initial)]
        for edge in self.edges:
            lines.append(
                "  {} -> {}: {}".format(edge.source, edge.target, edge.label)
            )
        return "\n".join(lines) + "\n"

    def mermaid(self) -> str:
        """
        A Mermaid state diagram.

        >>> print(StateGraph.of("sensor.motion").mermaid(), end="")
        stateDiagram-v2
          state "Missed" as s1
          state "Spotted" as s2
          [*] --> s1
          s1 --> s2 : motion.Spotted
          s2 --> s1 : motion.Missed
        """
        lines = ["stateDiagram-v2"]
        for state in self.states:
            lines.append(
                '  state "{}" as {}'.format(
                    _mermaid_text(state), self._id(state)
                )
            )
        lines.append("  [*] --> {}".format(self._id(self.initial)))
        for edge in self.edges:
            lines.append(
                "  {} --> {} : {}".format(
                    self._id(edge.source),
                    self._id(edge.target),
                    _mermaid_text(edge.label),
                )
            )
        return "\n".join(lines) + "\n"

    def dot(self) -> str:
        """
        A Graphviz graph.

        >>> print(StateGraph.of("sensor.motion").dot(), end="")
        digraph "sensor.motion" {
          rankdir=LR;
          start [shape=point];
          s1 [shape=box, style=rounded, label="Missed"];
          s2 [shape=box, style=rounded, label="Spotted"];
          start -> s1;
          s1 -> s2 [label="motion.Spotted"];
          s2 -> s1 [label="motion.Missed"];
        }
        """
        lines = [
            "digraph {} {{".format(_dot_text(self.type)),
            "  rankdir=LR;",
            "  start [shape=point];",
        ]
        for state in self.states:
            lines.append(
                "  {} [shape=box, style=rounded, label={}];".format(
                    self._id(state), _dot_text(state)
                )
            )
        lines.append("  start -> {};".format(self._id(self.initial)))
        for edge in self.edges:
            lines.append(
                "  {} -> {} [label={}];".format(
                    self._id(edge.source),
                    self._id(edge.target),
                    _dot_text(edge.label),
                )
            )
        lines.append("}")
        return "\n".join(lines) + "\n"


def add_parser(subparsers: Any, options: argparse.ArgumentParser) -> None:
    parser = subparsers.add_parser(
        "graph",
        parents=[options],
        help="the events flowing through an appliance, or a type's states, as a graph",
        description=__doc__.split("\n\n")[0].strip(),
    )
    parser.add_argument("kind", metavar="KIND", help=", ".join(KINDS))
    parser.add_argument("name", metavar="NAME")
    parser.add_argument("-o", "--output", choices=FORMATS, default="text")
    parser.set_defaults(run=run)


def run(arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    if arguments.kind not in KINDS:
        stderr.write(
            "error: can't graph {!r}, choose one of: {}\n".format(
                arguments.kind, ", ".join(KINDS)
            )
        )
        return 1
    if arguments.kind == "type":
        return _run_type(arguments, stdout, stderr)
    found = target.read_root(arguments, stderr)
    if found is None:
        return 1
    header, configuration, root = found
    appliance = configuration.appliance(arguments.name)
    if appliance is None:
        stderr.write(
            "error: appliance {!r} not found\n".format(arguments.name)
        )
        return 1
    graph = flow.Graph(built.build(configuration, root, stderr))
    rendered = RENDERERS[arguments.output](ApplianceGraph.of(graph, appliance))
    if arguments.output == "text":
        stdout.write("{}\n{}".format(header, rendered))
    else:
        comment = "%%" if arguments.output == "mermaid" else "//"
        stdout.write("{} {}\n{}".format(comment, header, rendered))
    return 0


def _run_type(
    arguments: argparse.Namespace, stdout: TextIO, stderr: TextIO
) -> int:
    """An appliance type's state machine: it comes from automate-home, so
    it reads no configuration and has no ``source:`` line."""
    found = StateGraph.of(arguments.name)
    if found is None:
        stderr.write(
            "error: appliance type {!r} not found\n".format(arguments.name)
        )
        return 1
    stdout.write(getattr(found, arguments.output)())
    return 0
