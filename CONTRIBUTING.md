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
- Run `pre-commit run --all-files`: it formats, lints, type-checks, runs
  the behaviour tests and checks the licence headers (`reuse lint`).
- Add tests for what you change: doctests next to the code, and behave
  scenarios in `home/features/` for appliance state machines.
- Keep commits small, with a message that says why.

## Licence headers

automate-home follows the [REUSE](https://reuse.software) specification:
every source file starts with

```python
# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices
```

where the year is the one the file was created in. `REUSE.toml` covers the
files that can't carry a header (images, generated docs). `reuse lint`, and a
check that new files carry the year they were added, run in pre-commit and CI.

## Changes to CI and tool configuration

Changes to `.github/`, `.fullsend/`, `.devcontainer/` or
`.pre-commit-config.yaml` need the maintainer's review. Changes to
`.claude/` and `.vscode/` aren't accepted.
