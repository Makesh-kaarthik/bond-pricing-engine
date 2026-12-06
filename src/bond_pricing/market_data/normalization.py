import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


def decimal_value(value: Any, field: str) -> Decimal | None:
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, (float, bool)):
        raise TypeError(f"{field} must be an exact decimal value")
    try:
        text = str(value).strip()
        if "_" in text:
            raise ValueError(f"{field} must not contain underscores")
        if "," in text:
            if not re.fullmatch(r"[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", text):
                raise ValueError(f"{field} has ambiguous comma formatting")
            text = text.replace(",", "")
        result = value if isinstance(value, Decimal) else Decimal(text)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field} must be a valid decimal value") from exc
    if not result.is_finite():
        raise ValueError(f"{field} must be finite")
    return result


def date_value(value: Any, field: str) -> date:
    try:
        parsed = date.fromisoformat(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be an ISO date (YYYY-MM-DD)") from exc
    return parsed


def text_value(value: Any) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    return str(value).strip()


def parse_retrieved_at(value: str | None) -> datetime:
    return datetime.fromisoformat(value) if value else datetime.now().astimezone()
