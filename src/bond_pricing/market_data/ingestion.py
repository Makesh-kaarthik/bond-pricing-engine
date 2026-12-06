import csv
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from bond_pricing.market_data.models import BondMarketObservation
from bond_pricing.market_data.providers.nse_corporate_bonds import (
    normalize_nse_csv_row,
    validate_nse_columns,
)
from bond_pricing.market_data.source_registry import SOURCE_REGISTRY


def ingest_csv(path: str | Path, source: str, *, retrieved_at: datetime | None = None) -> dict[str, Any]:
    if source not in SOURCE_REGISTRY:
        raise ValueError(f"unsupported source: {source}")
    retrieved = retrieved_at or datetime.now().astimezone()
    observations: list[BondMarketObservation] = []
    rejected: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("input CSV has no header")
        if source == "nse-corporate-bonds":
            validate_nse_columns(reader.fieldnames)
        for row_number, row in enumerate(reader, 2):
            try:
                observation = normalize_nse_csv_row(row, row_number, retrieved_at=retrieved)
                key = json.dumps(observation.model_dump(mode="json", exclude={"source_row_reference", "retrieved_at", "raw_source_values"}), sort_keys=True)
                if key in seen:
                    raise ValueError("duplicate observation")
                seen.add(key)
                observations.append(observation)
            except (TypeError, ValueError) as exc:
                rejected.append({"row": str(row_number), "error": str(exc)})
    encoded = [item.model_dump(mode="json") for item in observations]
    return {"schema_version": "1.0", "source": source, "summary": {"accepted": len(encoded), "rejected": len(rejected)}, "observations": encoded, "rejected_records": rejected}


def write_ingestion_result(result: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, target)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
