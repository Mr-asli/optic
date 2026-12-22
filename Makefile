.PHONY: install test lint format typecheck validate clean

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest

lint:
	ruff check src tests

format:
	ruff format src tests

typecheck:
	mypy src/optic_core

validate:
	optic-research validate examples/research.json

clean:
	python -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ['.pytest_cache', '.ruff_cache', 'build', 'dist']]"
