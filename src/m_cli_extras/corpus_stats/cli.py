"""Implementation of ``m corpus-stats``.

Walks a directory of M source recursively and reports basic shape
metrics: file count, total source lines, top-level labels, and
parse-error count. Useful for sizing rule profiles, sanity-checking
corpus acquisition, and quick "how big is this codebase" answers.

Tree-sitter is used for label counting; if the parser isn't installed
or a file fails to parse, the file is recorded under
``files_with_parse_errors`` and otherwise treated as zero labels.
That way the command never silently swallows broken files but stays
useful even when the parser hits an edge case.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from m_cli import ParseError, parse


def _count_label_nodes(root) -> int:
    """Recursively count tree-sitter nodes typed ``label`` under ``root``.

    Cheap iterative DFS; no allocations beyond the explicit stack.
    """
    count = 0
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type == "label":
            count += 1
        stack.extend(node.children)
    return count


def register(subparsers) -> None:
    """Register the ``m corpus-stats`` subcommand on a dispatcher.

    Called by m-cli's plugin loader at startup; see
    ``m-cli/docs/plugin-development.md`` for the contract.
    """
    p = subparsers.add_parser(
        "corpus-stats",
        help="Walk an M corpus and report file / line / label counts",
        description=(
            "Walks a directory of .m files recursively and prints a "
            "compact summary: file count, total lines, top-level "
            "labels, and parse-error count. Use --json for a "
            "machine-readable form."
        ),
    )
    p.add_argument(
        "corpus",
        type=Path,
        help="Directory to walk (recursively). Non-.m files are ignored.",
    )
    p.add_argument(
        "--json",
        action="store_true",
        help="Emit the summary as JSON instead of the human-readable form.",
    )
    p.set_defaults(func=corpus_stats_command)


def corpus_stats_command(args: argparse.Namespace) -> int:
    """Handler for ``m corpus-stats``."""
    corpus: Path = args.corpus
    if not corpus.exists():
        print(f"error: corpus path does not exist: {corpus}")
        return 2
    if not corpus.is_dir():
        print(f"error: corpus path is not a directory: {corpus}")
        return 2

    files = sorted(corpus.rglob("*.m"))
    total_lines = 0
    total_labels = 0
    files_with_errors = 0

    for f in files:
        try:
            text = f.read_bytes()
        except OSError:
            files_with_errors += 1
            continue

        # Lines: simple newline count. M files typically end with a
        # newline; if a final line is missing one, we undercount by 1
        # — acceptable for a coarse metric.
        total_lines += text.count(b"\n")

        try:
            tree = parse(text)
        except (ParseError, Exception):  # noqa: BLE001 — never crash on a bad file
            files_with_errors += 1
            continue

        if tree.root_node.has_error:
            files_with_errors += 1

        # Tree-sitter-m's root node is `source_file`; labels can live
        # under intermediate `routine` / `definition` nodes, not just
        # direct root children. Walk the whole tree counting any node
        # typed `label` (the grammar's atomic label introducer).
        total_labels += _count_label_nodes(tree.root_node)

    stats = {
        "corpus": str(corpus),
        "files": len(files),
        "total_lines": total_lines,
        "total_labels": total_labels,
        "files_with_parse_errors": files_with_errors,
    }

    if args.json:
        print(json.dumps(stats, indent=2))
    else:
        for key in (
            "corpus",
            "files",
            "total_lines",
            "total_labels",
            "files_with_parse_errors",
        ):
            print(f"{key:30s}  {stats[key]}")

    return 0
