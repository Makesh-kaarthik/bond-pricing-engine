from datetime import date
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

import pytest

from bond_pricing.instruments import Bond, CouponFrequency
from bond_pricing.market_data import DiscountCurve, DiscountCurveNode
from bond_pricing.pricing import price_bond


def make_bond(**overrides):
    values = {
        "identifier": "INV-BOND",
        "face_value": Decimal("1000"),
        "coupon_rate": Decimal("0.04"),
        "issue_date": date(2025, 1, 1),
        "maturity_date": date(2026, 1, 1),
        "coupon_frequency": CouponFrequency.SEMIANNUAL,
        "currency": "USD",
    }
    values.update(overrides)
    return Bond(**values)


def make_curve(**overrides):
    values = {
        "curve_id": "INV-CURVE",
        "valuation_date": date(2025, 1, 1),
        "currency": "USD",
        "nodes": (
            DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("0.98")),
            DiscountCurveNode(maturity_date=date(2026, 1, 1), discount_factor=Decimal("0.95")),
        ),
    }
    values.update(overrides)
    return DiscountCurve(**values)


def test_present_value_reconciles_to_discounted_cashflows():
    result = price_bond(make_bond(), make_curve())
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        assert result.present_value == sum(flow.present_value for flow in result.discounted_cashflows)
        for flow in result.discounted_cashflows:
            assert flow.present_value == flow.total_amount * flow.discount_factor


def test_included_dates_are_after_valuation():
    result = price_bond(make_bond(), make_curve())
    assert all(flow.payment_date > result.valuation_date for flow in result.discounted_cashflows)


def test_exact_node_factor_is_preserved():
    result = price_bond(make_bond(), make_curve())
    assert result.discounted_cashflows[-1].discount_factor == Decimal("0.95")


def test_positive_inputs_produce_nonnegative_present_values():
    result = price_bond(make_bond(), make_curve())
    assert result.present_value >= 0
    assert all(flow.present_value >= 0 for flow in result.discounted_cashflows)


def test_present_value_scales_with_face_value():
    base = price_bond(make_bond(face_value=Decimal("1000")), make_curve())
    doubled = price_bond(make_bond(face_value=Decimal("2000")), make_curve())
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        assert abs(doubled.present_value - base.present_value * Decimal("2")) <= Decimal("1e-30")


def test_zero_coupon_pv_equals_discounted_principal():
    result = price_bond(make_bond(coupon_rate=Decimal("0")), make_curve())
    assert result.present_value == Decimal("950")


def test_discount_factors_above_one_are_supported():
    curve = make_curve(nodes=(DiscountCurveNode(maturity_date=date(2026, 1, 1), discount_factor=Decimal("1.01")),))
    result = price_bond(make_bond(coupon_rate=Decimal("0")), curve)
    assert result.present_value == Decimal("1010")


def test_pricing_is_deterministic_and_does_not_mutate_inputs():
    bond = make_bond()
    curve = make_curve()
    bond_before = bond.model_dump()
    curve_before = curve.model_dump()
    first = price_bond(bond, curve)
    second = price_bond(bond, curve)
    assert first == second
    assert bond.model_dump() == bond_before
    assert curve.model_dump() == curve_before