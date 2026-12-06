from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict

from bond_pricing.analytics import (
    calculate_price_elasticity,
    calculate_price_sensitivity,
    calculate_risk_metrics,
    calculate_yield_to_maturity,
)
from bond_pricing.instruments import Bond
from bond_pricing.market_data import DiscountCurve, DiscountCurveNode
from bond_pricing.pricing import price_bond
from bond_pricing.scheduling import ScheduleRules, generate_schedule


class EvaluationResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    case_id: str
    status: str
    result: dict[str, Any] | None = None
    error: dict[str, str] | None = None


def _decimal(value, field):
    if isinstance(value, (bool, float)):
        raise TypeError(f"{field} must be an exact Decimal-compatible value")
    try:
        parsed = value if isinstance(value, Decimal) else Decimal(value)
    except Exception as exc:
        raise ValueError(f"{field} must be a valid Decimal value") from exc
    if not parsed.is_finite():
        raise ValueError(f"{field} must be finite")
    return parsed


def _date(value, field):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be an ISO date") from exc


def _build_case(case):
    required = ("case_id", "bond", "valuation_date", "curve", "schedule_rules", "target_price")
    missing = [field for field in required if field not in case]
    if missing:
        raise ValueError(f"missing required fields: {', '.join(missing)}")
    bond_data = case["bond"]
    bond = Bond(
        identifier=bond_data["identifier"], face_value=_decimal(bond_data["face_value"], "face_value"),
        coupon_rate=_decimal(bond_data["coupon_rate"], "coupon_rate"),
        issue_date=_date(bond_data["issue_date"], "bond.issue_date"),
        maturity_date=_date(bond_data["maturity_date"], "bond.maturity_date"),
        coupon_frequency=bond_data["coupon_frequency"], currency=bond_data["currency"],
    )
    valuation_date = _date(case["valuation_date"], "valuation_date")
    curve_data = case["curve"]
    curve_valuation = _date(curve_data["valuation_date"], "curve.valuation_date")
    if curve_valuation != valuation_date:
        raise ValueError("valuation_date must match curve.valuation_date")
    curve = DiscountCurve(
        curve_id=curve_data["curve_id"], valuation_date=curve_valuation,
        currency=curve_data["currency"],
        nodes=tuple(DiscountCurveNode(maturity_date=_date(node["maturity_date"], "node.maturity_date"),
            discount_factor=_decimal(node["discount_factor"], "discount_factor")) for node in curve_data["nodes"]),
    )
    rules = ScheduleRules(**case["schedule_rules"])
    return bond, valuation_date, curve, rules, _decimal(case["target_price"], "target_price")


def _dump(value):
    if isinstance(value, Decimal): return str(value)
    if isinstance(value, date): return value.isoformat()
    if isinstance(value, BaseModel): return _dump(value.model_dump())
    if isinstance(value, dict): return {key: _dump(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)): return [_dump(item) for item in value]
    return value


def evaluate_case(case: dict) -> EvaluationResult:
    case_id = "unknown"
    if isinstance(case, dict):
        raw_case_id = case.get("case_id")
        if isinstance(raw_case_id, str) and raw_case_id.strip():
            case_id = raw_case_id
    try:
        if not isinstance(case, dict):
            raise TypeError("evaluation case must be an object")
        bond, valuation_date, curve, rules, target_price = _build_case(case)
        curve_result = price_bond(bond, curve, rules)
        ytm = calculate_yield_to_maturity(bond, valuation_date, target_price, rules)
        risk = calculate_risk_metrics(bond, valuation_date, ytm.yield_to_maturity, rules)
        sensitivity = calculate_price_sensitivity(bond, valuation_date, ytm.yield_to_maturity, rules)
        elasticity = None
        if "elasticity_observation" in case and case["elasticity_observation"] is not None:
            observation = case["elasticity_observation"]
            elasticity = calculate_price_elasticity(
                observation["base_price"], observation["shocked_price"],
                observation["base_quantity"], observation["shocked_quantity"],
            )
        schedule = generate_schedule(bond, rules)
        result = {
            "bond_identifier": bond.identifier, "valuation_date": valuation_date, "currency": bond.currency,
            "curve_present_value": curve_result.present_value, "discounted_cashflows": curve_result.discounted_cashflows,
            "target_price": target_price, "yield_to_maturity": ytm, "risk_metrics": risk,
            "price_sensitivity": sensitivity, "elasticity": elasticity,
            "contractual_cashflow_count": len(schedule),
        }
        return EvaluationResult(case_id=case_id, status="success", result=_dump(result))
    except Exception as exc:  # noqa: BLE001 - preserve independent case failures
        return EvaluationResult(case_id=case_id, status="error",
            error={"type": type(exc).__name__, "message": str(exc)})


def evaluate_document(document: dict) -> dict:
    if not isinstance(document, dict):
        raise TypeError("evaluation document must be an object")
    if not isinstance(document.get("schema_version"), str) or document["schema_version"] != "1.0":
        raise ValueError("unsupported schema_version; expected '1.0'")
    cases = document.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must be a non-empty list")
    results = [evaluate_case(case) for case in cases]
    failures = sum(result.status == "error" for result in results)
    return {"schema_version": "1.0", "summary": {"total_cases": len(results),
        "successful_cases": len(results) - failures, "failed_cases": failures},
        "cases": [_dump(result) for result in results]}
