from datetime import date
from decimal import Decimal, localcontext

import pytest

from bond_pricing.analytics import (
    calculate_price_elasticity,
    calculate_price_sensitivity,
    calculate_risk_metrics,
    calculate_yield_to_maturity,
    price_from_yield,
)
from bond_pricing.instruments import Bond, CouponFrequency


def make_bond(**kw):
    x = {"identifier": "I", "face_value": Decimal(100), "coupon_rate": Decimal("0.05"), "issue_date": date(2025,1,1), "maturity_date": date(2027,1,1), "coupon_frequency": CouponFrequency.SEMIANNUAL}
    x.update(kw); return Bond(**x)


@pytest.mark.parametrize("low,high", [(Decimal("0.02"), Decimal("0.04")), (Decimal("-0.02"), Decimal(0))])
def test_price_monotonicity(low, high):
    b = make_bond()
    assert price_from_yield(b, b.issue_date, low) > price_from_yield(b, b.issue_date, high)


def test_scaling_and_yield_recovery():
    b = make_bond(); doubled = make_bond(face_value=Decimal(200)); y = Decimal("0.03")
    p = price_from_yield(b, b.issue_date, y)
    assert abs(price_from_yield(doubled, doubled.issue_date, y) - p * 2) < Decimal("1e-24")
    result = calculate_yield_to_maturity(b, b.issue_date, p)
    assert abs(result.yield_to_maturity-y) < Decimal("1e-25")


def test_risk_and_dv01_invariants():
    b = make_bond(); y = Decimal("0.03")
    risk = calculate_risk_metrics(b, b.issue_date, y)
    sensitivity = calculate_price_sensitivity(b, b.issue_date, y)
    assert risk.macaulay_duration > 0
    assert abs(risk.modified_duration - risk.macaulay_duration / (1 + y / Decimal(2))) < Decimal("1e-24")
    assert abs(sensitivity.dv01 - (sensitivity.base_price-sensitivity.price_up)) < Decimal("1e-24")


def test_elasticity_reverse_and_context_preservation():
    a = calculate_price_elasticity(100, 90, 100, 110)
    b = calculate_price_elasticity(90, 100, 110, 100)
    assert a.elasticity == b.elasticity
    with localcontext() as ctx:
        before = (ctx.prec, ctx.rounding)
        calculate_risk_metrics(make_bond(), date(2025,1,1), Decimal("0.03"))
        assert (ctx.prec, ctx.rounding) == before
