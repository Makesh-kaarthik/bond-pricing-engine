from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bond_pricing.instruments import Bond, CouponFrequency


def valid_bond(**overrides):
    values = {
        "identifier": "TEST-001",
        "face_value": Decimal("1000"),
        "coupon_rate": Decimal("0.05"),
        "issue_date": date(2025, 1, 1),
        "maturity_date": date(2030, 1, 1),
        "coupon_frequency": CouponFrequency.SEMIANNUAL,
        "currency": "USD",
    }
    values.update(overrides)
    return Bond(**values)


def test_valid_bond_constructs():
    bond = valid_bond()
    assert bond.face_value == Decimal("1000")
    assert bond.coupon_rate == Decimal("0.05")
    assert bond.coupon_frequency == CouponFrequency.SEMIANNUAL


def test_currency_is_normalized():
    bond = valid_bond(currency=" eur ")
    assert bond.currency == "EUR"


def test_blank_identifier_rejected():
    with pytest.raises(ValidationError):
        valid_bond(identifier="   ")


def test_nonpositive_face_value_rejected():
    with pytest.raises(ValidationError):
        valid_bond(face_value=Decimal("0"))


def test_negative_coupon_rejected():
    with pytest.raises(ValidationError):
        valid_bond(coupon_rate=Decimal("-0.01"))


def test_maturity_must_follow_issue_date():
    with pytest.raises(ValidationError):
        valid_bond(maturity_date=date(2024, 1, 1))


def test_invalid_currency_rejected():
    with pytest.raises(ValidationError):
        valid_bond(currency="US")


def test_model_is_immutable():
    bond = valid_bond()
    with pytest.raises(ValidationError):
        bond.coupon_rate = Decimal("0.06")
