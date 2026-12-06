from datetime import date
from decimal import Decimal

import pytest

from bond_pricing.analytics import calculate_risk_metrics
from bond_pricing.instruments import Bond, CouponFrequency
from bond_pricing.scheduling import ScheduleRules, generate_schedule, year_fraction


def make_bond(**kw):
    x = {"identifier": "R", "face_value": Decimal(100), "coupon_rate": Decimal("0.05"), "issue_date": date(2025, 1, 1), "maturity_date": date(2027, 1, 1), "coupon_frequency": CouponFrequency.SEMIANNUAL}
    x.update(kw)
    return Bond(**x)


def test_duration_and_convexity_match_independent_formulas():
    b = make_bond(); y = Decimal("0.04"); rules = ScheduleRules(); m = Decimal(2); base = 1 + y / m
    points = []
    for flow in generate_schedule(b, rules):
        t = year_fraction(b.issue_date, flow.payment_date, rules.day_count_convention)
        points.append((t, flow.total_amount / base ** (m * t)))
    p = sum((v for _, v in points), Decimal(0))
    expected_mac = sum((t*v for t,v in points), Decimal(0)) / p
    expected_conv = sum((v*t*(t + 1/m) for t,v in points), Decimal(0)) / (p * base**2)
    result = calculate_risk_metrics(b, b.issue_date, y)
    assert abs(result.present_value - p) < Decimal("1e-24")
    assert abs(result.macaulay_duration - expected_mac) < Decimal("1e-24")
    assert abs(result.modified_duration - expected_mac / base) < Decimal("1e-24")
    assert abs(result.convexity - expected_conv) < Decimal("1e-24")
    assert result.convexity > 0


def test_zero_coupon_duration_is_payment_time():
    b = make_bond(coupon_rate=Decimal(0))
    result = calculate_risk_metrics(b, b.issue_date, Decimal("0.03"))
    t = year_fraction(b.issue_date, b.maturity_date, ScheduleRules().day_count_convention)
    assert result.macaulay_duration == t


def test_negative_and_invalid_yields():
    b = make_bond()
    assert calculate_risk_metrics(b, b.issue_date, Decimal("-0.01")).present_value > 0
    with pytest.raises(ValueError): calculate_risk_metrics(b, b.issue_date, Decimal(-2))
