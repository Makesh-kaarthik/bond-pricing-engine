install:
	uv sync --locked

run:
	uv run --locked python -m bond_pricing

test:
	uv run --locked python -m pytest -q

lint:
	uv run --locked ruff check .

bench:
	uv run --locked python benchmarks/benchmark_pricing.py
	uv run --locked python benchmarks/benchmark_analytics.py
