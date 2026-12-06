from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

from bond_pricing.instruments import Bond
from bond_pricing.scheduling.cashflows import CashFlow
from bond_pricing.scheduling.day_count import year_fraction
from bond_pricing.scheduling.schedule_rules import ScheduleRules


def validate_schedule(bond: Bond, schedule: tuple[CashFlow, ...], rules: ScheduleRules | None = None) -> None:
    if not schedule:
        raise ValueError("schedule must not be empty")
    if not isinstance(schedule, tuple):
        raise TypeError("schedule must be a tuple")
    if schedule[0].accrual_start != bond.issue_date:
        raise ValueError("first accrual period must start on bond issue_date")
    rules = rules or ScheduleRules()
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        for index, flow in enumerate(schedule):
            if flow.period_number != index + 1:
                raise ValueError("period numbers must be consecutive")
            if index and flow.accrual_start != schedule[index - 1].accrual_end:
                raise ValueError("accrual periods must be contiguous")
            if index and flow.payment_date < schedule[index - 1].payment_date:
                raise ValueError("payment dates must be nondecreasing")
            expected_fraction = year_fraction(flow.accrual_start, flow.accrual_end, rules.day_count_convention)
            expected_coupon = bond.face_value * bond.coupon_rate * expected_fraction
            if flow.year_fraction != expected_fraction or flow.coupon_amount != expected_coupon:
                raise ValueError("coupon amount or year fraction is inconsistent with bond terms")
            if flow.coupon_amount < 0 or flow.total_amount != flow.coupon_amount + flow.principal_amount:
                raise ValueError("cash-flow amounts are inconsistent")
            if flow.payment_date < flow.accrual_end:
                raise ValueError("payment date cannot precede accrual end")
        if schedule[-1].accrual_end != bond.maturity_date:
            raise ValueError("schedule must end exactly on maturity date")
        principals = [flow for flow in schedule if flow.principal_amount]
        if len(principals) != 1 or principals[0].principal_amount != bond.face_value:
            raise ValueError("schedule must contain one full principal repayment")
        if principals[0].accrual_end != bond.maturity_date:
            raise ValueError("principal repayment must occur at maturity")
        if principals[0].payment_date != bond.maturity_date:
            raise ValueError("principal payment date must equal bond maturity_date")
