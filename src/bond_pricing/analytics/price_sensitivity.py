from decimal import Decimal, localcontext

from pydantic import BaseModel, ConfigDict

from .yield_analytics import _CONTEXT, price_from_yield


class PriceSensitivityResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    base_price: Decimal
    price_up: Decimal
    price_down: Decimal
    price_derivative: Decimal
    dv01: Decimal
    percentage_price_change: Decimal

def calculate_price_sensitivity(bond, valuation_date, yield_rate, schedule_rules=None, *, yield_bump=Decimal("0.0001")):
    if not isinstance(yield_bump, Decimal) or not yield_bump.is_finite() or yield_bump <= 0:
        raise ValueError("yield_bump must be finite and positive")
    with localcontext(_CONTEXT):
        base = price_from_yield(bond, valuation_date, yield_rate, schedule_rules)
        up = price_from_yield(bond, valuation_date, yield_rate + yield_bump, schedule_rules)
        down = price_from_yield(bond, valuation_date, yield_rate - yield_bump, schedule_rules)
        return PriceSensitivityResult(base_price=base, price_up=up, price_down=down,
            price_derivative=(up - down) / (2 * yield_bump), dv01=base - up,
            percentage_price_change=(up - base) / base * 100)
