# Deterministic bond pricing

This package calculates the present value of future contractual cash flows for fixed-rate bullet bonds using a supplied discount curve. It does not calculate yield-to-maturity, clean or dirty price, accrued interest, duration, convexity, or price elasticity.

## API

```python
from bond_pricing.pricing import price_bond

result = price_bond(bond, curve, schedule_rules=None)
```

The engine reuses the existing contractual schedule generator and discount-curve lookup. It does not create a second cash-flow generator.

For each included cash flow:

`present value = contractual total amount × discount factor`

The result is the full present value for the bond's face amount, expressed in the bond's currency. It is not normalized per 100 and is not labeled clean or dirty.

The curve valuation date is the pricing valuation date. Cash flows with `payment_date <= valuation_date` are excluded; only cash flows strictly after valuation are included. A valuation date before issue or on/after maturity is rejected. Bond and curve currencies must match exactly, with no FX conversion.

All arithmetic uses an isolated Decimal context with precision 34 and ROUND_HALF_EVEN. The caller's Decimal context is not modified. Curve lookup retains its no-extrapolation behavior, so uncovered future payments raise an error.

Unsupported functionality includes yield-to-maturity, clean/dirty price distinction, accrued interest, duration, convexity, price elasticity, floating-rate bonds, amortizing bonds, callable bonds, FX conversion, market quote ingestion, curve bootstrapping, business-day adjustments, payment lags, and intraday settlement conventions.
