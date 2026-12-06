import copy
import json

import pytest

from bond_pricing.cli import main
from bond_pricing.engine import evaluate_case, evaluate_document


@pytest.fixture
def document():
    with open("data/sample/evaluation_cases.json", encoding="utf-8") as stream:
        return json.load(stream)


def test_missing_field_is_structured_error(document):
    case = copy.deepcopy(document["cases"][0])
    del case["target_price"]
    result = evaluate_case(case)
    assert result.status == "error"
    assert result.error["type"] == "ValueError"


@pytest.mark.parametrize("version", ["0.9", 1, None])
def test_unsupported_schema_version(document, version):
    document["schema_version"] = version
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_document(document)


def test_invalid_date_and_decimal_are_structured_errors(document):
    invalid_date = copy.deepcopy(document["cases"][0])
    invalid_date["valuation_date"] = "not-a-date"
    invalid_decimal = copy.deepcopy(document["cases"][0])
    invalid_decimal["target_price"] = "NaN"
    assert evaluate_case(invalid_date).status == "error"
    assert evaluate_case(invalid_decimal).status == "error"


def test_currency_and_valuation_mismatches_are_structured_errors(document):
    currency = copy.deepcopy(document["cases"][0])
    currency["bond"]["currency"] = "EUR"
    valuation = copy.deepcopy(document["cases"][0])
    valuation["curve"]["valuation_date"] = "2025-01-02"
    assert evaluate_case(currency).status == "error"
    assert evaluate_case(valuation).status == "error"


def test_malformed_elasticity_is_structured_error(document):
    case = copy.deepcopy(document["cases"][0])
    case["elasticity_observation"] = {"base_price": "100"}
    assert evaluate_case(case).status == "error"


def test_one_failed_case_does_not_hide_successful_cases(document):
    failed = copy.deepcopy(document["cases"][0])
    failed["target_price"] = "0"
    output = evaluate_document({"schema_version": "1.0", "cases": [failed, document["cases"][1]]})
    assert output["summary"] == {"total_cases": 2, "successful_cases": 1, "failed_cases": 1}
    assert output["cases"][0]["case_id"] == failed["case_id"]
    assert output["cases"][1]["status"] == "success"


def test_non_object_document_is_rejected():
    with pytest.raises(TypeError, match="document must be an object"):
        evaluate_document([])


@pytest.mark.parametrize("case", [None, [], "invalid"])
def test_non_object_case_is_structured_error(case):
    result = evaluate_case(case)
    assert result.case_id == "unknown"
    assert result.status == "error"
    assert "case must be an object" in result.error["message"]


@pytest.mark.parametrize("field, value", [("face_value", 100.5), ("coupon_rate", True), ("target_price", False)])
def test_float_and_boolean_financial_inputs_are_rejected(document, field, value):
    case = copy.deepcopy(document["cases"][0])
    if field in {"face_value", "coupon_rate"}:
        case["bond"][field] = value
    else:
        case[field] = value
    result = evaluate_case(case)
    assert result.status == "error"
    assert result.error["type"] == "TypeError"


def test_exact_decimal_strings_are_preserved(document):
    case = copy.deepcopy(document["cases"][0])
    case["target_price"] = "1000.000000000000000000000000000001"
    result = evaluate_case(case)
    assert result.status == "success"
    assert result.result["target_price"] == case["target_price"]


def test_mixed_valid_and_malformed_cases_are_all_reported(document):
    output = evaluate_document({"schema_version": "1.0", "cases": [None, document["cases"][0]]})
    assert output["summary"] == {"total_cases": 2, "successful_cases": 1, "failed_cases": 1}
    assert output["cases"][0]["case_id"] == "unknown"
    assert output["cases"][1]["status"] == "success"


def test_cli_invalid_input_returns_nonzero_without_traceback(tmp_path, capsys):
    path = tmp_path / "invalid.json"
    path.write_text("[]", encoding="utf-8")
    assert main(["--input", str(path)]) == 1
    captured = capsys.readouterr()
    assert "evaluation document must be an object" in captured.err
    assert "Traceback" not in captured.err
