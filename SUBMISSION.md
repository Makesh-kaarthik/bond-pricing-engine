# Bond Pricing Engine — Submission

## Problem and approach

This project provides an auditable, deterministic engine for valuing fixed-rate bullet bonds. It accepts validated bond terms, contractual schedule rules and discount-curve data, then produces curve-based present value and separate yield-based analytics. A CLI evaluation runner consumes versioned JSON and emits deterministic machine-readable results.

## Architecture and methodology

Immutable Pydantic models validate instruments, schedules, curve nodes and results. Scheduling uses the selected day-count convention and supports regular and stub periods. Pricing discounts contractual cash flows with log-linear discount-factor interpolation. Yield pricing uses nominal annual yield compounded at coupon frequency. YTM uses adaptive bracketing and Decimal bisection; risk metrics use analytical Macaulay duration, modified duration and convexity formulas. Sensitivity reprices at one basis point and reports DV01. Elasticity uses midpoint arc elasticity from explicit observed price/quantity pairs.

## Invariants and edge handling

Financial arithmetic uses 34-digit Decimal precision, ROUND_HALF_EVEN and local context isolation. Dates, currencies, curve coverage, positive prices, yield lower bounds and cash-flow consistency are validated. Invalid evaluation cases remain identified with structured errors while valid cases continue. No binary float is accepted for financial inputs.

## Execution and performance

Reproducibility uses `uv.lock`: `uv sync --locked`, followed by `uv run --locked python -m bond_pricing`. The CLI is not a graphical UI or public batch API. The sample dataset is synthetic and illustrative. On Python 3.13.11 / Windows 11, fixed workloads with warm-ups and repeated `perf_counter()` samples measured YTM at 0.53180485 seconds before and 0.11034435 seconds after calculation-scoped cash-flow/time preparation, a 79.25% improvement. A separate original baseline run recorded 0.53171260 seconds. These figures are machine-specific.

## Trade-offs and limitations

Decimal arithmetic and immutable validation prioritize auditability over raw throughput. The YTM solver remains calculation-scoped and avoids global caches. The project does not support accrued interest, business-day calendars, floating-rate, amortizing, callable or puttable bonds, embedded options, demand forecasting or parallel batch execution.

## AI assistance audit

An AI-assisted implementation initially mishandled a long-stub schedule by merging an adjacent regular period even when there was no genuine stub. Regression tests exposed the issue. The scheduling logic was corrected to detect an actual stub before merging, and tests verified that regular schedules remained unchanged. Separately, a precision defect allowed cash-flow validation arithmetic outside the required local Decimal context; this was corrected with isolated 34-digit arithmetic and context-preservation regression tests. The final suite contains 167 passing tests, including integration, edge and invariant coverage.
