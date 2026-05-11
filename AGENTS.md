---
# Machine-readable project descriptor.
name: m-cli-extras
kind: [tool, plugin-host]
status: active
languages: [python]

distribution:
  pypi: null                                  # not yet on PyPI
  github: m-dev-tools/m-cli-extras

location: ~/m-dev-tools/m-cli-extras

exposes:
  plugins:        "dist/plugins.json"         # generated from pyproject's entry-point table
  pyproject_toml: "pyproject.toml"            # the canonical entry-point declaration
  entry_point_group: "m_cli.plugins"          # what m-cli walks at startup

consumes:
  formats: []
  services: []

companions:
  - project: m-cli
    relation: "consumer of this plugin group — m-cli walks the `m_cli.plugins` entry-point group at startup and registers each plugin's `register(subparsers)` as an `m <name>` subcommand"
  - project: tree-sitter-m
    relation: "indirect runtime dep — the `corpus-stats` plugin imports `m_cli.parse` which uses tree-sitter-m for label counting"

incompatibilities:
  - "Not a CLI. m-cli-extras is a plugin host package; the entry point is `m <name>`, not `m-cli-extras <name>`."
  - "Not a vendor of m-cli core subcommands. `fmt` / `lint` / `test` / `coverage` / `doc` belong to m-cli core — don't reimplement them here."
  - "Not a substitute for m-stdlib. Plugins that need M-side primitives should call STD* routines, not bundle their own."

docs:
  primary: README.md
---

# m-cli-extras — Claude project context

Python plugin host for m-cli. Each plugin registers via the
`m_cli.plugins` entry-point group; m-cli walks the group at startup
and exposes every registered plugin as an `m <name>` subcommand.

## What this is

- A Python package (`m_cli_extras`) shipping out-of-tree m-cli
  subcommands.
- An entry-point table in `pyproject.toml` under
  `[project.entry-points."m_cli.plugins"]` — one line per plugin,
  pointing at a `register(subparsers)` callable.
- A `dist/plugins.json` enumerating the registered plugins for the
  org-level AI-discoverability catalog (deterministic regen from
  `pyproject.toml`).
- Today's shipped plugin: `corpus-stats` — walks a directory of `.m`
  files and reports file / line / label / parse-error counts.

## What this is NOT

- A CLI of its own. The user-facing entry point is `m <name>`; m-cli
  is the only CLI in this corner of the ecosystem.
- A vendor of m-cli core subcommands. The canonical five
  (`fmt`/`lint`/`test`/`coverage`/`doc`) live in m-cli and stay
  there; m-cli-extras is the bucket for niche / opinionated /
  third-party-flavored utilities that shouldn't bloat core.
- A standalone runtime. m-cli-extras is useless without m-cli
  installed (it depends on `m_cli.parse`, `argparse` wiring, the
  plugin discovery walk).

## Setup

```bash
git clone https://github.com/m-dev-tools/m-cli-extras
cd m-cli-extras
uv sync --extra dev
```

`pyproject.toml` declares m-cli as a sibling path-dep
(`tool.uv.sources.m-cli = { path = "../m-cli", editable = true }`),
so a sibling checkout of m-cli is required for dev installs. The
CI workflow clones it alongside this repo before `uv sync`.

## Test

```bash
make test                  # pytest, exits 0 on green
make check                 # ruff + mypy + pytest --cov (full pre-commit gate)
```

The test suite drives the plugin's `register(subparsers)` callable
against a fresh `argparse.ArgumentParser` per test — no install
required, no m-cli runtime needed at test time beyond the import
boundary.

## Build / generate

```bash
make manifest              # regenerate dist/plugins.json from pyproject.toml
```

`tools/gen-plugins.py` reads `[project.entry-points."m_cli.plugins"]`
out of `pyproject.toml` and emits a deterministic
`dist/plugins.json` listing each registered plugin. Re-running on an
unchanged `pyproject.toml` must produce byte-identical output; CI's
`make check-manifest` gates on this.

When you add a new plugin to the entry-point table, run `make
manifest` and commit the regenerated `dist/plugins.json` in the same
change. The CI drift gate will reject a PR that updates
`pyproject.toml` without the matching `dist/` regen.

## Verify

The `verification_commands` declared in `dist/repo.meta.json`:

```bash
make manifest              # regenerate
make check-manifest        # drift gate: regen + git diff dist/ + schema check
make test                  # pytest
```

Plus the cross-repo guardrail:

```bash
make check-docs-prose      # docs/ holds only prose (this repo has no docs/ today)
```

## Guardrails

- **Do not hand-edit `dist/plugins.json`.** It is a pipeline output of
  `tools/gen-plugins.py` over `pyproject.toml`'s entry-point table.
  The CI drift gate will reject any direct edit. Add plugins by
  editing `[project.entry-points."m_cli.plugins"]`, then `make
  manifest`.
- **New plugins ship as their own subdirectory / module.** Each plugin
  lives at `src/m_cli_extras/<name>/` with its own `register()` in
  `cli.py` and its own test module at `tests/test_<name>.py`. Don't
  cross-import between plugins — they're meant to be independently
  extractable.
- **m-stdlib has architectural priority over m-cli-extras.** If a
  plugin needs an M-side primitive (JSON, dates, regex, assertion
  plumbing), propose adding it to `m-stdlib` first. Don't bundle ad
  hoc M code under `src/` to work around a missing stdlib module.
- **Don't reimplement m-cli core.** `fmt`/`lint`/`test`/`coverage`/
  `doc` are core subcommands and belong to m-cli. m-cli-extras is for
  utilities that don't fit the core five and that wouldn't pay rent
  in every install.
- **The entry-point group name is contract.** `m_cli.plugins` is what
  m-cli walks at startup. Renaming it is a breaking change requiring
  a coordinated update in m-cli (the consumer) and in any third-party
  plugin packages.
- **Do not hand-edit `dist/repo.meta.json` `verified_on` to a future
  date.** The org smoke test rejects manifests older than 90 days;
  bump the date only when the manifest changes materially (new
  exposed payload, role change, license change).
