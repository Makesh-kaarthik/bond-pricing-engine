from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext

from pydantic import BaseModel, ConfigDict

from bond_pricing.instruments import Bond
from bond_pricing.scheduling import ScheduleRules, generate_schedule, year_fraction

_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)
_MAX_BRACKET_EXPANSIONS = 256


class YieldToMaturityResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    bond_identifier: str
    valuation_date: date
    target_price: Decimal
    model_price: Decimal
    yield_to_maturity: Decimal
    compounding_frequency: int
    day_count_convention: str
    iterations: int


def _validate_inputs(bond: Bond, valuation_date: date, rules: ScheduleRules | None) -> ScheduleRules:
    if not isinstance(bond, Bond):
        raise TypeError("bond must be a Bond")
    if isinstance(valuation_date, datetime) or not isinstance(valuation_date, date):
        raise TypeError("valuation_date must be a datetime.date, not a datetime")
    if valuation_date < bond.issue_date or valuation_date >= bond.maturity_date:
        raise ValueError("valuation_date must be on or after issue_date and before maturity_date")
    if rules is not None and not isinstance(rules, ScheduleRules):
        raise TypeError("schedule_rules must be a ScheduleRules")
    return rules or ScheduleRules()


def _cashflows(bond: Bond, valuation_date: date, rules: ScheduleRules):
    prepared = _prepare_cashflows(bond, valuation_date, rules)
    if not prepared:
        raise ValueError("bond has no future cash flows")
    return prepared


def _prepare_cashflows(bond: Bond, valuation_date: date, rules: ScheduleRules):
    return tuple(
        (flow.total_amount, year_fraction(valuation_date, flow.payment_date, rules.day_count_convention))
        for flow in generate_schedule(bond, rules)
        if flow.payment_date > valuation_date
    )


def _price_from_prepared(prepared, frequency: Decimal, yield_rate: Decimal) -> Decimal:
    base = Decimal(1) + yield_rate / frequency
    return sum((amount / (base ** (frequency * time)) for amount, time in prepared), Decimal(0))


def price_from_yield(bond: Bond, valuation_date: date, yield_rate: Decimal, schedule_rules=None) -> Decimal:
    rules = _validate_inputs(bond, valuation_date, schedule_rules)
    if not isinstance(yield_rate, Decimal) or not yield_rate.is_finite():
        raise ValueError("yield_rate must be a finite Decimal")
    frequency = Decimal(int(bond.coupon_frequency))
    if yield_rate <= -frequency:
        raise ValueError("yield_rate must be greater than negative coupon frequency")
    with localcontext(_CONTEXT):
        return _price_from_prepared(_cashflows(bond, valuation_date, rules), frequency, yield_rate)


def calculate_yield_to_maturity(bond, valuation_date, target_price, schedule_rules=None, *,
                                yield_tolerance=Decimal("1e-28"),
                                relative_price_tolerance=Decimal("1e-28"), max_iterations=256):
    rules = _validate_inputs(bond, valuation_date, schedule_rules)
    if not isinstance(target_price, Decimal) or not target_price.is_finite() or target_price <= 0:
        raise ValueError("target_price must be finite and strictly positive")
    if not isinstance(yield_tolerance, Decimal) or not yield_tolerance.is_finite() or yield_tolerance <= 0:
        raise ValueError("yield_tolerance must be finite and positive")
    if not isinstance(relative_price_tolerance, Decimal) or not relative_price_tolerance.is_finite() or relative_price_tolerance <= 0:
        raise ValueError("relative_price_tolerance must be finite and positive")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("max_iterations must be positive")
    m = Decimal(int(bond.coupon_frequency))
    prepared = _cashflows(bond, valuation_date, rules)

    def price(yield_rate):
        return _price_from_prepared(prepared, m, yield_rate)

    price0 = price(Decimal(0))
    with localcontext(_CONTEXT):
        if target_price == price0:
            return YieldToMaturityResult(bond_identifier=bond.identifier, valuation_date=valuation_date,
                target_price=target_price, model_price=price0, yield_to_maturity=Decimal(0),
                compounding_frequency=int(m), day_count_convention=rules.day_count_convention.value, iterations=0)
        if target_price < price0:
            low, high = Decimal(0), Decimal(1)
            for _ in range(_MAX_BRACKET_EXPANSIONS):
                try:
                    if price(high) <= target_price:
                        break
                    high *= 2
                except (ArithmeticError, OverflowError) as exc:
                    raise ValueError("unable to bracket positive yield") from exc
            else:
                raise ValueError("unable to bracket positive yield within expansion limit")
        else:
            high = Decimal(0)
            distance = m / 2
            for _ in range(_MAX_BRACKET_EXPANSIONS):
                low = -m + distance
                if low <= -m:
                    raise ValueError("Decimal precision cannot approach the lower yield boundary")
                try:
                    if price(low) >= target_price:
                        break
                except (ArithmeticError, OverflowError) as exc:
                    raise ValueError("unable to bracket negative yield") from exc
                next_distance = distance / 2
                if next_distance == distance or -m + next_distance <= -m:
                    raise ValueError("Decimal precision cannot bracket the requested negative yield")
                distance = next_distance
            else:
                raise ValueError("unable to bracket negative yield within expansion limit")
        for iteration in range(1, max_iterations + 1):
            mid = (low + high) / 2
            if mid == low or mid == high:
                width = abs(high - low)
                try:
                    low_price = price(low)
                    high_price = price(high)
                except (ArithmeticError, OverflowError) as exc:
                    raise ValueError("yield bisection stagnated during Decimal arithmetic") from exc
                low_error = abs(low_price - target_price) / target_price
                high_error = abs(high_price - target_price) / target_price
                if low_error <= high_error:
                    candidate, candidate_price, candidate_error = low, low_price, low_error
                else:
                    candidate, candidate_price, candidate_error = high, high_price, high_error
                if width <= yield_tolerance and candidate_error <= relative_price_tolerance:
                    return YieldToMaturityResult(bond_identifier=bond.identifier, valuation_date=valuation_date,
                        target_price=target_price, model_price=candidate_price, yield_to_maturity=candidate,
                        compounding_frequency=int(m), day_count_convention=rules.day_count_convention.value,
                        iterations=iteration)
                raise ValueError("yield bisection precision stagnation prevented convergence")
            try:
                model = price(mid)
            except (ArithmeticError, OverflowError) as exc:
                raise ValueError("yield bisection failed during Decimal arithmetic") from exc
            error = abs(model - target_price) / target_price
            if error <= relative_price_tolerance and abs(high - low) <= yield_tolerance:
                return YieldToMaturityResult(bond_identifier=bond.identifier, valuation_date=valuation_date,
                    target_price=target_price, model_price=model, yield_to_maturity=mid,
                    compounding_frequency=int(m), day_count_convention=rules.day_count_convention.value, iterations=iteration)
            if model > target_price:
                low = mid
            else:
                high = mid
    raise ValueError("yield solver did not converge within max_iterations")
