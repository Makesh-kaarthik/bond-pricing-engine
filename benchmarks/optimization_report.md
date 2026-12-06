# WP06 optimization report

## Baseline

The baseline is recorded in [baseline.md](baseline.md). It was captured with fixed datasets, warm-ups, repeated `perf_counter()` samples, and `tracemalloc` measurements.

## Profiling findings

The representative analytics profile identified the following cumulative costs:

1. YTM solver calls `price_from_yield` 2,223 times in the profiled workload.
2. Each yield price rebuilds and validates the contractual schedule.
3. `year_fraction`, especially ACT/ACT ISDA segmentation, is repeatedly recalculated.
4. Decimal discounting remains a material cost but is required by the numerical contract.

## Optimization implemented

The YTM calculation now prepares the validated future contractual cash-flow amounts and their day-count year fractions once per solver invocation. Each subsequent yield iteration reuses that immutable calculation-scoped tuple and performs only yield-dependent Decimal discounting. The public API, schedule generation behavior, pricing formula, convergence rules, and context isolation are unchanged.

The source bottleneck was confirmed in `yield_analytics.py`: `_cashflows()` called `generate_schedule()` on every `price_from_yield()` evaluation, and each evaluation recalculated `year_fraction()` for every future payment.

## Before and after

Same Python 3.13.11 / Windows 11 environment, same fixed analytics benchmark, 2 warm-ups and 20 timed iterations:

| Operation | Before median | After median | Change |
|---|---:|---:|---:|
| YTM | 0.53180485 s | 0.11034435 s | 79.25% faster; 0.42146050 s reduction |
| Yield-based pricing | 0.00520245 s | 0.00533670 s | 2.58% slower |
| Risk metrics | 0.00534290 s | 0.00532635 s | 0.31% faster |
| Price sensitivity | 0.01623285 s | 0.01686335 s | 3.88% slower |

The YTM improvement is substantial and repeatable across the same benchmark methodology. The small single-call variations are within ordinary benchmark noise and reflect the added preparation helper; the optimization is intentionally scoped to repeated solver evaluations. Long quarterly pricing behavior remains governed by the unchanged pricing/scheduling path.

## Rejected or deferred ideas

- Replacing Decimal with float: rejected because it violates financial correctness.
- Adding a public batch API: deferred because no existing batch workload contract exists.
- Global mutable caching: rejected because it risks lifecycle, memory, and determinism issues.
- Multiprocessing/asynchronous execution: deferred because the baseline does not establish that coordination overhead would pay off.

## Correctness and verification

The full suite remains the correctness gate. The benchmark scripts validate representative outputs before timing. Focused analytics tests: 37 passed. Full suite: 143 passed. Ruff passed for the modified analytics implementation and benchmark files, and `git diff --check` passed.

## Remaining bottlenecks and WP07 recommendation

The main remaining cost is Decimal exponentiation and repeated analytics-specific pricing. A broader prepared representation shared by duration and sensitivity could be considered later, but only with the same calculation-scoped lifetime and numerical regression gates. No public batch API or global cache is recommended at this stage.
