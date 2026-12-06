from datetime import UTC, datetime

import pytest

from bond_pricing.market_data import BondMarketObservation, ingest_csv


def _write_csv(tmp_path, body):
    path = tmp_path / "nse.csv"
    path.write_text(body, encoding="utf-8")
    return path


def test_valid_csv_ingestion_is_decimal_safe_and_provenance_is_retained(tmp_path):
    header = "Settlement Date,ISIN,Descriptor,Trade Date,Quantity,Nominal Value,Weighted Average Price (Rs.),Weighted Average Yield (%)"
    path = _write_csv(tmp_path, f"{header}\n2026-01-03,INE001A01036,ACME BOND,2026-01-02,100,100000,101.25,7.50\n")
    result = ingest_csv(path, "nse-corporate-bonds", retrieved_at=datetime(2026, 1, 3, tzinfo=UTC))
    observation = result["observations"][0]
    assert result["summary"] == {"accepted": 1, "rejected": 0}
    assert observation["observed_price"] is None
    assert observation["weighted_average_price"] == "101.25"
    assert observation["observed_ytm"] is None
    assert observation["weighted_average_ytm"] == "0.075"
    assert observation["instrument_description"] == "ACME BOND"
    assert observation["settlement_date"] == "2026-01-03"
    assert observation["price_convention"] is None
    assert observation["price_unit"] == "Rs."
    assert observation["trade_value"] is None
    assert observation["source_row_reference"] == "csv-row-2"


def test_missing_required_column_is_reported(tmp_path):
    with pytest.raises(ValueError, match="missing required columns"):
        ingest_csv(_write_csv(tmp_path, "ISIN,Price\nINE001A01036,101\n"), "nse-corporate-bonds")


def test_invalid_isin_and_float_are_rejected(tmp_path):
    header = "Settlement Date,ISIN,Descriptor,Trade Date,Quantity,Nominal Value,Weighted Average Price (Rs.),Weighted Average Yield (%)"
    result = ingest_csv(_write_csv(tmp_path, f"{header}\n2026-01-03,INE001A01036,ACME,2026-01-02,100,100000,101\n"), "nse-corporate-bonds")
    assert result["summary"]["accepted"] == 1
    with pytest.raises(TypeError):
        BondMarketObservation(isin="INE001A01036", observation_date="2026-01-02", observed_price=1.0,
                              source_identifier="x", source_dataset_name="x", source_url="x",
                              retrieved_at=datetime.now(UTC), source_row_reference="x")


def test_unknown_source_fails(tmp_path):
    with pytest.raises(ValueError, match="unsupported source"):
        ingest_csv(_write_csv(tmp_path, "ISIN,Trade Date\nINE001A01036,2026-01-02\n"), "unknown")


def test_exact_duplicates_rejected_but_distinct_measurements_remain(tmp_path):
    header = "Settlement Date,ISIN,Descriptor,Trade Date,Quantity,Nominal Value,Weighted Average Price (Rs.),Weighted Average Yield (%)"
    body = f"{header}\n2026-01-03,INE001A01036,ACME,2026-01-02,100,100000,101.25,7.50\n2026-01-03,INE001A01036,ACME,2026-01-02,100,100000,101.25,7.50\n2026-01-04,INE001A01036,ACME,2026-01-02,100,100000,101.25,7.50\n"
    result = ingest_csv(_write_csv(tmp_path, body), "nse-corporate-bonds")
    assert result["summary"] == {"accepted": 2, "rejected": 1}


def test_ambiguous_comma_and_identity_only_row_rejected(tmp_path):
    header = "Settlement Date,ISIN,Descriptor,Trade Date,Quantity,Nominal Value,Weighted Average Price (Rs.),Weighted Average Yield (%)"
    body = f"{header}\n2026-01-03,INE001A01036,ACME,2026-01-02,100,100000,\"7,50\",7.50\n"
    result = ingest_csv(_write_csv(tmp_path, body), "nse-corporate-bonds")
    assert result["summary"]["rejected"] == 1


def test_unsupported_exchange_summary_schema_is_rejected(tmp_path):
    body = "ISIN,Trade Date,Security Description,Total Value,Price\nINE001A01036,2026-01-02,ACME,100,101\n"
    with pytest.raises(ValueError, match="unsupported NSE dataset schema"):
        ingest_csv(_write_csv(tmp_path, body), "nse-corporate-bonds")


def test_nested_provenance_is_immutable_and_underscore_numeric_is_rejected(tmp_path):
    header = "Settlement Date,ISIN,Descriptor,Trade Date,Quantity,Nominal Value,Weighted Average Price (Rs.),Weighted Average Yield (%)"
    path = _write_csv(tmp_path, f"{header}\n2026-01-03,INE001A01036,ACME,2026-01-02,1_000,100000,101,7.50\n")
    result = ingest_csv(path, "nse-corporate-bonds")
    assert result["summary"]["rejected"] == 1
    observation = BondMarketObservation(isin="INE001A01036", observation_date="2026-01-02", raw_source_values=(("x", "y"),),
                                        source_identifier="x", source_dataset_name="x", source_url="x",
                                        retrieved_at=datetime.now(UTC), source_row_reference="x")
    with pytest.raises(TypeError):
        observation.raw_source_values[0] = ("z", "q")
