from decimal import ROUND_DOWN, Decimal, localcontext

import pytest

from bond_pricing.analytics import calculate_price_elasticity


@pytest.mark.parametrize("q1,q2,expected_sign", [(100, 120, -1), (100, 90, 1)])
def test_arc_elasticity_preserves_sign(q1, q2, expected_sign):
    result = calculate_price_elasticity(Decimal(100), Decimal(90), Decimal(q1), Decimal(q2))
    assert (result.elasticity > 0) - (result.elasticity < 0) == expected_sign


def test_unit_elastic_and_reverse_invariant():
    forward = calculate_price_elasticity(Decimal(100), Decimal(50), Decimal(50), Decimal(100))
    reverse = calculate_price_elasticity(Decimal(50), Decimal(100), Decimal(100), Decimal(50))
    assert forward.elasticity == Decimal(-1)
    assert reverse.elasticity == forward.elasticity


def test_zero_quantity_and_validation():
    assert calculate_price_elasticity(100, 90, 0, 10).elasticity < 0
    for args in [(100,100,1,2), (-1,100,1,2), (100,90,-1,2), (100,90,0,0)]:
        with pytest.raises((TypeError, ValueError)): calculate_price_elasticity(*args)
    assert calculate_price_elasticity("100", "90", "100", "110").elasticity < 0
    with pytest.raises(TypeError): calculate_price_elasticity(100.0, 90, 100, 110)
    with pytest.raises(TypeError): calculate_price_elasticity(True, 90, 100, 110)
    with pytest.raises(TypeError): calculate_price_elasticity("not-a-number", 90, 100, 110)


def test_context_isolation():
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 6, ROUND_DOWN
        before = (ctx.prec, ctx.rounding)
        calculate_price_elasticity(Decimal(100), Decimal(90), Decimal(100), Decimal(110))
        assert (ctx.prec, ctx.rounding) == before
