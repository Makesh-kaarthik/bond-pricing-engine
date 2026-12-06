# Evaluation runner

Run the included deterministic synthetic cases from the repository root:

```powershell
uv run --locked python -m bond_pricing
```

Use `--input path.json` to select another document and `--output results.json` to write machine-readable output instead of stdout. All financial inputs are decimal strings and all serialized financial values are strings; no binary floating-point conversion is used for financial values.

The input document has `schema_version: "1.0"` and a non-empty `cases` array. Each case contains bond terms, valuation date, discount-curve nodes, schedule rules, and a positive `target_price`. The target is the total price of one bond on the same future-cash-flow basis used by the YTM solver. It is not a clean or dirty price because accrued interest is not calculated.

The runner reports curve-based present value separately from yield-based target/model price. It then reports YTM, solver iterations, risk metrics, sensitivity/DV01, and optional midpoint price elasticity only when explicit observed price/quantity data is supplied. Elasticity is never inferred from yield sensitivity, duration, or convexity.

Each case returns `success` or a structured `error` with its case identifier. Independent cases continue evaluating, while the CLI exits nonzero if any case fails or the input document is invalid. Current limitations include no accrued-interest, business-day, floating-rate, amortizing, callable, or puttable-bond support.
