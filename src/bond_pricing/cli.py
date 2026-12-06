import argparse
import json
import sys
from pathlib import Path

from bond_pricing.engine import evaluate_document


def main(argv=None):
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
