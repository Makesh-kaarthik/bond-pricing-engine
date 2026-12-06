from collections.abc import Mapping
from datetime import datetime

from bond_pricing.market_data.models import BondMarketObservation
from bond_pricing.market_data.normalization import date_value, decimal_value, text_value
from bond_pricing.market_data.source_registry import NSE_CORPORATE_BONDS

REQUIRED_COLUMNS = {"ISIN", "Descriptor", "Trade Date", "Settlement Date", "Quantity", "Nominal Value", "Weighted Average Price (Rs.)", "Weighted Average Yield (%)"}
ALIASES = {
    "isin": ("ISIN", "ISIN Code"), "description": ("Descriptor",),
    "observation_date": ("Trade Date",), "settlement_date": ("Settlement Date",),
    "trade_datetime": ("Trade Date/Time", "Trade Datetime"),
    "weighted_average_price": ("Weighted Average Price (Rs.)",),
    "weighted_average_ytm": ("Weighted Average Yield (%)",),
    "last_trade_price": ("Last Trade Price (Rs.)", "Last Traded Price (Rs.)"),
    "last_trade_ytm": ("Last Trade Yield (%)", "Last Traded Yield (%)"),
    "trade_volume": ("Quantity",), "nominal_value": ("Nominal Value",),
    "trade_count": ("Trade Count",),
}


def _get(row: Mapping[str, str], names: tuple[str, ...]) -> str | None:
    for name in names:
        if name in row:
            return row[name]
    return None


def validate_nse_columns(fieldnames: list[str]) -> None:
    names = {str(field).strip() for field in fieldnames}
    unsupported_summary = {"Security Description", "Last Traded Price", "Last Traded Yield", "Total Value"}
    if names.intersection(unsupported_summary):
        raise ValueError("unsupported NSE dataset schema; expected Corporate Bond Clearing and Settlement archive CSV")
    missing = sorted(REQUIRED_COLUMNS - names)
    if missing:
        raise ValueError(f"nse-corporate-bonds missing required columns: {', '.join(missing)}")
    market_columns = {name for key in ("weighted_average_price", "weighted_average_ytm", "last_trade_price", "last_trade_ytm") for name in ALIASES[key]}
    if not names.intersection(market_columns):
        raise ValueError("nse-corporate-bonds requires a supported price or yield column")


def normalize_nse_csv_row(row: Mapping[str, str], row_number: int, *, retrieved_at: datetime) -> BondMarketObservation:
    normalized = {str(key).strip(): value for key, value in row.items() if key is not None}
    isin = text_value(_get(normalized, ALIASES["isin"]))
    observation_date = _get(normalized, ALIASES["observation_date"])
    settlement_date = _get(normalized, ALIASES["settlement_date"])
    if not isin or not observation_date or not settlement_date:
        raise ValueError(f"row {row_number}: missing ISIN, Trade Date, or Settlement Date")
    weighted_price = decimal_value(_get(normalized, ALIASES["weighted_average_price"]), "weighted_average_price")
    weighted_ytm_percent = decimal_value(_get(normalized, ALIASES["weighted_average_ytm"]), "weighted_average_ytm_percent")
    last_price = decimal_value(_get(normalized, ALIASES["last_trade_price"]), "last_trade_price")
    last_ytm_percent = decimal_value(_get(normalized, ALIASES["last_trade_ytm"]), "last_trade_ytm_percent")
    if all(value is None for value in (weighted_price, weighted_ytm_percent, last_price, last_ytm_percent)):
        raise ValueError(f"row {row_number}: no usable price or yield observation")
    raw = tuple((key, text_value(value)) for key, value in normalized.items())
    trade_text = text_value(_get(normalized, ALIASES["trade_datetime"]))
    return BondMarketObservation(
        isin=isin, instrument_description=text_value(_get(normalized, ALIASES["description"])),
        observation_date=date_value(observation_date, "observation_date"),
        settlement_date=date_value(settlement_date, "settlement_date"),
        trade_datetime=datetime.fromisoformat(trade_text) if trade_text else None,
        measure_type="weighted_average" if last_price is None and last_ytm_percent is None else "last_trade" if weighted_price is None and weighted_ytm_percent is None else "observation",
        price_convention=None, price_unit="Rs." if weighted_price is not None or last_price is not None else None,
        observed_price=None, weighted_average_price=weighted_price, last_trade_price=last_price,
        yield_convention="percent; source values converted to fractional decimal",
        observed_ytm=None,
        weighted_average_ytm=weighted_ytm_percent / 100 if weighted_ytm_percent is not None else None,
        last_trade_ytm=last_ytm_percent / 100 if last_ytm_percent is not None else None,
        trade_volume=decimal_value(_get(normalized, ALIASES["trade_volume"]), "quantity"),
        trade_value=None,
        trade_count=int(decimal_value(_get(normalized, ALIASES["trade_count"]), "trade_count")) if text_value(_get(normalized, ALIASES["trade_count"])) else None,
        source_identifier=NSE_CORPORATE_BONDS.identifier, source_dataset_name=NSE_CORPORATE_BONDS.name,
        source_url=NSE_CORPORATE_BONDS.url, retrieved_at=retrieved_at,
        source_row_reference=f"csv-row-{row_number}", freshness="source-date-based; no live retrieval",
        currency="INR", raw_source_values=raw,
    )
