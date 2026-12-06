# Yubi Bond Pricing Engine

## Problem 1: High-Precision Bond Pricing Engine

This project provides deterministic, auditable valuation and analytics for fixed-rate bullet bonds. It uses `Decimal` arithmetic so contractual cash flows, discount factors, yields, and risk measures are reproducible without binary floating-point inputs.

Supported capabilities include curve-based present value, contractual cash-flow scheduling, YTM solving, price-from-yield, Macaulay and modified duration, convexity, DV01, finite-difference price sensitivity, and explicitly supplied midpoint price elasticity observations.

The supported instrument scope is fixed-rate bullet bonds. Accrued interest, clean/dirty price, business-day calendars, floating-rate, amortizing, callable, puttable, embedded-option, forecasting, and public batch-pricing features are outside the current implementation.

## Architecture and execution flow

```text
JSON document → CLI → evaluation engine → Bond / ScheduleRules / DiscountCurve
             → schedules and cash flows → curve pricing + yield analytics → JSON
```

- `instruments/` — immutable bond terms and coupon conventions.
- `scheduling/` — schedules, cash flows, day-count conventions, and validation.
- `market_data/` — supplied discount curves plus local NSE archive CSV ingestion.
- `pricing/` — curve-based bond present value.
- `analytics/` — yield, risk, sensitivity, and elasticity calculations.
- `engine/` — evaluation orchestration and structured case errors.
- `tests/` — unit, integration, invariant, and edge-case coverage.
- `docs/` and `benchmarks/` — technical documentation and reproducible measurements.

Financial calculations use isolated 34-digit `Decimal` contexts with `ROUND_HALF_EVEN`. Yields are nominal annual rates compounded at coupon frequency, with `y > -m`. Curve-based present value and yield-based model price are separate valuation paths.

## Market-data ingestion

The ingestion layer is local-file only. It supports the NSE Corporate Bond Clearing and Settlement archive CSV, preserving settlement date, source units, weighted-average measurements, raw source values, and provenance. It does not download data, provide a live feed, support the separate exchange-summary schema, or construct a corporate discount curve from sparse observations. SEBI and Bond Central are documented reference sources, not implemented providers. Public accessibility does not imply unrestricted redistribution permission.

## Installation and execution

Python 3.13 and the pinned `uv.lock` environment are required:

```powershell
uv sync --locked
uv run --locked python -m bond_pricing
```

The command above is the verified one-command evaluation entry point and reads `data/sample/evaluation_cases.json`. For explicit paths:

```powershell
uv run --locked python -m bond_pricing --input data/sample/evaluation_cases.json --output evaluation_results.json
uv run --locked python -m bond_pricing ingest --source nse-corporate-bonds --input data/raw/nse_report.csv --output data/processed/nse_observations.json
```

The evaluation CLI emits deterministic JSON, serializes financial decimals as strings, preserves independent malformed-case errors, and exits nonzero if any case fails. It is an integration harness, not a public batch-pricing API or GUI.

## Testing and benchmarks

```powershell
uv run --locked python -m pytest -q
uv run --locked ruff check .
uv run --locked python benchmarks/benchmark_pricing.py
uv run --locked python benchmarks/benchmark_analytics.py
```

The current verification run contains 175 passing tests, including the WP08A ingestion tests; this count is tied to the repository state and command shown above. Existing WP06 records measured YTM at 0.53180485 seconds before and 0.11034435 seconds after a calculation-scoped cash-flow preparation optimization, a 79.25% improvement. Measurements were machine-specific: Python 3.13.11 on Windows 11, fixed inputs, warm-ups, repeated `perf_counter()` samples, and `tracemalloc`.

Repository: https://github.com/Makesh-kaarthik/bond-pricing-engine.git
