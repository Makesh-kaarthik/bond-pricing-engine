# Day-count conventions

A day-count convention defines how an elapsed date interval is converted into a year fraction for financial calculations.

## Supported conventions

### ACT/360

The actual number of calendar days in the interval divided by 360:

`year fraction = actual days / 360`

### ACT/365 Fixed

The actual number of calendar days divided by 365, regardless of leap years:

`year fraction = actual days / 365`

### ACT/ACT ISDA

The interval is split at calendar-year boundaries. Each segment contributes its actual number of days divided by 365 for an ordinary year or 366 for a leap year. The segment contributions are then summed.

## Interval semantics

Intervals are half-open: `[start_date, end_date)`. The starting date is included and the ending date is excluded, matching ordinary Python date subtraction. Equal dates return `Decimal("0")`; an end date before the start date is rejected.

## Precision and validation

Calculations use `Decimal` with 34 significant digits and `ROUND_HALF_EVEN` rounding in an isolated local Decimal context. The process-wide Decimal context is not modified, and calculations do not depend on the caller's precision or rounding configuration. The API accepts `datetime.date` values but rejects `datetime` timestamps and unsupported convention types.

## Limitations

The engine currently supports only ACT/360, ACT/365F, and ACT/ACT ISDA. 30/360, 30E/360, and additional ACT/ACT variants are not implemented yet. Business-day calendars and downstream accrual, pricing, and yield calculations are outside this module's scope.
