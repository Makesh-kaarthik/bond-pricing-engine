r"""Reproducible pricing and scheduling benchmarks.

Run with: .\.venv\Scripts\python.exe benchmarks\benchmark_pricing.py
"""
import os
import platform
import statistics
import time
import tracemalloc
from datetime import date
from decimal import Decimal

from bond_pricing.instruments import Bond, CouponFrequency
from bond_pricing.market_data import DiscountCurve, DiscountCurveNode
from bond_pricing.pricing import price_bond
from bond_pricing.scheduling import ScheduleRules, StubConvention, generate_schedule

WARMUPS = 3
ITERATIONS = 30


def make_bond(name, maturity, frequency, coupon=Decimal("0.05"), **extra):
    values = {"identifier": name, "face_value": Decimal(1000), "coupon_rate": coupon,
                  "issue_date": date(2025, 1, 1), "maturity_date": maturity,
                  "coupon_frequency": frequency, "currency": "USD"}
    values.update(extra)
    return Bond(**values)


def make_curve(maturity):
    return DiscountCurve(curve_id="BENCH", valuation_date=date(2025, 1, 1), currency="USD",
        nodes=(DiscountCurveNode(maturity_date=maturity, discount_factor=Decimal("0.90")),))


def scenarios():
    return [
        ("short-annual", make_bond("short", date(2026, 1, 1), CouponFrequency.ANNUAL), ScheduleRules()),
        ("medium-semiannual", make_bond("medium", date(2030, 1, 1), CouponFrequency.SEMIANNUAL), ScheduleRules()),
        ("long-quarterly", make_bond("long", date(2045, 1, 1), CouponFrequency.QUARTERLY), ScheduleRules()),
        ("zero-coupon", make_bond("zero", date(2030, 1, 1), CouponFrequency.SEMIANNUAL, coupon=Decimal(0)), ScheduleRules()),
        ("stub-long-first", make_bond("stub", date(2030, 1, 31), CouponFrequency.SEMIANNUAL), ScheduleRules(stub_convention=StubConvention.LONG_FIRST)),
    ]


def measure(function):
    for _ in range(WARMUPS):
        function()
    samples = []
    tracemalloc.start()
    for _ in range(ITERATIONS):
        started = time.perf_counter()
        function()
        samples.append(time.perf_counter() - started)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return statistics.median(samples), statistics.mean(samples), min(samples), peak


def main():
    print(f"Python: {platform.python_version()} | OS: {platform.platform()} | CPU: {platform.processor() or 'unavailable'}")
    print(f"warmups={WARMUPS}, iterations={ITERATIONS}, pid={os.getpid()}")
    for name, bond, rules in scenarios():
        curve = make_curve(bond.maturity_date)
        schedule = generate_schedule(bond, rules)
        assert schedule and price_bond(bond, curve, rules).present_value > 0
        jobs = {
            "schedule": lambda bond=bond, rules=rules: generate_schedule(bond, rules),
            "single-pricing": lambda bond=bond, curve=curve, rules=rules: price_bond(bond, curve, rules),
            "repeated-pricing": lambda bond=bond, curve=curve, rules=rules: [price_bond(bond, curve, rules) for _ in range(5)],
        }
        for operation, job in jobs.items():
            median, mean, minimum, peak = measure(job)
            print(f"{name:20} {operation:18} median={median:.8f}s mean={mean:.8f}s min={minimum:.8f}s throughput={1/median:.2f}/s peak={peak/1024:.1f}KiB")

    distinct = [(b, make_curve(b.maturity_date), r) for _, b, r in scenarios()]
    median, mean, minimum, peak = measure(lambda: [price_bond(b, c, r) for b, c, r in distinct])
    print(f"distinct-batch-like     pricing            median={median:.8f}s mean={mean:.8f}s min={minimum:.8f}s throughput={len(distinct)/median:.2f} bonds/s peak={peak/1024:.1f}KiB")


if __name__ == "__main__":
    main()
