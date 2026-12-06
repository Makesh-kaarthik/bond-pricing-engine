# Bond Pricing Engine

Deterministic, high-precision fixed-rate bond pricing and analytics in Python. The project is designed for auditable valuation, yield and risk calculations over contractual cash flows using `Decimal` arithmetic.

## Purpose

The engine prices fixed-rate bullet bonds from discount curves and evaluates yield-to-maturity, Macaulay duration, modified duration, convexity, finite-difference sensitivity, DV01, and explicitly supplied midpoint price elasticity observations.

## Architecture

- `instruments/` — immutable bond terms and coupon conventions.
- `scheduling/` — schedules, cash flows, day-count conventions and validation.
- `market_data/` — discount-curve nodes and log-linear discount-factor interpolation.
- `pricing/` — curve-based bond present value.
- `analytics/` — yield-based valuation, YTM solving, risk, sensitivity and elasticity.
- `engine/` — integration evaluation orchestration.
- `cli.py` — JSON evaluation command-line interface.

## Conventions

Financial calculations use 34-digit `Decimal` contexts with `ROUND_HALF_EVEN` and isolated local contexts. Yields are nominal annual rates compounded at coupon frequency, with `y > -m`. Day-count fractions come from the selected schedule rules. The engine does not calculate accrued interest, so yield-based model price is not labeled clean or dirty price.

Curve-based present value and yield-to-maturity model price are separate valuation paths. Duration, convexity and DV01 describe yield sensitivity; midpoint price elasticity is calculated only from observed price and quantity pairs and is never inferred from those risk measures.

## Setup and execution

Python 3.13 and the locked environment are required:

```powershell
uv sync --locked
uv run --locked python -m bond_pricing
```

The default command evaluates the illustrative synthetic dataset at `data/sample/evaluation_cases.json`. To select an input and write JSON output:

```powershell
uv run --locked python -m bond_pricing --input data/sample/evaluation_cases.json --output evaluation_results.json
```

The CLI supports `--input`, `--output`, and `--help`. Decimal financial values are serialized as strings. A malformed case is retained as a structured error; the process exits nonzero when any case fails. This runner is an integration harness, not a public batch-pricing API.

## Testing and benchmarks

```powershell
uv run --locked python -m pytest -q
uv run --locked ruff check .
uv run --locked python benchmarks/benchmark_pricing.py
uv run --locked python benchmarks/benchmark_analytics.py
```

The verified full suite contains 167 passing tests. WP06 measured YTM at 0.53180485 seconds before the calculation-scoped cash-flow preparation optimization and 0.11034435 seconds after it: a 79.25% improvement and 0.42146050-second reduction. The original baseline report also records 0.53171260 seconds from a separate run; these are distinct measurements. Benchmarks used Python 3.13.11 on Windows 11, fixed inputs, warm-ups, repeated `perf_counter()` samples and `tracemalloc`; results are machine-specific, not guarantees.

## Limitations

Supported instruments are fixed-rate bullet bonds. There is no accrued-interest/clean-price calculation, business-day calendar, floating-rate, amortizing, callable, puttable, embedded-option, demand-forecasting or public batch-pricing implementation. Sample data is deterministic illustrative data, not external market quotations.

## Repository

```text
src/bond_pricing/       package, pricing and analytics
data/sample/             evaluation input
tests/                   unit, invariant, integration and edge tests
docs/                    technical documentation
benchmarks/              reproducible benchmark scripts and reports
```
