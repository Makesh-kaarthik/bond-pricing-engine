from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator


class BondMarketObservation(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    isin: str
    instrument_description: str | None = None
    observation_date: date
    settlement_date: date | None = None
    trade_datetime: datetime | None = None
    measure_type: Literal["observation", "weighted_average", "last_trade"] = "observation"
    price_convention: str | None = None
    price_unit: str | None = None
    observed_price: Decimal | None = None
    weighted_average_price: Decimal | None = None
    last_trade_price: Decimal | None = None
    yield_convention: str | None = None
    observed_ytm: Decimal | None = None
    weighted_average_ytm: Decimal | None = None
    last_trade_ytm: Decimal | None = None
    trade_volume: Decimal | None = None
    trade_value: Decimal | None = None
    trade_count: int | None = None
    currency: str | None = None
    source_identifier: str
    source_dataset_name: str
    source_url: str
    retrieved_at: datetime
    source_row_reference: str
    freshness: str | None = None
    raw_source_values: tuple[tuple[str, str | None], ...] = ()

    @field_validator("isin")
    @classmethod
    def validate_isin(cls, value: str) -> str:
        value = value.strip().upper()
        if len(value) != 12 or not value.startswith("IN") or not value[2:].isalnum() or not value[-1].isdigit():
            raise ValueError("isin must be a 12-character Indian alphanumeric identifier with a numeric check digit")
        expanded = "".join(str(ord(character) - 55) if character.isalpha() else character for character in value[:-1])
        total = sum(sum(int(digit) for digit in str(int(character) * (2 if index % 2 == 0 else 1)))
                    for index, character in enumerate(reversed(expanded)))
        if (10 - total % 10) % 10 != int(value[-1]):
            raise ValueError("isin has an invalid ISO 6166 check digit")
        return value

    @field_validator("observed_price", "weighted_average_price", "last_trade_price")
    @classmethod
    def validate_price(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and (not value.is_finite() or value <= 0):
            raise ValueError("prices must be finite and strictly positive")
        return value

    @field_validator("observed_ytm", "weighted_average_ytm", "last_trade_ytm", "trade_volume", "trade_value")
    @classmethod
    def validate_financial_values(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and not value.is_finite():
            raise ValueError("financial values must be finite")
        return value

    @field_validator("trade_count")
    @classmethod
    def validate_trade_count(cls, value: int | None) -> int | None:
        if isinstance(value, bool):
            raise TypeError("trade_count must be an integer, not a boolean")
        if value is not None and (not isinstance(value, int) or value < 0):
            raise ValueError("trade_count must be nonnegative")
        return value

    @field_validator("source_identifier", "source_dataset_name", "source_url", "source_row_reference")
    @classmethod
    def require_provenance(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("provenance fields cannot be blank")
        return value.strip()

    @field_validator("observed_price", "weighted_average_price", "last_trade_price", "observed_ytm", "weighted_average_ytm", "last_trade_ytm", "trade_volume", "trade_value", mode="before")
    @classmethod
    def reject_float_or_bool(cls, value: Any) -> Any:
        if isinstance(value, (float, bool)):
            raise TypeError("financial inputs must not be floats or booleans")
        return value
