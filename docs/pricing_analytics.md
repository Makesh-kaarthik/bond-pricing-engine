# Pricing analytics

WP05 provides yield-based valuation, YTM, duration, convexity, finite-difference sensitivity, and explicit midpoint arc price elasticity. Yield is nominal annual yield compounded at the bond coupon frequency, with
`PV = sum(CF / (1 + y/m) ** (m*t))`; `t` uses the selected `ScheduleRules` day-count convention. The base must be positive (`y > -m`).

YTM uses adaptive geometric positive-yield bracketing, progressive negative-yield bracketing toward (but never at) `-m`, and Decimal bisection. Bracket expansion has a finite iteration safety limit. Successful convergence requires both the requested relative price error and yield bracket-width tolerance. If a midpoint stagnates at Decimal precision, both bracket endpoints are evaluated and the endpoint with the smaller relative pricing error may be returned only when both tolerances are satisfied; otherwise convergence fails explicitly. For positive contractual cash flows, price is strictly decreasing in yield, so a valid bracket has a unique solution. Near `-m`, available Decimal precision can prevent further progress and the solver fails explicitly. Macaulay duration is `sum(t*PV)/P`, modified duration is Macaulay divided by `(1+y/m)`, and convexity is `sum(PV*t*(t+1/m))/(P*(1+y/m)^2)`. Sensitivity reprices at plus/minus one basis point; DV01 is the positive loss from the upward bump.

Elasticity is separately calculated from two observed price/quantity pairs using midpoint arc elasticity. Decimal, integer, and numeric-string inputs are accepted; floats and booleans are rejected to prevent binary floating-point contamination. It does not infer demand from bond analytics or forecast demand. All calculations use isolated 34-digit `Decimal` contexts and half-even rounding.

The layer supports fixed-rate bullet bonds only. It does not calculate clean price or accrued interest and does not support floating-rate, amortizing, callable, puttable, embedded-option, or demand-forecasting models.
