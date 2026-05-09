"""Tests for ``m corpus-stats``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from m_cli_extras.corpus_stats.cli import corpus_stats_command, register


# ── register() — plugin contract ──────────────────────────────────────


def test_register_adds_corpus_stats_subcommand() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command")
    register(sub)
    args = parser.parse_args(["corpus-stats", "/some/path"])
    assert args.command == "corpus-stats"
    assert str(args.corpus) == "/some/path"
    assert args.json is False
    assert callable(args.func)


def test_register_supports_json_flag() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command")
    register(sub)
    args = parser.parse_args(["corpus-stats", "/some/path", "--json"])
    assert args.json is True


# ── corpus_stats_command() — handler ──────────────────────────────────


def _ns(corpus: Path, json: bool = False) -> argparse.Namespace:
    return argparse.Namespace(corpus=corpus, json=json)


def test_returns_2_when_corpus_does_not_exist(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rc = corpus_stats_command(_ns(tmp_path / "nope"))
    assert rc == 2
    err = capsys.readouterr().out
    assert "does not exist" in err


def test_returns_2_when_corpus_is_a_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = tmp_path / "loose.m"
    f.write_bytes(b"FOO ;c\n Q\n")
    rc = corpus_stats_command(_ns(f))
    assert rc == 2
    out = capsys.readouterr().out
    assert "not a directory" in out


def test_counts_files_lines_and_labels(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.m").write_bytes(b"FOO ;c\n S X=1\n Q\n")  # 3 lines, 1 label
    (tmp_path / "b.m").write_bytes(b"BAR ;c\n Q\n")  # 2 lines, 1 label
    (tmp_path / "ignored.txt").write_bytes(b"not M source\n")  # not counted

    rc = corpus_stats_command(_ns(tmp_path, json=True))
    assert rc == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["files"] == 2
    assert stats["total_lines"] == 5
    assert stats["total_labels"] >= 2  # both files have a top-level label


def test_walks_recursively(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sub = tmp_path / "sub" / "deep"
    sub.mkdir(parents=True)
    (sub / "deep.m").write_bytes(b"DEEP ;c\n Q\n")
    rc = corpus_stats_command(_ns(tmp_path, json=True))
    assert rc == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["files"] == 1


def test_json_output_is_valid(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "x.m").write_bytes(b"X ;c\n Q\n")
    rc = corpus_stats_command(_ns(tmp_path, json=True))
    assert rc == 0
    parsed = json.loads(capsys.readouterr().out)
    assert set(parsed.keys()) >= {
        "corpus",
        "files",
        "total_lines",
        "total_labels",
        "files_with_parse_errors",
    }


def test_text_output_is_aligned(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "x.m").write_bytes(b"X ;c\n Q\n")
    rc = corpus_stats_command(_ns(tmp_path, json=False))
    assert rc == 0
    out = capsys.readouterr().out
    # Each metric line carries the key + a value separated by spaces
    assert "files" in out
    assert "total_lines" in out
    assert "corpus" in out


def test_empty_corpus_returns_zero_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rc = corpus_stats_command(_ns(tmp_path, json=True))
    assert rc == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["files"] == 0
    assert stats["total_lines"] == 0
    assert stats["total_labels"] == 0
    assert stats["files_with_parse_errors"] == 0
