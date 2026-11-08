"""Summarize BCP JSONL into CSV while retaining timeout and error counts."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bcp_bench.summary import load_records, summarize, write_summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--group-by", choices=["method", "instance", "class"], default="method")
    args = parser.parse_args(argv)
    try:
        records = load_records(args.input)
        rows = summarize(records, args.group_by)
        write_summary(rows, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Wrote {len(rows)} groups from {len(records)} runs to {args.output}")
    print("Proof-rate denominator includes all runs. Timeouts are retained; license errors counted separately.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
