import json
from decimal import localcontext

from bond_pricing.cli import main
from bond_pricing.engine import EvaluationResult, evaluate_case, evaluate_document
from bond_pricing.engine.evaluation import evaluate_document as evaluation_module_document


def sample_document():
    with open("data/sample/evaluation_cases.json", encoding="utf-8") as stream:
        return json.load(stream)


def test_all_sample_cases_evaluate_successfully():
    output = evaluate_document(sample_document())
    assert output["summary"] == {"total_cases": 3, "successful_cases": 3, "failed_cases": 0}
    assert {case["status"] for case in output["cases"]} == {"success"}


def test_curve_and_yield_paths_are_separate_and_reconciled():
    output = evaluate_document(sample_document())
    for case in output["cases"]:
        result = case["result"]
        assert result["curve_present_value"] != result["yield_to_maturity"]["model_price"]
        assert result["yield_to_maturity"]["model_price"] == result["risk_metrics"]["present_value"]
        assert result["price_sensitivity"]["base_price"] == result["risk_metrics"]["present_value"]


def test_elasticity_optional_and_deterministic_context():
    document = sample_document()
    assert evaluate_document(document)["cases"][1]["result"]["elasticity"] is None
    with localcontext() as context:
        before = (context.prec, context.rounding)
        assert evaluate_document(document) == evaluate_document(document)
        assert (context.prec, context.rounding) == before


def test_cli_writes_json_output(tmp_path):
    input_path = tmp_path / "input.json"
    output_path = tmp_path / "output.json"
    input_path.write_text(json.dumps(sample_document()), encoding="utf-8")
    assert main(["--input", str(input_path), "--output", str(output_path)]) == 0
    assert json.loads(output_path.read_text(encoding="utf-8"))["summary"]["failed_cases"] == 0


def test_engine_package_and_module_exports_are_available():
    assert evaluate_document is evaluation_module_document
    assert evaluate_case is not None
    assert EvaluationResult is not None
