from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext
from enum import Enum


class DayCountConvention(str, Enum):
    ACT_360 = "ACT/360"
    ACT_365_FIXED = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT ISDA"


def year_fraction(
    start_date: date,
    end_date: date,
    convention: DayCountConvention,
) -> Decimal:
    """Return the year fraction for a half-open date interval."""
    _validate_date(start_date, "start_date")
    _validate_date(end_date, "end_date")
    if not isinstance(convention, DayCountConvention):
        raise TypeError("convention must be a DayCountConvention")
    if end_date < start_date:
        raise ValueError("end_date must not precede start_date")
    if start_date == end_date:
        return Decimal("0")

    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        days = end_date - start_date
        if convention is DayCountConvention.ACT_360:
            return Decimal(days.days) / Decimal(360)
        if convention is DayCountConvention.ACT_365_FIXED:
            return Decimal(days.days) / Decimal(365)
        return _actual_actual_isda(start_date, end_date)


def _validate_date(value: date, name: str) -> None:
    if isinstance(value, datetime) or not isinstance(value, date):
        raise TypeError(f"{name} must be a datetime.date, not a datetime")


def _actual_actual_isda(start_date: date, end_date: date) -> Decimal:
    total = Decimal("0")
    segment_start = start_date
    while segment_start < end_date:
        next_year = date(segment_start.year + 1, 1, 1)
        segment_end = min(next_year, end_date)
        days_in_segment = (segment_end - segment_start).days
        days_in_year = 366 if _is_leap_year(segment_start.year) else 365
        total += Decimal(days_in_segment) / Decimal(days_in_year)
        segment_start = segment_end
    return total


def _is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
