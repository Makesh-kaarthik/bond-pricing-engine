from datetime import date, datetime
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, Context, Decimal, getcontext, localcontext

import pytest

from bond_pricing.scheduling import DayCountConvention, year_fraction


def assert_decimal_close(actual: Decimal, expected: Decimal) -> None:
    assert abs(actual - expected) <= Decimal("1e-28")


def expected_34(numerator: int, denominator: int) -> Decimal:
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        return Decimal(numerator) / Decimal(denominator)


def test_actual_360_over_31_days():
    assert_decimal_close(year_fraction(date(2025, 1, 1), date(2025, 2, 1), DayCountConvention.ACT_360), Decimal(31) / Decimal(360))


def test_actual_365_fixed_over_31_days():
    assert_decimal_close(year_fraction(date(2025, 1, 1), date(2025, 2, 1), DayCountConvention.ACT_365_FIXED), Decimal(31) / Decimal(365))


def test_actual_actual_isda_over_ordinary_year():
    assert year_fraction(date(2023, 1, 1), date(2024, 1, 1), DayCountConvention.ACT_ACT_ISDA) == Decimal(1)


def test_actual_actual_isda_over_leap_year():
    assert year_fraction(date(2024, 1, 1), date(2025, 1, 1), DayCountConvention.ACT_ACT_ISDA) == Decimal(1)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (date(2023, 12, 31), date(2024, 1, 2), Decimal(1) / Decimal(365) + Decimal(1) / Decimal(366)),
        (date(2023, 12, 31), date(2024, 3, 1), Decimal(1) / Decimal(365) + Decimal(60) / Decimal(366)),
        (date(2024, 2, 28), date(2024, 3, 1), Decimal(2) / Decimal(366)),
    ],
)
def test_actual_actual_isda_calendar_boundaries(start, end, expected):
    assert_decimal_close(year_fraction(start, end, DayCountConvention.ACT_ACT_ISDA), expected)


def test_identical_dates_return_zero():
    assert year_fraction(date(2025, 1, 1), date(2025, 1, 1), DayCountConvention.ACT_360) == Decimal("0")


def test_end_date_preceding_start_date_is_rejected():
    with pytest.raises(ValueError, match="must not precede"):
        year_fraction(date(2025, 1, 2), date(2025, 1, 1), DayCountConvention.ACT_360)


def test_invalid_convention_is_rejected():
    with pytest.raises(TypeError, match="DayCountConvention"):
        year_fraction(date(2025, 1, 1), date(2025, 1, 2), "ACT/360")


def test_datetime_is_rejected():
    with pytest.raises(TypeError, match="datetime.date"):
        year_fraction(datetime(2025, 1, 1), date(2025, 1, 2), DayCountConvention.ACT_360)


def test_calculation_is_repeatable_and_does_not_change_context():
    original_precision = getcontext().prec
    result_one = year_fraction(date(2025, 1, 1), date(2025, 2, 1), DayCountConvention.ACT_365_FIXED)
    result_two = year_fraction(date(2025, 1, 1), date(2025, 2, 1), DayCountConvention.ACT_365_FIXED)
    assert result_one == result_two
    assert result_one == expected_34(31, 365)
    assert getcontext().prec == original_precision


def test_repeating_result_uses_34_significant_digits():
    result = year_fraction(date(2025, 1, 1), date(2025, 2, 1), DayCountConvention.ACT_365_FIXED)
    expected = expected_34(31, 365)
    assert len(result.as_tuple().digits) == 34
    assert result == expected


def test_calculation_is_independent_of_ambient_decimal_context():
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        result = year_fraction(date(2025, 1, 1), date(2025, 2, 1), DayCountConvention.ACT_365_FIXED)
        assert result == expected_34(31, 365)
        assert context.prec == 6
        assert context.rounding == ROUND_DOWN


def test_actual_actual_isda_over_multiple_years():
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        expected = (
            Decimal(184) / Decimal(365)
            + Decimal(366) / Decimal(366)
            + Decimal(181) / Decimal(365)
        )
    result = year_fraction(date(2023, 7, 1), date(2025, 7, 1), DayCountConvention.ACT_ACT_ISDA)
    assert result == expected
