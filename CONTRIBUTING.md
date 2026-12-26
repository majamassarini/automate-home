<!--
SPDX-FileCopyrightText: 2026 Maja Massarini
SPDX-License-Identifier: AGPL-3.0-only
-->

# Contributing to automate-home

Pull requests are welcome. Thank you for helping!

## Before your first pull request: the CLA

automate-home is published under the GNU Affero General Public License
v3 (`AGPL-3.0-only`), and may also be offered under a commercial license.
To make that possible, every contributor accepts the
[Contributor License Agreement](CLA.md) once:

- you keep the copyright in your work;
- you allow the maintainer to distribute it under the AGPL and under
  other licenses, including commercial ones;
- every version published under the AGPL stays available under it.

To accept it, tick the box "I agree to the Contributor License Agreement"
in your first pull request's description; the pull request template has
it. A pull request isn't merged without it. One acceptance covers all the
automate-home projects, and every later contribution.

## Making a change

- Open an issue first for anything bigger than a small fix, so we can
  agree on the approach.
- Every source file starts with an SPDX header (see the README's License
  section). A new file carries the year it was created.
- Run `pre-commit run --all-files`: it formats, lints, type-checks, runs
  the behaviour tests and checks the licence headers (`reuse lint`).
- Add tests for what you change: doctests next to the code, and behave
  scenarios in `home/features/` for appliance state machines.
- Keep commits small, with a message that says why.

## Reviewing pull requests

- Never check out, run, or point an AI tool at an untrusted pull request:
  hooks in `.claude/` run code as soon as the tool opens it. Read it on
  GitHub or with `gh pr diff`.
- Expand every collapsed diff before approving.
- Reject changes to `.claude/` and `.vscode/`.
- Changes to `.github/`, `.fullsend/`, `.devcontainer/` and
  `.pre-commit-config.yaml` need the maintainer's approval (CODEOWNERS);
  a new push cancels it.
- Approve outside contributors' workflow runs, and start `/fs-review`,
  only after reading the pull request.
