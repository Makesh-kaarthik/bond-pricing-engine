from datetime import date
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

from bond_pricing.instruments import Bond
from bond_pricing.market_data import DiscountCurve, get_discount_factor
from bond_pricing.pricing.results import BondPriceResult, DiscountedCashFlow
from bond_pricing.scheduling import ScheduleRules, generate_schedule


_PRICING_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)


def price_bond(
    bond: Bond,
    curve: DiscountCurve,
    schedule_rules: ScheduleRules | None = None,
) -> BondPriceResult:
    if not isinstance(bond, Bond):
        raise TypeError("bond must be a Bond")
    if not isinstance(curve, DiscountCurve):
        raise TypeError("curve must be a DiscountCurve")
    if bond.currency != curve.currency:
        raise ValueError("bond currency must match discount-curve currency")
    valuation_date = curve.valuation_date
    if valuation_date < bond.issue_date:
        raise ValueError("curve valuation_date cannot precede bond issue_date")
    if valuation_date >= bond.maturity_date:
        raise ValueError("curve valuation_date must precede bond maturity_date")

    rules = schedule_rules or ScheduleRules()
    schedule = generate_schedule(bond, rules)
    discounted_cashflows: list[DiscountedCashFlow] = []
    with localcontext(_PRICING_CONTEXT):
        for cash_flow in schedule:
            if cash_flow.payment_date <= valuation_date:
                continue
            discount_factor = get_discount_factor(curve, cash_flow.payment_date)
            present_value = cash_flow.total_amount * discount_factor
            discounted_cashflows.append(DiscountedCashFlow(
                period_number=cash_flow.period_number,
                payment_date=cash_flow.payment_date,
                coupon_amount=cash_flow.coupon_amount,
                principal_amount=cash_flow.principal_amount,
                total_amount=cash_flow.total_amount,
                discount_factor=discount_factor,
                present_value=present_value,
            ))
        present_value = sum(
            (cash_flow.present_value for cash_flow in discounted_cashflows),
            Decimal("0"),
        )
        return BondPriceResult(
            bond_identifier=bond.identifier,
            curve_id=curve.curve_id,
            valuation_date=valuation_date,
            currency=bond.currency,
            present_value=present_value,
            discounted_cashflows=tuple(discounted_cashflows),
        )
