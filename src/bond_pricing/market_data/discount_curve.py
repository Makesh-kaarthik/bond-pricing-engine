from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


_CURVE_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)


class DiscountCurveNode(BaseModel):
    model_config = ConfigDict(frozen=True)

    maturity_date: date
    discount_factor: Decimal

    @field_validator("maturity_date", mode="before")
    @classmethod
    def reject_datetime(cls, value):
        if isinstance(value, datetime):
            raise TypeError("maturity_date must be a datetime.date, not a datetime")
        return value

    @field_validator("discount_factor")
    @classmethod
    def validate_discount_factor(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("discount_factor must be finite")
        if value <= 0:
            raise ValueError("discount_factor must be strictly positive")
        return value


class DiscountCurve(BaseModel):
    model_config = ConfigDict(frozen=True)

    curve_id: str = Field(min_length=1)
    valuation_date: date
    currency: str
    nodes: tuple[DiscountCurveNode, ...]

    @field_validator("curve_id")
    @classmethod
    def validate_curve_id(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("curve_id cannot be blank")
        return value

    @field_validator("valuation_date", mode="before")
    @classmethod
    def reject_valuation_datetime(cls, value):
        if isinstance(value, datetime):
            raise TypeError("valuation_date must be a datetime.date, not a datetime")
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        if len(value) != 3 or not value.isalpha() or value != value.upper():
            raise ValueError("currency must contain exactly three uppercase alphabetic characters")
        return value

    @field_validator("nodes", mode="before")
    @classmethod
    def require_nodes(cls, value):
        if not value:
            raise ValueError("nodes must contain at least one curve node")
        return tuple(value)

    @model_validator(mode="after")
    def validate_nodes(self):
        previous_date = self.valuation_date
        for node in self.nodes:
            if node.maturity_date <= self.valuation_date:
                raise ValueError("node maturities must be strictly after valuation_date")
            if node.maturity_date <= previous_date:
                raise ValueError("node maturities must be strictly increasing")
            previous_date = node.maturity_date
        return self


def get_discount_factor(curve: DiscountCurve, target_date: date) -> Decimal:
    if not isinstance(curve, DiscountCurve):
        raise TypeError("curve must be a DiscountCurve")
    if isinstance(target_date, datetime) or not isinstance(target_date, date):
        raise TypeError("target_date must be a datetime.date, not a datetime")
    if target_date < curve.valuation_date:
        raise ValueError("target_date cannot precede valuation_date")
    if target_date > curve.nodes[-1].maturity_date:
        raise ValueError("target_date cannot exceed the final curve-node maturity")
    if target_date == curve.valuation_date:
        return Decimal("1")

    for node in curve.nodes:
        if target_date == node.maturity_date:
            return node.discount_factor

    left_date = curve.valuation_date
    left_factor = Decimal("1")
    for right_node in curve.nodes:
        if target_date < right_node.maturity_date:
            with localcontext(_CURVE_CONTEXT):
                weight = Decimal((target_date - left_date).days) / Decimal((right_node.maturity_date - left_date).days)
                log_factor = left_factor.ln() + weight * (right_node.discount_factor.ln() - left_factor.ln())
                return log_factor.exp()
        left_date = right_node.maturity_date
        left_factor = right_node.discount_factor
    raise ValueError("target_date cannot exceed the final curve-node maturity")
