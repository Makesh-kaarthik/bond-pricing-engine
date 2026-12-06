from datetime import date, datetime
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, Context, Decimal, localcontext

import pytest
from pydantic import ValidationError

from bond_pricing.market_data import DiscountCurve, DiscountCurveNode, get_discount_factor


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


def test_valuation_date_discount_factor_is_one():
    assert get_discount_factor(make_curve(), date(2025, 1, 1)) == Decimal("1")


def test_exact_node_lookup_returns_stored_factor():
    assert get_discount_factor(make_curve(), date(2025, 7, 1)) == Decimal("0.98")


def test_log_linear_interpolation_between_nodes():
    curve = make_curve()
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        weight = Decimal(92) / Decimal(184)
        expected = (Decimal("0.98").ln() + weight * (Decimal("0.95").ln() - Decimal("0.98").ln())).exp()
    assert get_discount_factor(curve, date(2025, 10, 1)) == expected


def test_interpolation_between_valuation_date_and_first_node():
    curve = make_curve()
    result = get_discount_factor(curve, date(2025, 4, 1))
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        expected = (Decimal(90) / Decimal(181) * Decimal("0.98").ln()).exp()
    assert result == expected


def test_discount_factor_above_one_is_accepted():
    curve = make_curve(nodes=(DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("1.01")),))
    assert curve.nodes[0].discount_factor == Decimal("1.01")


@pytest.mark.parametrize("factor", [Decimal("0"), Decimal("-0.1"), Decimal("NaN"), Decimal("Infinity")])
def test_invalid_discount_factor_is_rejected(factor):
    with pytest.raises((ValidationError, ValueError)):
        DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=factor)


def test_duplicate_node_dates_are_rejected():
    node = DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("0.98"))
    with pytest.raises(ValidationError, match="strictly increasing"):
        make_curve(nodes=(node, node))


def test_unsorted_node_dates_are_rejected():
    nodes = (
        DiscountCurveNode(maturity_date=date(2026, 1, 1), discount_factor=Decimal("0.95")),
        DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("0.98")),
    )
    with pytest.raises(ValidationError, match="strictly increasing"):
        make_curve(nodes=nodes)


def test_node_on_or_before_valuation_date_is_rejected():
    with pytest.raises(ValidationError, match="strictly after"):
        make_curve(nodes=(DiscountCurveNode(maturity_date=date(2025, 1, 1), discount_factor=Decimal("0.99")),))


def test_empty_nodes_are_rejected():
    with pytest.raises(ValidationError, match="at least one"):
        make_curve(nodes=())


@pytest.mark.parametrize("currency", ["US", "USd", "US1", "usD"])
def test_invalid_currency_is_rejected(currency):
    with pytest.raises(ValidationError, match="currency"):
        make_curve(currency=currency)


def test_blank_curve_id_is_rejected():
    with pytest.raises(ValidationError, match="curve_id"):
        make_curve(curve_id="   ")


@pytest.mark.parametrize("target", [date(2024, 12, 31), date(2026, 1, 2)])
def test_target_outside_curve_range_is_rejected(target):
    with pytest.raises(ValueError):
        get_discount_factor(make_curve(), target)


def test_datetime_misuse_is_rejected():
    with pytest.raises((ValidationError, TypeError)):
        DiscountCurveNode(maturity_date=datetime(2025, 7, 1), discount_factor=Decimal("0.98"))
    with pytest.raises((ValidationError, TypeError)):
        make_curve(valuation_date=datetime(2025, 1, 1))
    with pytest.raises(TypeError):
        get_discount_factor(make_curve(), datetime(2025, 7, 1))


def test_curve_and_nodes_are_immutable():
    curve = make_curve()
    with pytest.raises(ValidationError):
        curve.currency = "EUR"
    with pytest.raises(ValidationError):
        curve.nodes[0].discount_factor = Decimal("0.9")


def test_repeated_calculations_are_deterministic_and_context_is_unchanged():
    curve = make_curve()
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        before = (context.prec, context.rounding)
        first = get_discount_factor(curve, date(2025, 10, 1))
        second = get_discount_factor(curve, date(2025, 10, 1))
        assert first == second
        assert len(first.as_tuple().digits) == 34
        assert (context.prec, context.rounding) == before
