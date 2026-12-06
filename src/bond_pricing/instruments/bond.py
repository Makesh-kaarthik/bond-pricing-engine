from datetime import date
from decimal import Decimal
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bond_pricing.instruments.conventions import CouponFrequency


class Bond(BaseModel):
    """Validated fixed-rate bond terms.

    coupon_rate is an annual decimal rate: Decimal("0.05") means 5%.
    face_value is expressed in the bond's currency.
    """

    model_config = ConfigDict(frozen=True)

    identifier: str = Field(min_length=1)
    face_value: Decimal = Decimal("100")
    coupon_rate: Decimal
    issue_date: date
    maturity_date: date
    coupon_frequency: CouponFrequency = CouponFrequency.SEMIANNUAL
    currency: str = "USD"

    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("identifier cannot be blank")
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", value):
            raise ValueError("currency must be a three-letter currency code")
        return value

    @model_validator(mode="after")
    def validate_financial_terms(self):
        if self.face_value <= Decimal("0"):
            raise ValueError("face_value must be positive")
        if self.coupon_rate < Decimal("0"):
            raise ValueError("coupon_rate cannot be negative")
        if self.issue_date >= self.maturity_date:
            raise ValueError("issue_date must precede maturity_date")
        return self
