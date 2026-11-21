"""CLI for sequential BCP experiments; solver errors produce records and exit 1."""

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bcp_bench.benchmark import METHODS, discover_instances, run_benchmark, validate_settings
from bcp_bench.weighted_graph import load_graph


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="all", help="all (default), a JSON file, or a recursive directory")
    parser.add_argument("--methods", nargs="+", choices=["all", *METHODS], default=["all"])
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--time-limit", type=float, default=90.0, help="Search budget per solve, seconds; build unlimited")
    parser.add_argument("--seed", type=int, default=47)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--append", action="store_true", help="Append with a new run_id")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and print the plan without solving or writing results")
    parser.add_argument("--list-methods", action="store_true", help="List the 9 SAT and 4 CP/MIP configurations")
    parser.add_argument("--isolated", action="store_true", help="Run each solver in a child process; native crashes become ERROR records")
    args = parser.parse_args(argv)
    if args.list_methods:
        for method, spec in METHODS.items():
            details = (f"encoding={spec.encoding} search={spec.search_strategy} "
                       f"reuse={spec.module.removeprefix('sat_')}" if spec.encoding else "CP/MIP")
            print(f"{method}: {details}")
        return 0
    if args.output is None and not args.dry_run:
        parser.error("--output is required when running a benchmark")
    if "all" in args.methods and args.methods != ["all"]:
        parser.error("Use --methods all alone")
    errors = 0
    try:
        methods = validate_settings(None if args.methods == ["all"] else args.methods,
                                    args.repeats, args.time_limit, args.seed, args.workers)
        paths = discover_instances(args.data)
        total = len(paths) * len(methods) * args.repeats
        print(f"Plan: {len(paths)} instances x {len(methods)} methods x {args.repeats} repeats = {total} runs", flush=True)
        print(f"Search budget: {args.time_limit:g}s/run, {total * args.time_limit / 3600:g} hours total; build time is additional. "
              f"Workers: {args.workers}; seed: {args.seed}", flush=True)
        if args.dry_run:
            ids = set()
            for path in paths:
                graph = load_graph(path)
                if graph.id in ids:
                    raise ValueError(f"Duplicate instance IDs in dataset: {graph.id}")
                ids.add(graph.id)
                print(f"{graph.id}: {path.resolve()}")
            return 0
        for row in run_benchmark(
            args.data, args.output, methods=methods,
            repeats=args.repeats, time_limit_s=args.time_limit, seed=args.seed,
            num_workers=args.workers, append=args.append,
            isolate_solvers=args.isolated,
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
