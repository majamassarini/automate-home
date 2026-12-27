# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
``.. homectl-reference::``: every homectl command and subcommand, with the
help ``homectl COMMAND --help`` prints, made from homectl's own parser when
the documentation is built, so it always matches the code.
"""

import argparse
import os
from typing import List

from docutils import nodes
from docutils.statemachine import StringList
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import nested_parse_with_titles

from home.cli import parser


def subcommands(
    found: argparse.ArgumentParser,
) -> List[argparse.ArgumentParser]:
    """The parsers of a parser's subcommands, in the order --help lists them."""
    return [
        sub
        for action in found._actions
        if isinstance(action, argparse._SubParsersAction)
        for sub in action.choices.values()
    ]


def lines(found: argparse.ArgumentParser) -> List[str]:
    """A command's section: its name, then its help as a literal block."""
    title = found.prog
    help_lines = found.format_help().rstrip("\n").splitlines()
    text = [
        title,
        "^" * len(title),
        "",
        ".. code-block:: text",
        "",
    ] + ["    " + line if line else "" for line in help_lines]
    text.append("")
    for sub in subcommands(found):
        text += lines(sub)
    return text


class HomectlReference(SphinxDirective):
    def run(self):
        os.environ["COLUMNS"] = "79"
        text = []
        for command in subcommands(parser()):
            text += lines(command)
        container = nodes.section()
        nested_parse_with_titles(
            self.state,
            StringList(text, source=self.get_source_info()[0]),
            container,
        )
        return container.children


def setup(app):
    app.add_directive("homectl-reference", HomectlReference)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
