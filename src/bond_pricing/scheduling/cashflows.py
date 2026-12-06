from datetime import date
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, model_validator


class PaymentType(str, Enum):
    COUPON = "COUPON"
    PRINCIPAL = "PRINCIPAL"
    COUPON_AND_PRINCIPAL = "COUPON_AND_PRINCIPAL"


class CashFlow(BaseModel):
    model_config = ConfigDict(frozen=True)

    period_number: int
    accrual_start: date
    accrual_end: date
    payment_date: date
    year_fraction: Decimal
    coupon_amount: Decimal
    principal_amount: Decimal
    total_amount: Decimal
    payment_type: PaymentType

    @model_validator(mode="after")
    def validate_values(self):
        if self.period_number < 1:
            raise ValueError("period_number must be positive")
        if self.accrual_start >= self.accrual_end:
            raise ValueError("accrual_start must precede accrual_end")
        if self.payment_date < self.accrual_end:
            raise ValueError("payment_date cannot precede accrual_end")
        if self.year_fraction < 0 or self.coupon_amount < 0 or self.principal_amount < 0:
            raise ValueError("cash-flow amounts and year_fraction cannot be negative")
        if self.total_amount != self.coupon_amount + self.principal_amount:
            raise ValueError("total_amount must equal coupon_amount plus principal_amount")
        expected_type = (
            PaymentType.COUPON_AND_PRINCIPAL
            if self.coupon_amount and self.principal_amount
            else PaymentType.PRINCIPAL
            if self.principal_amount
            else PaymentType.COUPON
        )
        if self.payment_type is not expected_type:
            raise ValueError("payment_type is inconsistent with cash-flow amounts")
        return self
