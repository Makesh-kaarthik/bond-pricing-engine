from datetime import date
from decimal import Decimal, localcontext

from pydantic import BaseModel, ConfigDict

from bond_pricing.instruments import Bond
from bond_pricing.scheduling import generate_schedule, year_fraction

from .yield_analytics import _CONTEXT, _validate_inputs


class BondRiskMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)
    bond_identifier: str
    valuation_date: date
    yield_to_maturity: Decimal
    present_value: Decimal
    macaulay_duration: Decimal
    modified_duration: Decimal
    convexity: Decimal

def calculate_risk_metrics(bond: Bond, valuation_date, yield_rate: Decimal, schedule_rules=None):
    rules = _validate_inputs(bond, valuation_date, schedule_rules)
    if not isinstance(yield_rate, Decimal) or not yield_rate.is_finite():
        raise ValueError("yield_rate must be a finite Decimal")
    m = Decimal(int(bond.coupon_frequency))
    if yield_rate <= -m: raise ValueError("yield_rate must be greater than negative coupon frequency")
    with localcontext(_CONTEXT):
        base = 1 + yield_rate / m
        points = []
        for flow in generate_schedule(bond, rules):
            if flow.payment_date > valuation_date:
                t = year_fraction(valuation_date, flow.payment_date, rules.day_count_convention)
                pv = flow.total_amount / (base ** (m * t))
                points.append((t, pv))
        if not points: raise ValueError("bond has no future cash flows")
        price = sum((pv for _, pv in points), Decimal(0))
        macaulay = sum((t * pv for t, pv in points), Decimal(0)) / price
        modified = macaulay / base
        convexity = sum((pv * t * (t + 1 / m) for t, pv in points), Decimal(0)) / (price * base ** 2)
        return BondRiskMetrics(bond_identifier=bond.identifier, valuation_date=valuation_date,
            yield_to_maturity=yield_rate, present_value=price, macaulay_duration=macaulay,
            modified_duration=modified, convexity=convexity)
