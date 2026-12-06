from datetime import date
from decimal import Decimal

import pytest

from bond_pricing.market_data import DiscountCurve, DiscountCurveNode, get_discount_factor


@pytest.mark.parametrize(
    "factors",
    [
        (Decimal("0.99"), Decimal("0.97"), Decimal("0.94")),
        (Decimal("1.01"), Decimal("1.02"), Decimal("0.98")),
    ],
)
def test_interpolated_discount_factors_are_positive_and_bounded(factors):
    curve = DiscountCurve(
        curve_id="TEST",
        valuation_date=date(2025, 1, 1),
        currency="USD",
        nodes=tuple(
            DiscountCurveNode(maturity_date=maturity, discount_factor=factor)
            for maturity, factor in zip(
                (date(2025, 4, 1), date(2025, 7, 1), date(2026, 1, 1)), factors
            )
        ),
    )
    for target, left, right in [
        (date(2025, 2, 15), Decimal("1"), factors[0]),
        (date(2025, 5, 15), factors[0], factors[1]),
        (date(2025, 9, 1), factors[1], factors[2]),
    ]:
        result = get_discount_factor(curve, target)
        assert result > 0
        assert min(left, right) <= result <= max(left, right)


def test_exact_nodes_and_valuation_date_are_exact():
    curve = DiscountCurve(
        curve_id="TEST",
        valuation_date=date(2025, 1, 1),
        currency="USD",
        nodes=(DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("1.01")),),
    )
    assert get_discount_factor(curve, date(2025, 1, 1)) == Decimal("1")
    assert get_discount_factor(curve, date(2025, 7, 1)) == Decimal("1.01")


def test_input_order_is_preserved_and_invalid_order_rejected():
    nodes = (
        DiscountCurveNode(maturity_date=date(2025, 4, 1), discount_factor=Decimal("0.99")),
        DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("0.98")),
    )
    curve = DiscountCurve(curve_id="TEST", valuation_date=date(2025, 1, 1), currency="USD", nodes=nodes)
    assert curve.nodes == nodes
    with pytest.raises(ValueError):
        DiscountCurve(curve_id="TEST", valuation_date=date(2025, 1, 1), currency="USD", nodes=nodes[::-1])


def test_interpolation_does_not_mutate_curve_or_nodes():
    curve = DiscountCurve(
        curve_id="TEST",
        valuation_date=date(2025, 1, 1),
        currency="USD",
        nodes=(DiscountCurveNode(maturity_date=date(2025, 7, 1), discount_factor=Decimal("0.98")),),
    )
    original = curve.model_dump()
    get_discount_factor(curve, date(2025, 4, 1))
    assert curve.model_dump() == original
