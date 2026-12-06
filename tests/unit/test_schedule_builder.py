from datetime import date
from decimal import Decimal, ROUND_DOWN, Context, getcontext, localcontext

import pytest

from bond_pricing.instruments import Bond, CouponFrequency
from bond_pricing.scheduling import (
    CashFlow,
    DayCountConvention,
    PaymentType,
    ScheduleRules,
    StubConvention,
    generate_schedule,
)


def make_bond(**overrides):
    values = dict(
        identifier="SCHEDULE-001",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.06"),
        issue_date=date(2023, 1, 31),
        maturity_date=date(2025, 1, 31),
        coupon_frequency=CouponFrequency.SEMIANNUAL,
    )
    values.update(overrides)
    return Bond(**values)


@pytest.mark.parametrize(
    ("frequency", "months", "maturity"),
    [
        (CouponFrequency.ANNUAL, 12, date(2025, 1, 31)),
        (CouponFrequency.SEMIANNUAL, 6, date(2025, 1, 31)),
        (CouponFrequency.QUARTERLY, 3, date(2024, 1, 31)),
        (CouponFrequency.MONTHLY, 1, date(2023, 7, 31)),
    ],
)
def test_regular_frequencies(frequency, months, maturity):
    bond = make_bond(coupon_frequency=frequency, maturity_date=maturity)
    schedule = generate_schedule(bond, ScheduleRules(end_of_month=True))
    assert schedule[-1].accrual_end == maturity
    assert all((flow.accrual_end.month - flow.accrual_start.month) % 12 == months % 12 or months == 12 for flow in schedule)


def test_monthly_regular_schedule_uses_original_anchor_without_eom():
    bond = make_bond(
        issue_date=date(2023, 1, 31),
        maturity_date=date(2024, 1, 31),
        coupon_frequency=CouponFrequency.MONTHLY,
    )
    schedule = generate_schedule(bond, ScheduleRules(end_of_month=False))
    assert [flow.accrual_end for flow in schedule] == [
        date(2023, 2, 28), date(2023, 3, 31), date(2023, 4, 30),
        date(2023, 5, 31), date(2023, 6, 30), date(2023, 7, 31),
        date(2023, 8, 31), date(2023, 9, 30), date(2023, 10, 31),
        date(2023, 11, 30), date(2023, 12, 31), date(2024, 1, 31),
    ]
    assert len(schedule) == 12


def test_quarterly_regular_schedule_uses_original_anchor_without_eom():
    bond = make_bond(
        issue_date=date(2023, 1, 31),
        maturity_date=date(2024, 1, 31),
        coupon_frequency=CouponFrequency.QUARTERLY,
    )
    schedule = generate_schedule(bond, ScheduleRules(end_of_month=False))
    assert [flow.accrual_end for flow in schedule] == [
        date(2023, 4, 30), date(2023, 7, 31), date(2023, 10, 31), date(2024, 1, 31),
    ]
    assert len(schedule) == 4


@pytest.mark.parametrize("stub", [StubConvention.SHORT_FIRST, StubConvention.LONG_FIRST])
def test_first_stubs(stub):
    bond = make_bond(issue_date=date(2023, 1, 15), maturity_date=date(2025, 1, 31))
    schedule = generate_schedule(bond, ScheduleRules(stub_convention=stub))
    assert schedule[-1].accrual_end == bond.maturity_date
    assert schedule[0].accrual_start == bond.issue_date


@pytest.mark.parametrize("stub", [StubConvention.SHORT_LAST, StubConvention.LONG_LAST])
def test_last_stubs(stub):
    bond = make_bond(issue_date=date(2023, 1, 31), maturity_date=date(2025, 1, 15))
    schedule = generate_schedule(bond, ScheduleRules(stub_convention=stub))
    assert schedule[-1].accrual_end == bond.maturity_date


def test_coupon_and_principal_at_maturity():
    schedule = generate_schedule(make_bond(), ScheduleRules())
    assert schedule[-1].payment_type is PaymentType.COUPON_AND_PRINCIPAL
    assert schedule[-1].principal_amount == Decimal("1000")
    assert sum(flow.principal_amount for flow in schedule) == Decimal("1000")


def test_zero_coupon_and_eom_schedule():
    bond = make_bond(coupon_rate=Decimal("0"), maturity_date=date(2024, 1, 31))
    schedule = generate_schedule(bond, ScheduleRules(end_of_month=True))
    assert all(flow.coupon_amount == Decimal("0") for flow in schedule)
    assert schedule[-1].payment_type is PaymentType.PRINCIPAL
    assert schedule[0].accrual_end == date(2023, 7, 31)


def test_leap_year_and_context_isolation():
    bond = make_bond(issue_date=date(2024, 2, 29), maturity_date=date(2025, 2, 28), coupon_frequency=CouponFrequency.ANNUAL)
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        before = (context.prec, context.rounding)
        schedule = generate_schedule(bond, ScheduleRules(end_of_month=True))
        assert (context.prec, context.rounding) == before
    assert schedule[-1].accrual_end == date(2025, 2, 28)


def test_schedule_is_immutable_and_deterministic():
    bond = make_bond()
    rules = ScheduleRules()
    first = generate_schedule(bond, rules)
    second = generate_schedule(bond, rules)
    assert isinstance(first, tuple)
    assert first == second
    with pytest.raises(TypeError):
        first[0] = first[0]


def test_none_rejects_irregular_maturity():
    bond = make_bond(maturity_date=date(2025, 1, 15))
    with pytest.raises(ValueError, match="regular coupon date"):
        generate_schedule(bond, ScheduleRules(stub_convention=StubConvention.NONE))


def test_regular_long_first_does_not_merge_periods():
    schedule = generate_schedule(make_bond(), ScheduleRules(stub_convention=StubConvention.LONG_FIRST))
    assert len(schedule) == 4
    assert schedule[0].accrual_end == date(2023, 7, 31)
    assert schedule[1].accrual_start == date(2023, 7, 31)


def test_regular_long_last_does_not_merge_periods():
    schedule = generate_schedule(make_bond(), ScheduleRules(stub_convention=StubConvention.LONG_LAST))
    assert len(schedule) == 4
    assert schedule[-1].accrual_start == date(2024, 7, 31)


def test_genuine_long_first_merges_initial_stub():
    bond = make_bond(issue_date=date(2023, 1, 15))
    schedule = generate_schedule(bond, ScheduleRules(stub_convention=StubConvention.LONG_FIRST))
    assert schedule[0].accrual_end == date(2023, 7, 31)


def test_genuine_long_last_merges_final_stub():
    bond = make_bond(maturity_date=date(2025, 1, 15))
    schedule = generate_schedule(bond, ScheduleRules(stub_convention=StubConvention.LONG_LAST))
    assert schedule[-1].accrual_start == date(2024, 1, 31)


@pytest.mark.parametrize(
    ("maturity", "stub", "message"),
    [
        (date(2023, 7, 15), StubConvention.LONG_FIRST, "LONG_FIRST"),
        (date(2023, 7, 15), StubConvention.LONG_LAST, "LONG_LAST"),
    ],
)
def test_long_stub_requires_adjacent_regular_period(maturity, stub, message):
    bond = make_bond(maturity_date=maturity)
    with pytest.raises(ValueError, match=message):
        generate_schedule(bond, ScheduleRules(stub_convention=stub))


def test_leap_year_end_of_month_monthly_boundaries():
    bond = make_bond(
        issue_date=date(2024, 1, 31),
        maturity_date=date(2024, 3, 31),
        coupon_frequency=CouponFrequency.MONTHLY,
    )
    schedule = generate_schedule(bond, ScheduleRules(end_of_month=True))
    assert [(flow.accrual_start, flow.accrual_end) for flow in schedule] == [
        (date(2024, 1, 31), date(2024, 2, 29)),
        (date(2024, 2, 29), date(2024, 3, 31)),
    ]