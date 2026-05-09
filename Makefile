.PHONY: install test lint format mypy cov check clean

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
