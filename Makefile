.PHONY: install test lint format mypy cov check clean manifest check-manifest check-docs-prose

PYTHON := .venv/bin/python
PYTEST := .venv/bin/pytest
RUFF   := .venv/bin/ruff
MYPY   := .venv/bin/mypy

install:
	uv sync --extra dev

test:
	$(PYTEST)

lint:
	$(RUFF) check src/ tests/

format:
	$(RUFF) format src/ tests/

mypy:
	$(MYPY) src/

cov:
	$(PYTEST) --cov --cov-report=term-missing

check: lint mypy cov

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache

# ── Phase-0 AI-discoverability contract ───────────────────────────────
#
# Tier-2 entry to the org catalog. See
# https://github.com/m-dev-tools/.github/blob/main/docs/AI-discoverability-plan.md
#
# `dist/plugins.json` is regenerated from pyproject.toml's
# `[project.entry-points."m_cli.plugins"]` table by tools/gen-plugins.py.
# Engine-free, stdlib-only — no uv / no venv required.

manifest:
	python3 tools/gen-plugins.py

# Phase-0 drift gate: regenerate, then assert the working tree is clean
# and that dist/repo.meta.json is well-formed with all exposes.* paths
# resolving on disk. Same shape as m-modern-corpus / m-stdlib / m-cli.
check-manifest: manifest
	@git diff --exit-code dist/ \
	  || { echo "ERROR: dist/ drift — run 'make manifest' and commit."; exit 1; }
	python3 tools/check-manifest.py

# Guardrail: docs/ holds only human-readable prose. Non-prose artifacts
# (data, output, metadata, examples) belong elsewhere. Same target name
# as the tier-1 repos so a contributor finds it predictable.
check-docs-prose:
	@if [ ! -d docs ]; then echo "check-docs-prose: no docs/ directory ✓"; exit 0; fi; \
	violations=$$(find docs -type f \
	    ! -name '*.md' ! -name '*.markdown' \
	    ! -name '*.png' ! -name '*.jpg' ! -name '*.jpeg' \
	    ! -name '*.gif' ! -name '*.svg' ! -name '*.webp' \
	    ! -name '.gitkeep'); \
	if [ -n "$$violations" ]; then \
	  echo "ERROR: non-prose files under docs/ — move to a top-level domain dir:" >&2; \
	  echo "$$violations" >&2; \
	  exit 1; \
	fi; \
	echo "check-docs-prose: docs/ is prose-only ✓"
