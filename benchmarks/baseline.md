# WP06 baseline

Captured on 2026-12-06 using Python 3.13.11 on Windows 11, Intel64 Family 6 Model 183 Stepping 1. Benchmarks used 3 warm-ups and 30 timed iterations for pricing, and 2 warm-ups and 20 timed iterations for analytics. Timings are median seconds; throughput is calls per second. Peak memory is `tracemalloc` peak during one measured sample.

## Pricing baseline

| Scenario / operation | Median | Throughput | Peak |
|---|---:|---:|---:|
| short annual / schedule | 0.00019485 s | 5,132.15/s | 3.8 KiB |
| short annual / single pricing | 0.00034500 s | 2,898.55/s | 5.8 KiB |
| medium semiannual / schedule | 0.00121855 s | 820.65/s | 16.9 KiB |
| medium semiannual / single pricing | 0.00324555 s | 308.11/s | 30.3 KiB |
| long quarterly / schedule | 0.00923615 s | 108.27/s | 126.4 KiB |
| long quarterly / single pricing | 0.02484550 s | 40.25/s | 229.0 KiB |
| zero coupon / single pricing | 0.00318410 s | 314.06/s | 30.3 KiB |
| irregular stub / single pricing | 0.00327355 s | 305.48/s | 30.3 KiB |
| five distinct sequential prices | 0.03516795 s | 142.17 bonds/s | 252.6 KiB |

## Analytics baseline

The fixed medium-term semiannual bond used a validated target price of `1081.757231935108178821649971289628`.

| Operation | Median | Throughput | Peak |
|---|---:|---:|---:|
| yield-based pricing | 0.00520245 s | 192.22/s | 37.2 KiB |
| YTM | 0.53171260 s | 1.88/s | 382.5 KiB |
| risk metrics | 0.00534290 s | 187.16/s | 36.4 KiB |
| price sensitivity | 0.01623285 s | 61.60/s | 33.9 KiB |

## Observations

Cost scales with the number of contractual periods. YTM is the dominant workload by a wide margin because each iteration regenerates and validates the schedule and recomputes day-count fractions. The cProfile run showed `calculate_yield_to_maturity`, `price_from_yield`, `generate_schedule`, and `year_fraction` as the main cumulative-time consumers. The current repository has no public batch API; the sequential five-bond line is workload characterization only.

These are machine-specific baseline measurements, not universal performance claims. No production optimization was applied before this baseline was captured.
