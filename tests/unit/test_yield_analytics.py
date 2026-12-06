from datetime import date
from decimal import ROUND_DOWN, Context, Decimal, localcontext

import pytest

from bond_pricing.analytics import calculate_yield_to_maturity, price_from_yield, yield_analytics
from bond_pricing.instruments import Bond, CouponFrequency
from bond_pricing.scheduling import ScheduleRules, StubConvention


def bond(**overrides):
    values = {"identifier": "Y", "face_value": Decimal(100), "coupon_rate": Decimal("0.06"),
                  "issue_date": date(2025, 1, 1), "maturity_date": date(2027, 1, 1),
                  "coupon_frequency": CouponFrequency.SEMIANNUAL, "currency": "USD"}
    values.update(overrides)
    return Bond(**values)


def independent_price(b, valuation, y, rules=None):
    rules = rules or ScheduleRules()
    m = Decimal(int(b.coupon_frequency))
    total = Decimal(0)
    from bond_pricing.scheduling import generate_schedule, year_fraction
    with localcontext(Context(prec=34)):
        for flow in generate_schedule(b, rules):
            if flow.payment_date > valuation:
                t = year_fraction(valuation, flow.payment_date, rules.day_count_convention)
                total += flow.total_amount / (Decimal(1) + y / m) ** (m * t)
    return total


@pytest.mark.parametrize("frequency", [CouponFrequency.ANNUAL, CouponFrequency.SEMIANNUAL, CouponFrequency.QUARTERLY])
def test_price_matches_independent_formula(frequency):
    b = bond(coupon_frequency=frequency)
    y = Decimal("0.04")
    assert price_from_yield(b, b.issue_date, y) == independent_price(b, b.issue_date, y)


def test_zero_coupon_and_negative_yield():
    b = bond(coupon_rate=Decimal(0))
    y = Decimal("-0.01")
    assert price_from_yield(b, b.issue_date, y) > b.face_value


def test_valuation_date_excludes_paid_and_same_day_flows():
    b = bond(issue_date=date(2024, 1, 1))
    value = date(2025, 7, 1)
    expected = independent_price(b, value, Decimal("0.05"))
    assert price_from_yield(b, value, Decimal("0.05")) == expected


def test_stub_schedule_supported():
    b = bond(issue_date=date(2025, 1, 15), maturity_date=date(2027, 1, 31))
    rules = ScheduleRules(stub_convention=StubConvention.LONG_FIRST)
    assert price_from_yield(b, b.issue_date, Decimal("0.05"), rules) > 0


def test_invalid_yield_and_valuation_rejected():
    with pytest.raises(ValueError): price_from_yield(bond(), date(2024, 12, 31), Decimal("0.05"))
    with pytest.raises(ValueError): price_from_yield(bond(), date(2025, 1, 1), Decimal(-2))


@pytest.mark.parametrize("known", [Decimal("0.05"), Decimal("-0.01")])
def test_ytm_recovers_known_yield(known):
    b = bond()
    target = independent_price(b, b.issue_date, known)
    result = calculate_yield_to_maturity(b, b.issue_date, target)
    assert abs(result.yield_to_maturity - known) < Decimal("1e-25")
    assert abs(result.model_price - target) / target < Decimal("1e-25")


def test_ytm_validation_and_iteration_failure():
    b = bond()
    with pytest.raises(ValueError): calculate_yield_to_maturity(b, b.issue_date, Decimal(0))
    with pytest.raises(ValueError): calculate_yield_to_maturity(b, b.issue_date, Decimal(100), yield_tolerance=Decimal(0))
    with pytest.raises(ValueError): calculate_yield_to_maturity(b, b.issue_date, Decimal(100), max_iterations=1)


def test_determinism_and_context_isolation():
    b = bond()
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 6, ROUND_DOWN
        before = (ctx.prec, ctx.rounding)
        first = price_from_yield(b, b.issue_date, Decimal("0.05"))
        second = price_from_yield(b, b.issue_date, Decimal("0.05"))
        assert first == second and (ctx.prec, ctx.rounding) == before


def test_extreme_positive_yield_uses_adaptive_bracketing():
    b = bond(face_value=Decimal(100), coupon_rate=Decimal(0), maturity_date=date(2026, 1, 1))
    target = Decimal("1e-20")
    result = calculate_yield_to_maturity(b, b.issue_date, target, yield_tolerance=Decimal("1e-20"))
    assert abs(result.yield_to_maturity - Decimal(199999999998)) < Decimal("1e-20")
    assert abs(result.model_price - target) / target < Decimal("1e-28")


def test_progressive_negative_bracketing_and_precision_limit():
    b = bond(face_value=Decimal(100), coupon_rate=Decimal(0), maturity_date=date(2026, 1, 1))
    result = calculate_yield_to_maturity(
        b, b.issue_date, Decimal("1e63"), relative_price_tolerance=Decimal("0.01"),
        yield_tolerance=Decimal("1e-32"),
    )
    assert result.yield_to_maturity > Decimal(-2)
    assert abs(result.model_price - Decimal("1e63")) / Decimal("1e63") <= Decimal("0.01")
    with pytest.raises(ValueError, match="stagnated|precision"):
        calculate_yield_to_maturity(
            b, b.issue_date, Decimal("1e63"), relative_price_tolerance=Decimal("0.01"),
            yield_tolerance=Decimal("1e-34"),
        )


def test_midpoint_stagnation_returns_best_endpoint_deterministically():
    b = bond(face_value=Decimal(100), coupon_rate=Decimal(0), maturity_date=date(2026, 1, 1))
    kwargs = {"relative_price_tolerance": Decimal("0.01"), "yield_tolerance": Decimal("1e-33")}
    first = calculate_yield_to_maturity(b, b.issue_date, Decimal("1e63"), **kwargs)
    second = calculate_yield_to_maturity(b, b.issue_date, Decimal("1e63"), **kwargs)
    assert first == second
    assert first.yield_to_maturity > Decimal(-2)
    assert abs(first.model_price - Decimal("1e63")) / Decimal("1e63") <= Decimal("0.01")
    assert first.model_price == price_from_yield(b, b.issue_date, first.yield_to_maturity)


@pytest.mark.parametrize("value", [0, -1, True, False, Decimal(1), "1"])
def test_max_iterations_requires_positive_integer(value):
    b = bond()
    with pytest.raises(ValueError, match="max_iterations"):
        calculate_yield_to_maturity(b, b.issue_date, Decimal(100), max_iterations=value)


def test_positive_max_iterations_is_accepted():
    b = bond()
    result = calculate_yield_to_maturity(b, b.issue_date, Decimal(100), max_iterations=1,
        yield_tolerance=Decimal(1), relative_price_tolerance=Decimal(1))
    assert result.iterations == 1


def test_ytm_prepares_schedule_and_year_fractions_once(monkeypatch):
    b = bond(maturity_date=date(2030, 1, 1))
    target = price_from_yield(b, b.issue_date, Decimal("0.04"))
    original_schedule = yield_analytics.generate_schedule
    original_year_fraction = yield_analytics.year_fraction
    future_flows = tuple(flow for flow in original_schedule(b, ScheduleRules())
                         if flow.payment_date > b.issue_date)
    calls = {"schedule": 0, "year_fraction": 0}

    def schedule_spy(*args, **kwargs):
        calls["schedule"] += 1
        return original_schedule(*args, **kwargs)

    def year_fraction_spy(*args, **kwargs):
        calls["year_fraction"] += 1
        return original_year_fraction(*args, **kwargs)

    monkeypatch.setattr(yield_analytics, "generate_schedule", schedule_spy)
    monkeypatch.setattr(yield_analytics, "year_fraction", year_fraction_spy)
    result = calculate_yield_to_maturity(b, b.issue_date, target)

    assert result.iterations > 1
    assert calls["schedule"] == 1
    assert calls["year_fraction"] == len(future_flows)
