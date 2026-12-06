from datetime import date, datetime
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, Context, Decimal, localcontext

import pytest
from pydantic import ValidationError

from bond_pricing.instruments import Bond, CouponFrequency
from bond_pricing.market_data import DiscountCurve, DiscountCurveNode
from bond_pricing.pricing import BondPriceResult, DiscountedCashFlow, price_bond
from bond_pricing.scheduling import ScheduleRules, StubConvention


def make_bond(**overrides):
    values = {
        "identifier": "BOND-001",
        "face_value": Decimal("1000"),
        "coupon_rate": Decimal("0.05"),
        "issue_date": date(2025, 1, 1),
        "maturity_date": date(2026, 1, 1),
        "coupon_frequency": CouponFrequency.SEMIANNUAL,
        "currency": "USD",
    }
    values.update(overrides)
    return Bond(**values)


def make_curve(**overrides):
    values = {
        "curve_id": "USD-OIS",
        "valuation_date": date(2025, 1, 1),
        "currency": "USD",
        "nodes": (
            DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("0.98")),
            DiscountCurveNode(maturity_date=date(2026, 1, 1), discount_factor=Decimal("0.95")),
        ),
    }
    values.update(overrides)
    return DiscountCurve(**values)


def test_basic_present_value_and_cashflow_reconciliation():
    result = price_bond(make_bond(), make_curve())
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        assert result.present_value == sum(flow.present_value for flow in result.discounted_cashflows)
    assert len(result.discounted_cashflows) == 2
    assert result.discounted_cashflows[-1].principal_amount == Decimal("1000")


def test_exact_nodes_and_interpolated_discount_factors_are_used():
    result = price_bond(make_bond(), make_curve())
    assert result.discounted_cashflows[1].discount_factor == Decimal("0.95")
    interpolated_bond = make_bond(maturity_date=date(2025, 10, 1), coupon_frequency=CouponFrequency.QUARTERLY)
    interpolated = price_bond(interpolated_bond, make_curve())
    assert interpolated.discounted_cashflows[-1].discount_factor == get_expected_interpolation()


def get_expected_interpolation():
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        weight = Decimal(92) / Decimal(184)
        return (Decimal("0.98").ln() + weight * (Decimal("0.95").ln() - Decimal("0.98").ln())).exp()


def test_zero_coupon_pricing_equals_discounted_principal():
    result = price_bond(make_bond(coupon_rate=Decimal("0")), make_curve())
    assert result.present_value == Decimal("950")
    assert result.discounted_cashflows[-1].present_value == Decimal("950")


def test_discount_factor_above_one_is_supported():
    curve = make_curve(nodes=(DiscountCurveNode(maturity_date=date(2026, 1, 1), discount_factor=Decimal("1.01")),))
    result = price_bond(make_bond(coupon_rate=Decimal("0")), curve)
    assert result.present_value == Decimal("1010")


def test_valuation_date_cashflows_are_excluded():
    bond = make_bond(issue_date=date(2024, 1, 1), maturity_date=date(2026, 1, 1))
    curve = make_curve(
        valuation_date=date(2025, 7, 1),
        nodes=(DiscountCurveNode(maturity_date=date(2026, 1, 1), discount_factor=Decimal("0.95")),),
    )
    result = price_bond(bond, curve)
    assert all(flow.payment_date > curve.valuation_date for flow in result.discounted_cashflows)
    assert len(result.discounted_cashflows) == 1


def test_already_paid_cashflows_are_excluded():
    bond = make_bond(issue_date=date(2024, 1, 1), maturity_date=date(2026, 1, 1))
    curve = make_curve(
        valuation_date=date(2025, 10, 1),
        nodes=(DiscountCurveNode(maturity_date=date(2026, 1, 1), discount_factor=Decimal("0.95")),),
    )
    result = price_bond(bond, curve)
    assert len(result.discounted_cashflows) == 1


def test_currency_mismatch_is_rejected():
    with pytest.raises(ValueError, match="currency"):
        price_bond(make_bond(currency="EUR"), make_curve())


def test_invalid_valuation_dates_are_rejected():
    with pytest.raises(ValueError, match="issue_date"):
        price_bond(make_bond(), make_curve(valuation_date=date(2024, 12, 31)))
    with pytest.raises(ValueError, match="maturity"):
        price_bond(make_bond(), make_curve(
            valuation_date=date(2026, 1, 1),
            nodes=(DiscountCurveNode(maturity_date=date(2026, 7, 1), discount_factor=Decimal("0.95")),),
        ))
    with pytest.raises(ValueError, match="maturity"):
        price_bond(make_bond(), make_curve(
            valuation_date=date(2026, 2, 1),
            nodes=(DiscountCurveNode(maturity_date=date(2026, 7, 1), discount_factor=Decimal("0.95")),),
        ))


def test_missing_curve_coverage_is_rejected():
    curve = make_curve(nodes=(DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("0.98")),))
    with pytest.raises(ValueError, match="exceed"):
        price_bond(make_bond(), curve)


def test_omitted_rules_use_defaults_and_custom_rules_are_forwarded():
    bond = make_bond(issue_date=date(2025, 1, 15), maturity_date=date(2026, 1, 31))
    curve = make_curve(
        valuation_date=date(2025, 1, 15),
        nodes=(
            DiscountCurveNode(maturity_date=date(2025, 7, 31), discount_factor=Decimal("0.98")),
            DiscountCurveNode(maturity_date=date(2026, 1, 31), discount_factor=Decimal("0.95")),
        ),
    )
    with pytest.raises(ValueError):
        price_bond(bond, curve)
    result = price_bond(bond, curve, ScheduleRules(stub_convention=StubConvention.LONG_FIRST))
    assert result.discounted_cashflows[0].payment_date == date(2025, 7, 31)


def test_result_metadata_is_correct():
    result = price_bond(make_bond(), make_curve())
    assert result.bond_identifier == "BOND-001"
    assert result.curve_id == "USD-OIS"
    assert result.currency == "USD"
    assert result.valuation_date == date(2025, 1, 1)


def test_result_and_cashflows_are_immutable():
    result = price_bond(make_bond(), make_curve())
    with pytest.raises(ValidationError):
        result.present_value = Decimal("1")
    with pytest.raises(ValidationError):
        result.discounted_cashflows[0].discount_factor = Decimal("1")


def test_repeated_pricing_is_deterministic_and_context_isolated():
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        before = (context.prec, context.rounding)
        first = price_bond(make_bond(), make_curve())
        second = price_bond(make_bond(), make_curve())
        assert first == second
        assert (context.prec, context.rounding) == before


def test_discounted_cashflow_rejects_datetime_and_inconsistent_values():
    with pytest.raises((ValidationError, TypeError)):
        DiscountedCashFlow(
            period_number=1,
            payment_date=datetime(2025, 7, 1),
            coupon_amount=Decimal("0"),
            principal_amount=Decimal("100"),
            total_amount=Decimal("100"),
            discount_factor=Decimal("0.95"),
            present_value=Decimal("95"),
        )
    with pytest.raises(ValidationError, match="present_value"):
        DiscountedCashFlow(
            period_number=1,
            payment_date=date(2025, 7, 1),
            coupon_amount=Decimal("0"),
            principal_amount=Decimal("100"),
            total_amount=Decimal("100"),
            discount_factor=Decimal("0.95"),
            present_value=Decimal("94"),
        )


def test_discounted_cashflow_validation_is_context_isolated():
    coupon = Decimal("123.4567890123456789012345678901234")
    principal = Decimal("987.6543210987654321098765432109876")
    discount_factor = Decimal("0.8765432109876543210987654321098765")
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        total = coupon + principal
        present_value = total * discount_factor
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        before = (context.prec, context.rounding)
        cash_flow = DiscountedCashFlow(
            period_number=1,
            payment_date=date(2025, 7, 1),
            coupon_amount=coupon,
            principal_amount=principal,
            total_amount=total,
            discount_factor=discount_factor,
            present_value=present_value,
        )
        assert cash_flow.total_amount == total
        assert cash_flow.present_value == present_value
        assert (context.prec, context.rounding) == before


def test_discounted_cashflow_rejects_incorrect_total_under_low_precision_context():
    coupon = Decimal("123.4567890123456789012345678901234")
    principal = Decimal("987.6543210987654321098765432109876")
    discount_factor = Decimal("0.8765432109876543210987654321098765")
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        total = coupon + principal
        present_value = total * discount_factor
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        with pytest.raises(ValidationError, match="total_amount"):
            DiscountedCashFlow(
                period_number=1,
                payment_date=date(2025, 7, 1),
                coupon_amount=coupon,
                principal_amount=principal,
                total_amount=total + Decimal("1"),
                discount_factor=discount_factor,
                present_value=present_value,
            )


def test_discounted_cashflow_rejects_incorrect_present_value_under_low_precision_context():
    coupon = Decimal("123.4567890123456789012345678901234")
    principal = Decimal("987.6543210987654321098765432109876")
    discount_factor = Decimal("0.8765432109876543210987654321098765")
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        total = coupon + principal
        present_value = total * discount_factor
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        with pytest.raises(ValidationError, match="present_value"):
            DiscountedCashFlow(
                period_number=1,
                payment_date=date(2025, 7, 1),
                coupon_amount=coupon,
                principal_amount=principal,
                total_amount=total,
                discount_factor=discount_factor,
                present_value=present_value + Decimal("1"),
            )
