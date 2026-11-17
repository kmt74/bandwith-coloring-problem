"""Benchmark all current benchmark datasets with 20 methods and write CSVs."""

import argparse
import math
import os
import subprocess
import sys
import uuid
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="all", help="all benchmark datasets (default), a JSON file, or a recursive directory")
    parser.add_argument("--time-limit", type=float, default=60.)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, help="New JSONL output; CSV names derived from this path")
    parser.add_argument("--skip-setup", action="store_true", help="Reuse the configured .venv")
    parser.add_argument("--studio", type=Path, help="Existing CPLEX Studio installation")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and show the plan without setup, solving, or output files")
    args = parser.parse_args(argv)
    if not math.isfinite(args.time_limit) or args.time_limit <= 0 or args.repeats < 1:
        parser.error("--time-limit must be finite and positive; --repeats must be positive")
    if not 0 <= args.seed <= 2**31 - args.repeats:
        parser.error("--seed + repeat must fit a nonnegative signed 32-bit integer")
    data = "all" if args.data == "all" else str(Path(args.data).resolve())
    if args.dry_run:
        return subprocess.run([sys.executable, str(ROOT / "scripts/run_benchmark.py"),
                               "--data", data, "--methods", "all", "--time-limit", str(args.time_limit),
                               "--repeats", str(args.repeats), "--seed", str(args.seed),
                               "--workers", "1", "--dry-run"], cwd=ROOT).returncode
    output = (args.output or ROOT / "results/raw" / f"all-{uuid.uuid4().hex[:12]}.jsonl").resolve()
    summaries = ROOT / "results/summary"
    method_csv = summaries / f"{output.stem}-methods.csv"
    instance_csv = summaries / f"{output.stem}-instances.csv"
    if any(p.exists() for p in (output, method_csv, instance_csv)):
        parser.error("Output already exists; choose a new --output filename")
    if args.skip_setup and args.studio:
        parser.error("--studio requires setup; do not combine with --skip-setup")
    if not args.skip_setup:
        setup = [sys.executable, str(ROOT / "scripts/setup_environment.py")]
        if args.studio:
            setup.extend(["--studio", str(args.studio.resolve())])
        code = subprocess.run(setup, cwd=ROOT).returncode
        if code:
            return code
    interpreter = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not interpreter.is_file():
        parser.error("Missing .venv interpreter; rerun without --skip-setup")
    command = [str(interpreter), str(ROOT / "scripts/run_benchmark.py"), "--data", data,
               "--methods", "all", "--time-limit", str(args.time_limit), "--repeats", str(args.repeats),
               "--seed", str(args.seed), "--workers", "1", "--output", str(output)]
    run_code = subprocess.run(command, cwd=ROOT).returncode
    if not output.is_file():
        return run_code or 1
    summary_code = 0
    for grouping, path in (("method", method_csv), ("instance", instance_csv)):
        command = [str(interpreter), str(ROOT / "scripts/summarize_results.py"), "--input", str(output),
                   "--group-by", grouping, "--output", str(path)]
        summary_code = max(summary_code, subprocess.run(command, cwd=ROOT).returncode)
    print(f"Raw results: {output}\nMethod summary: {method_csv}\nInstance summary: {instance_csv}", flush=True)
    return run_code or summary_code


if __name__ == "__main__":
    raise SystemExit(main())
