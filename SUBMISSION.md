# Yubi Bond Pricing Engine — Submission

Candidate: S M MAKESH KAARTHIK
Institution: Vellore Institute of Technology(Vellore)
Roll number: 23BCE2036
Target commit SHA: 3d9d8605955e937aaedb75dd69a641c09b06ec43
Repository: https://github.com/Makesh-kaarthik/bond-pricing-engine.git

## 1. Problem Definition

Problem 1 is a high-precision bond pricing engine. The system values fixed-rate bullet bonds from contractual cash flows and supplied discount curves, then calculates yield and risk analytics with auditable Decimal arithmetic.

## 2. Solution Approach with usecase

An evaluation JSON document describes a bond, valuation date, schedule rules, curve, and target price. The CLI validates the document, builds schedules, prices cash flows, solves YTM, and returns risk metrics, sensitivity, and optional observed price elasticity. A local-file NSE Corporate Bond Clearing and Settlement archive importer preserves market observations and provenance; it is not used to build a corporate curve.

## 3. User Interface Design

The interface is a command-line JSON workflow, not a GUI. The verified entry point is `uv run --locked python -m bond_pricing`. The ingestion command accepts a local CSV, source name, and output path. Results are deterministic JSON with Decimal values serialized as strings and structured row or case errors.

## 4. System Architecture & Technical Approach

Immutable Pydantic models cover instruments, schedules, curves, pricing results, analytics, and market observations. Scheduling supports regular and stub periods with ACT/360, ACT/365 Fixed, and ACT/ACT ISDA conventions. Pricing discounts future cash flows using supplied discount factors with log-linear interpolation. Yields are nominal annual rates compounded at coupon frequency. Calculations use 34-digit Decimal contexts and `ROUND_HALF_EVEN` in isolated local contexts.

## 5. Invariants, Concurrency & Edge Conditions

Validation covers dates, currencies, curve coverage, cash-flow consistency, yield lower bounds, source schemas, ISINs, numeric domains, duplicates, and provenance. Invalid evaluation cases remain isolated and structured. The implementation is deterministic and calculation-scoped; it does not claim parallel batch execution or global mutable caches.

## 6. Empirical Benchmarks & Performance Metrics

The current repository verification run reports 175 passing tests using Python 3.13 and the locked environment. Existing WP06 measurements on Python 3.13.11 / Windows 11 recorded YTM at 0.53180485 seconds before and 0.11034435 seconds after calculation-scoped cash-flow preparation: 79.25% faster. These fixed-input, warmed, repeated `perf_counter()` measurements are machine-specific, not guarantees.

## 7. Trade-Off Analysis & Scalability Limits

Decimal precision and immutable validation prioritize reproducibility and auditability over raw throughput. The supported instrument scope is fixed-rate bullet bonds. Accrued interest, clean/dirty pricing, business-day calendars, floating-rate, amortizing, callable, puttable, embedded-option, forecasting, live market feeds, and public batch pricing are not implemented. NSE ingestion is local-file only and supports one explicit archive schema; SEBI and Bond Central are reference sources.

## 8. AI Assistance Audit Log

During development, initial AI-generated NSE column mappings were too broad and did not correctly preserve the official archive’s weighted-average fields. Initial duplicate detection also used physical CSV row numbers, so identical records on different rows were not detected. Source inspection and regression tests exposed both defects. The adapter was corrected with explicit NSE archive mappings, semantic duplicate identity, settlement-date handling, strict schema validation, and provenance-preserving tests. No additional AI tools or incidents are claimed here.
