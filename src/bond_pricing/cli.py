import argparse
import json
import sys
from pathlib import Path

from bond_pricing.engine import evaluate_document
from bond_pricing.market_data import ingest_csv, write_ingestion_result


def _ingest_main(argv):
    parser = argparse.ArgumentParser(description="Normalize a public corporate bond CSV.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        result = ingest_csv(args.input, args.source)
        write_ingestion_result(result, args.output)
        return 1 if result["summary"]["rejected"] else 0
    except (OSError, TypeError, ValueError) as exc:
        print(f"ingestion failed: {exc}", file=sys.stderr)
        return 1


def main(argv=None):
    argv = list(argv) if argv is not None else sys.argv[1:]
    if argv and argv[0] == "ingest":
        return _ingest_main(argv[1:])
    parser = argparse.ArgumentParser(description="Run deterministic bond pricing evaluations.")
    parser.add_argument("--input", default="data/sample/evaluation_cases.json")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    try:
        with Path(args.input).open(encoding="utf-8") as stream:
            document = json.load(stream, parse_int=int, parse_float=str)
        output = evaluate_document(document)
        encoded = json.dumps(output, indent=2, sort_keys=True) + "\n"
        if args.output:
            Path(args.output).write_text(encoded, encoding="utf-8")
        else:
            sys.stdout.write(encoded)
        return 1 if output["summary"]["failed_cases"] else 0
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(f"evaluation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
