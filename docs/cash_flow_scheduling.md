# Cash-flow scheduling

The scheduler creates immutable contractual cash-flow records from a fixed-rate `Bond` and `ScheduleRules`. Coupon frequencies map to calendar-month periods: annual 12 months, semiannual 6, quarterly 3, and monthly 1.

Dates are generated from a stable issue-date anchor using calendar-month arithmetic. With end-of-month anchoring enabled, an end-of-month issue date remains end-of-month. Payment dates currently equal accrual period end dates.

`NONE` requires maturity to be a regular coupon date. `SHORT_FIRST` and `LONG_FIRST` use dates generated backward from maturity; `SHORT_FIRST` retains an initial short period and `LONG_FIRST` combines it with the next regular period. `SHORT_LAST` and `LONG_LAST` use dates generated forward from issue; `SHORT_LAST` retains a final short period and `LONG_LAST` combines it with the preceding regular period. Ambiguous requests are rejected.

Coupon amounts are `face_value × coupon_rate × year_fraction`, calculated with Decimal precision 34 and ROUND_HALF_EVEN in an isolated local context. No currency-minor-unit rounding is performed. A bullet bond has one full principal repayment at maturity, included with the final coupon.

Schedules are validated for ordering, contiguity, maturity, coupon consistency, payment timing, principal uniqueness, and total reconciliation.

Business-day calendars, holiday adjustments, amortizing principal, callable bonds, floating-rate bonds, and market-specific conventions are not implemented. Pricing, accrued interest, and yield analytics are outside this module.
