r"""Reproducible analytics benchmarks.

Run with: .\.venv\Scripts\python.exe benchmarks\benchmark_analytics.py
"""
import platform
import statistics
import time
import tracemalloc
from datetime import date
from decimal import Decimal

from bond_pricing.analytics import (
    calculate_price_sensitivity,
    calculate_risk_metrics,
    calculate_yield_to_maturity,
    price_from_yield,
)
from bond_pricing.instruments import Bond, CouponFrequency

WARMUPS = 2
ITERATIONS = 20


def make_bond():
    return Bond(identifier="ANALYTICS", face_value=Decimal(1000), coupon_rate=Decimal("0.05"),
        issue_date=date(2025, 1, 1), maturity_date=date(2035, 1, 1),
        coupon_frequency=CouponFrequency.SEMIANNUAL, currency="USD")


def measure(function):
    for _ in range(WARMUPS): function()
    samples = []
    tracemalloc.start()
    for _ in range(ITERATIONS):
        started = time.perf_counter(); function(); samples.append(time.perf_counter() - started)
    _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    return statistics.median(samples), statistics.mean(samples), min(samples), peak


def main():
    bond = make_bond(); valuation = bond.issue_date; known_yield = Decimal("0.04")
    target = price_from_yield(bond, valuation, known_yield)
    jobs = {
        "yield-pricing": lambda: price_from_yield(bond, valuation, known_yield),
        "ytm": lambda: calculate_yield_to_maturity(bond, valuation, target),
        "risk-metrics": lambda: calculate_risk_metrics(bond, valuation, known_yield),
        "price-sensitivity": lambda: calculate_price_sensitivity(bond, valuation, known_yield),
    }
    print(f"Python: {platform.python_version()} | OS: {platform.platform()}")
    print(f"warmups={WARMUPS}, iterations={ITERATIONS}; validated target={target}")
    for name, job in jobs.items():
        median, mean, minimum, peak = measure(job)
        print(f"{name:20} median={median:.8f}s mean={mean:.8f}s min={minimum:.8f}s throughput={1/median:.2f}/s peak={peak/1024:.1f}KiB")


if __name__ == "__main__":
    main()
