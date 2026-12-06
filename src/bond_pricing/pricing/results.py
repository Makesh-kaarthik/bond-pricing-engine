from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


_PRICING_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)


class DiscountedCashFlow(BaseModel):
    model_config = ConfigDict(frozen=True)

    period_number: int
    payment_date: date
    coupon_amount: Decimal
    principal_amount: Decimal
    total_amount: Decimal
    discount_factor: Decimal
    present_value: Decimal

    @field_validator("payment_date", mode="before")
    @classmethod
    def reject_datetime(cls, value):
        if isinstance(value, datetime):
            raise TypeError("payment_date must be a datetime.date, not a datetime")
        return value

    @model_validator(mode="after")
    def validate_values(self):
        if self.period_number < 1:
            raise ValueError("period_number must be positive")
        for name, value in (
            ("coupon_amount", self.coupon_amount),
            ("principal_amount", self.principal_amount),
            ("total_amount", self.total_amount),
            ("discount_factor", self.discount_factor),
            ("present_value", self.present_value),
        ):
            if not value.is_finite():
                raise ValueError(f"{name} must be finite")
        if self.coupon_amount < 0 or self.principal_amount < 0:
            raise ValueError("coupon_amount and principal_amount cannot be negative")
        if self.discount_factor <= 0:
            raise ValueError("discount_factor must be strictly positive")
        with localcontext(_PRICING_CONTEXT):
            expected_total_amount = self.coupon_amount + self.principal_amount
            expected_present_value = self.total_amount * self.discount_factor
        if self.total_amount != expected_total_amount:
            raise ValueError("total_amount must equal coupon_amount plus principal_amount")
        if self.present_value != expected_present_value:
            raise ValueError("present_value must equal total_amount multiplied by discount_factor")
        return self


class BondPriceResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    bond_identifier: str = Field(min_length=1)
    curve_id: str = Field(min_length=1)
    valuation_date: date
    currency: str
    present_value: Decimal
    discounted_cashflows: tuple[DiscountedCashFlow, ...]

    @field_validator("bond_identifier", "curve_id")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("identifier cannot be blank")
        return value

    @field_validator("valuation_date", mode="before")
    @classmethod
    def reject_datetime(cls, value):
        if isinstance(value, datetime):
            raise TypeError("valuation_date must be a datetime.date, not a datetime")
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        if len(value) != 3 or not value.isalpha() or value != value.upper():
            raise ValueError("currency must contain exactly three uppercase alphabetic characters")
        return value

    @field_validator("discounted_cashflows", mode="before")
    @classmethod
    def require_cashflows(cls, value):
        if not value:
            raise ValueError("discounted_cashflows must contain at least one cash flow")
        return tuple(value)

    @model_validator(mode="after")
    def validate_result(self):
        if not self.present_value.is_finite() or self.present_value < 0:
            raise ValueError("present_value must be finite and nonnegative")
        if any(
            current.payment_date < previous.payment_date
            for previous, current in zip(self.discounted_cashflows, self.discounted_cashflows[1:])
        ):
            raise ValueError("discounted cash flows must be ordered by payment date")
        with localcontext(_PRICING_CONTEXT):
            expected_present_value = sum(
                (cash_flow.present_value for cash_flow in self.discounted_cashflows),
                Decimal("0"),
            )
        if self.present_value != expected_present_value:
            raise ValueError("present_value must equal the sum of discounted cash-flow present values")
        return self
