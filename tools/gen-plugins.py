#!/usr/bin/env python3
"""Generate dist/plugins.json from pyproject.toml's entry-point table.

Inputs:
  - pyproject.toml's `[project.entry-points."m_cli.plugins"]` table.
    Each `name = "module:callable"` line registers one plugin that
    m-cli walks at startup (see m-cli/docs/plugin-development.md).

Output:
  - dist/plugins.json — a deterministic enumeration of those plugins
    for the org-level AI-discoverability catalog. Schema:

        {
          "schema_version": "1",
          "plugins": [
            {
              "name": "<entry-point name>",
              "module": "<entry-point value>",
              "registered_by": "m_cli.plugins"
            },
            ...
          ]
        }

Determinism:
  - plugins sorted by `name`, 2-space indent, sorted JSON keys,
    trailing newline. Running twice on an unchanged pyproject.toml
    must produce byte-identical output. CI's `make check-manifest`
    gates on this.

Engine-free: stdlib only (uses `tomllib`, Python 3.11+).
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

SCHEMA_VERSION = "1"
ENTRY_POINT_GROUP = "m_cli.plugins"


def load_plugins(pyproject_path: Path) -> list[dict[str, str]]:
    """Extract the m_cli.plugins entry-point table from pyproject.toml."""
    with pyproject_path.open("rb") as f:
        data = tomllib.load(f)

    entry_points = (
        data.get("project", {}).get("entry-points", {}).get(ENTRY_POINT_GROUP, {})
    )

    plugins = [
        {
            "name": name,
            "module": module,
            "registered_by": ENTRY_POINT_GROUP,
        }
        for name, module in sorted(entry_points.items())
    ]
    return plugins


def build_payload(plugins: list[dict[str, str]]) -> dict:
    """Wrap the plugin list in the schema-versioned envelope."""
    payload: dict = {
        "schema_version": SCHEMA_VERSION,
        "plugins": plugins,
    }
    if not plugins:
        payload["_comment"] = (
            f"No entries under [project.entry-points.\"{ENTRY_POINT_GROUP}\"] "
            "in pyproject.toml."
        )
    return payload


def write_json(path: Path, payload: dict) -> None:
    """Deterministic JSON write — sorted keys, 2-space indent, trailing newline."""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    path.write_text(body, encoding="utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repo root (defaults to the parent of tools/).",
    )
    args = parser.parse_args(argv[1:])

    pyproject_path = args.root / "pyproject.toml"
    if not pyproject_path.exists():
        print(f"ERROR: {pyproject_path} not found", file=sys.stderr)
        return 1

    plugins = load_plugins(pyproject_path)
    payload = build_payload(plugins)

    out = args.root / "dist" / "plugins.json"
    write_json(out, payload)

    print(f"wrote {out.relative_to(args.root)} ({len(plugins)} plugin(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
