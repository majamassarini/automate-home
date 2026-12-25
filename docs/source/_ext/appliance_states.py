# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``.. appliance-states:: TYPE``: an appliance type's state diagram, made
from its contract when the documentation is built, so it always matches
the code. It is the diagram ``homectl graph type TYPE -o mermaid`` prints
(:class:`home.cli.graph.StateGraph`), drawn by ``sphinxcontrib-mermaid``.
"""

from docutils.statemachine import StringList
from docutils import nodes
from sphinx.util.docutils import SphinxDirective

from home.cli.graph import StateGraph


class ApplianceStates(SphinxDirective):
    required_arguments = 1

    def run(self):
        type_name = self.arguments[0]
        found = StateGraph.of(type_name)
        if found is None:
            raise self.error("no appliance type {!r}".format(type_name))
        lines = [
            "Its states, from ``homectl graph type {}``: an arrow means the"
            " event **can** lead from one state to the other, depending on"
            " the other events the appliance keeps.".format(type_name),
            "",
            ".. mermaid::",
            "",
        ] + ["   " + line for line in found.mermaid().splitlines()]
        container = nodes.container()
        self.state.nested_parse(
            StringList(lines, source=self.get_source_info()[0]),
            self.content_offset,
            container,
        )
        return container.children


def setup(app):
    app.add_directive("appliance-states", ApplianceStates)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
