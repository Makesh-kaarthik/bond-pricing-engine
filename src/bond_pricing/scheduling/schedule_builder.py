from calendar import monthrange
from datetime import date
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

from bond_pricing.instruments import Bond
from bond_pricing.scheduling.cashflows import CashFlow, PaymentType
from bond_pricing.scheduling.day_count import year_fraction
from bond_pricing.scheduling.schedule_rules import ScheduleRules, StubConvention


_MONEY_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)


def generate_schedule(bond: Bond, rules: ScheduleRules) -> tuple[CashFlow, ...]:
    if not isinstance(bond, Bond):
        raise TypeError("bond must be a Bond")
    if not isinstance(rules, ScheduleRules):
        raise TypeError("rules must be a ScheduleRules")
    period_months = 12 // int(bond.coupon_frequency)
    dates = _period_end_dates(bond, rules, period_months)
    flows: list[CashFlow] = []
    with localcontext(_MONEY_CONTEXT):
        for number, end_date in enumerate(dates, 1):
            start_date = bond.issue_date if number == 1 else dates[number - 2]
            fraction = year_fraction(start_date, end_date, rules.day_count_convention)
            coupon = bond.face_value * bond.coupon_rate * fraction
            principal = bond.face_value if end_date == bond.maturity_date else Decimal("0")
            payment_type = (
                PaymentType.COUPON_AND_PRINCIPAL if principal and coupon else
                PaymentType.PRINCIPAL if principal else PaymentType.COUPON
            )
            flows.append(CashFlow(
                period_number=number,
                accrual_start=start_date,
                accrual_end=end_date,
                payment_date=end_date,
                year_fraction=fraction,
                coupon_amount=coupon,
                principal_amount=principal,
                total_amount=coupon + principal,
                payment_type=payment_type,
            ))
    from bond_pricing.scheduling.schedule_validator import validate_schedule
    result = tuple(flows)
    validate_schedule(bond, result, rules)
    return result


def _period_end_dates(bond: Bond, rules: ScheduleRules, period_months: int) -> list[date]:
    issue = bond.issue_date
    maturity = bond.maturity_date
    regular = rules.stub_convention is StubConvention.NONE
    if regular:
        period_count = _period_count(issue, maturity, period_months, rules.end_of_month)
        return [_add_months(issue, period_months * i, rules.end_of_month) for i in range(1, period_count + 1)]

    if rules.stub_convention in (StubConvention.SHORT_FIRST, StubConvention.LONG_FIRST):
        backward = _backward_dates(issue, maturity, period_months, rules.end_of_month)
        if rules.stub_convention is StubConvention.SHORT_FIRST:
            return backward[1:]
        initial_boundary = backward[1]
        regular_initial_boundary = _add_months(issue, period_months, rules.end_of_month)
        if initial_boundary == regular_initial_boundary:
            return backward[1:]
        if len(backward) < 3:
            raise ValueError("LONG_FIRST requires an initial stub and an adjacent regular period")
        return backward[2:]

    forward = _forward_dates(issue, maturity, period_months, rules.end_of_month)
    if rules.stub_convention is StubConvention.SHORT_LAST:
        return forward
    regular_maturity = _add_months(issue, period_months * len(forward), rules.end_of_month)
    if maturity == regular_maturity:
        return forward
    if len(forward) < 2:
        raise ValueError("LONG_LAST requires a final stub and an adjacent regular period")
    return [*forward[:-2], maturity]


def _period_count(start: date, end: date, months: int, eom: bool) -> int:
    count = 0
    current = start
    while current < end:
        count += 1
        current = _add_months(start, count * months, eom)
    if current != end:
        raise ValueError("NONE requires maturity to fall on a regular coupon date")
    return count


def _forward_dates(start: date, end: date, months: int, eom: bool) -> list[date]:
    dates = []
    count = 1
    while True:
        candidate = _add_months(start, count * months, eom)
        if candidate >= end:
            dates.append(end)
            return dates
        dates.append(candidate)
        count += 1


def _backward_dates(start: date, end: date, months: int, eom: bool) -> list[date]:
    dates = [end]
    count = 1
    while True:
        candidate = _add_months(end, -count * months, eom)
        if candidate <= start:
            dates.append(start)
            dates.reverse()
            return dates
        dates.append(candidate)
        count += 1


def _add_months(value: date, months: int, eom: bool) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_index = divmod(month_index, 12)
    month = month_index + 1
    day = monthrange(year, month)[1] if eom and value.day == monthrange(value.year, value.month)[1] else min(value.day, monthrange(year, month)[1])
    return date(year, month, day)
