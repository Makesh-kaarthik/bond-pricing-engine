# Discount curve foundation

This module represents supplied discount-factor observations and provides deterministic discount-factor lookup and interpolation. It does not ingest live market data; curve nodes are caller-supplied input observations.

`DiscountCurveNode` contains a maturity date and a finite, strictly positive Decimal discount factor. Discount factors above one are allowed for negative-rate scenarios. `DiscountCurve` contains a nonblank identifier, a valuation date, a three-letter uppercase currency, and at least one strictly increasing node after valuation.

The valuation date has discount factor `Decimal("1")`. Exact node dates return their stored discount factors. Dates between valuation and the first node use valuation as an implicit `(valuation_date, 1)` node. Dates between two nodes use log-linear interpolation:

`DF(t) = exp(ln(DF1) + w × (ln(DF2) - ln(DF1)))`

where `w` is the ACT/365F elapsed-day ratio. Dates before valuation or after the final node are rejected; no extrapolation is performed.

All interpolation calculations use an isolated Decimal context with precision 34 and ROUND_HALF_EVEN. The caller's Decimal context and the process-wide context are not modified.

The foundation does not implement market quote ingestion, yield-to-discount-factor bootstrapping, forward-rate construction, multiple curve selection or hierarchies, bond pricing, yield-to-maturity, accrued interest, or business-day adjustments.
