from datetime import date
from decimal import ROUND_DOWN, Decimal, localcontext

import pytest

from bond_pricing.analytics import calculate_price_sensitivity, price_from_yield
from bond_pricing.instruments import Bond, CouponFrequency


def make_bond():
    return Bond(identifier="S", face_value=Decimal(100), coupon_rate=Decimal("0.05"), issue_date=date(2025,1,1), maturity_date=date(2027,1,1), coupon_frequency=CouponFrequency.SEMIANNUAL)


def test_sensitivity_relationships_and_direction():
    b = make_bond(); y = Decimal("0.04"); h = Decimal("0.0001")
    r = calculate_price_sensitivity(b, b.issue_date, y)
    assert r.base_price == price_from_yield(b, b.issue_date, y)
    assert r.price_up == price_from_yield(b, b.issue_date, y+h)
    assert r.price_down == price_from_yield(b, b.issue_date, y-h)
    assert r.price_up < r.base_price < r.price_down
    assert abs(r.price_derivative - (r.price_up-r.price_down)/(2*h)) < Decimal("1e-25")
    assert abs(r.dv01 - (r.base_price-r.price_up)) < Decimal("1e-24")
    assert abs(r.percentage_price_change - (r.price_up-r.base_price)/r.base_price*100) < Decimal("1e-24")


def test_invalid_bump_and_lower_bound():
    b = make_bond()
    with pytest.raises(ValueError): calculate_price_sensitivity(b, b.issue_date, Decimal("0.01"), yield_bump=Decimal(0))
    with pytest.raises(ValueError): calculate_price_sensitivity(b, b.issue_date, Decimal("-1.99995"), yield_bump=Decimal("0.0001"))


def test_context_isolation():
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 6, ROUND_DOWN
        before = (ctx.prec, ctx.rounding)
        calculate_price_sensitivity(make_bond(), date(2025,1,1), Decimal("0.04"))
        assert (ctx.prec, ctx.rounding) == before
