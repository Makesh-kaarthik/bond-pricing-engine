from decimal import Decimal, localcontext

from pydantic import BaseModel, ConfigDict

from .yield_analytics import _CONTEXT


class PriceElasticityResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    base_price: Decimal
    shocked_price: Decimal
    base_quantity: Decimal
    shocked_quantity: Decimal
    elasticity: Decimal

def calculate_price_elasticity(base_price, shocked_price, base_quantity, shocked_quantity):
    inputs = (base_price, shocked_price, base_quantity, shocked_quantity)
    if any(isinstance(value, (bool, float)) for value in inputs):
        raise TypeError("inputs must not be float or bool")
    try: values = tuple(value if isinstance(value, Decimal) else Decimal(value) for value in inputs)
    except Exception as exc: raise TypeError("inputs must be Decimal-compatible") from exc
    p1, p2, q1, q2 = values
    if any(not v.is_finite() for v in values): raise ValueError("inputs must be finite")
    if p1 <= 0 or p2 <= 0 or p1 == p2: raise ValueError("prices must be positive and different")
    if q1 < 0 or q2 < 0 or q1 == 0 and q2 == 0: raise ValueError("quantities must be nonnegative and not both zero")
    with localcontext(_CONTEXT):
        elasticity = ((q2 - q1) / ((q1 + q2) / 2)) / ((p2 - p1) / ((p1 + p2) / 2))
        return PriceElasticityResult(base_price=p1, shocked_price=p2, base_quantity=q1, shocked_quantity=q2, elasticity=elasticity)
