"""CLI for sequential BCP experiments; solver errors produce records and exit 1."""

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bcp_bench.benchmark import METHODS, run_benchmark


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--methods", nargs="+", choices=["all", *METHODS], default=["all"])
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--time-limit", type=float, default=60.0, help="Search budget per solve, seconds")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--append", action="store_true", help="Append with a new run_id")
    parser.add_argument("--list-methods", action="store_true", help="List the 16 SAT and 4 CP/MIP configurations")
    args = parser.parse_args(argv)
    if args.list_methods:
        for method, spec in METHODS.items():
            details = (f"encoding={spec.encoding} search={spec.search_strategy} "
                       f"reuse={spec.module.removeprefix('sat_')}" if spec.encoding else "CP/MIP")
            print(f"{method}: {details}")
        return 0
    if args.data is None or args.output is None:
        parser.error("--data and --output are required when running a benchmark")
    if "all" in args.methods and args.methods != ["all"]:
        parser.error("Use --methods all alone")
    errors = 0
    try:
        for row in run_benchmark(
            args.data, args.output, methods=None if args.methods == ["all"] else args.methods,
            repeats=args.repeats, time_limit_s=args.time_limit, seed=args.seed,
            num_workers=args.workers, append=args.append,
        ):
            print(f"{row['instance_id']} {row['method']} repeat={row['repeat']} "
                  f"{row['status']} objective={row['objective']} wall={row['wall_time_s']:.4f}s "
                  f"{row['message']}", flush=True)
            errors += row["status"] == "ERROR"
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return int(errors > 0)


if __name__ == "__main__":
    raise SystemExit(main())
