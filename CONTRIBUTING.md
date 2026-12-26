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

## Changes to CI and tool configuration

A pull request that changes `.github/`, `.fullsend/`,
`.pre-commit-config.yaml`, `.devcontainer/`, `.claude/` or `.vscode/`
needs an extra review: its `sensitive-paths` check stays red until the
maintainer has reviewed it. Changes to `.claude/` and `.vscode/` aren't
accepted: the projects don't need them.

## Reviewing pull requests

For the maintainer and anyone reviewing, in every automate-home project.
Malicious pull requests target the reviewer and their tools, not only the
code.

- **Don't check out or run a pull request you don't trust, and don't point
  an AI tool at its branch.** A `.claude/settings.json` can define hooks
  that Claude Code runs by itself as soon as it opens the checkout: that is
  how some malware spreads. A known variant adds
  `"command": "node .claude/setup.mjs"`. Read the pull request on GitHub,
  or with `gh pr diff`.
- **Expand every collapsed diff**, including the files GitHub doesn't
  render (large, generated or binary ones). Don't approve what you haven't
  read.
- **Reject changes to `.claude/` and `.vscode/`** from contributors.
- **Scrutinise every change to CI and tool configuration:** `.github/`
  (workflows, templates, Dependabot), `.fullsend/`, `.devcontainer/` and
  `.pre-commit-config.yaml`, whose hooks run on every contributor's
  machine. Dependabot's and fullsend's pull requests too.
- **The `sensitive-paths` check** fails on a pull request that changes any
  of those paths, unless the maintainer opened it. Once you've reviewed it,
  add the label `paths-reviewed`; after a new push, remove the label and
  add it again. On the known malware above it fails whatever the label:
  report the pull request to GitHub and close it. The check reads the
  changes through GitHub's API and never runs the pull request's code.
- **Workflows of outside contributors' pull requests run only once the
  maintainer approves them** in the Actions tab. Approve them only after
  reading the pull request.
- **Start the fullsend agents (`/fs-review`, `/fs-triage`) only on a pull
  request whose `sensitive-paths` check is green, or that you've read.**
  They run in GitHub Actions, away from your computer, but with the agents'
  credentials.
