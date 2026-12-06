from datetime import date
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

import pytest

from bond_pricing.instruments import Bond, CouponFrequency
from bond_pricing.scheduling import CashFlow, PaymentType, ScheduleRules, generate_schedule, validate_schedule


@pytest.mark.parametrize("frequency", list(CouponFrequency))
def test_generated_schedule_invariants(frequency):
    bond = Bond(
        identifier=f"INV-{frequency.name}",
        face_value=Decimal("250"),
        coupon_rate=Decimal("0.04"),
        issue_date=date(2020, 1, 31),
        maturity_date=date(2022, 1, 31),
        coupon_frequency=frequency,
    )
    schedule = generate_schedule(bond, ScheduleRules(end_of_month=True))
    assert schedule
    assert [flow.payment_date for flow in schedule] == sorted(flow.payment_date for flow in schedule)
    assert len({flow.payment_date for flow in schedule}) == len(schedule)
    assert sum(flow.principal_amount for flow in schedule) == bond.face_value
    assert schedule[-1].accrual_end == bond.maturity_date
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        for previous, current in zip(schedule, schedule[1:]):
            assert previous.accrual_end == current.accrual_start
            assert current.accrual_start < current.accrual_end
            assert current.total_amount == current.coupon_amount + current.principal_amount


def _base_schedule():
    bond = Bond(
        identifier="MALFORMED",
        face_value=Decimal("250"),
        coupon_rate=Decimal("0.04"),
        issue_date=date(2020, 1, 31),
        maturity_date=date(2021, 1, 31),
        coupon_frequency=CouponFrequency.SEMIANNUAL,
    )
    return bond, generate_schedule(bond, ScheduleRules())


def test_validator_rejects_first_start_after_issue():
    bond, schedule = _base_schedule()
    malformed = schedule[0].model_copy(update={"accrual_start": date(2020, 2, 1)})
    with pytest.raises(ValueError, match="issue_date"):
        validate_schedule(bond, (malformed, *schedule[1:]))


def test_validator_rejects_principal_payment_after_maturity():
    bond, schedule = _base_schedule()
    malformed = schedule[-1].model_copy(update={"payment_date": date(2021, 2, 1)})
    with pytest.raises(ValueError, match="maturity_date"):
        validate_schedule(bond, (*schedule[:-1], malformed))


def test_validator_rejects_out_of_order_payment_dates():
    bond, schedule = _base_schedule()
    first = schedule[0].model_copy(update={"payment_date": date(2021, 2, 1)})
    with pytest.raises(ValueError, match="nondecreasing"):
        validate_schedule(bond, (first, schedule[1]))


def test_validator_rejects_schedule_not_covering_full_bond_life():
    bond, schedule = _base_schedule()
    with pytest.raises(ValueError, match="maturity"):
        validate_schedule(bond, (schedule[0],))
