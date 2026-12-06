# Performance benchmarks

These benchmarks use only the Python standard library and fixed, validated datasets. Run them from the repository root:

```powershell
.\.venv\Scripts\python.exe benchmarks\benchmark_pricing.py
.\.venv\Scripts\python.exe benchmarks\benchmark_analytics.py
```

Each script performs warm-up calls, then records multiple `perf_counter()` samples and reports median, mean, minimum, throughput, and `tracemalloc` peak allocation. Dataset construction is outside timed functions. Results are machine-specific; compare before/after numbers only on the same machine and runtime configuration.

The repository has no public batch-pricing API. The `distinct-batch-like` pricing line measures a simple sequential list of individual calls for workload characterization only; it does not claim a batch API.
