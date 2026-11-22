"""Run exactly 9 SAT + 4 CP/MIP configurations, baseline first, with 90s search budgets."""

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
sys.path.insert(0, str(ROOT / "src"))

from bcp_bench.benchmark import BASELINE_METHODS, COURSEWORK_13_EXTENSIONS
from bcp_bench.result_audit import keep_awake


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="all", help="all benchmark datasets (default), a JSON file, or a recursive directory")
    parser.add_argument("--time-limit", type=float, default=90.,
                        help="Search seconds per method/instance/repeat; no model-build timeout (default: %(default)s)")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seed", type=int, default=47)
    parser.add_argument("--output", type=Path, help="New output base; writes <stem>-baseline.jsonl and <stem>-extended.jsonl with CSVs")
    parser.add_argument("--skip-setup", action="store_true", help="Reuse the configured .venv")
    parser.add_argument("--studio", type=Path, help="Existing CPLEX Studio installation")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and show the plan without setup, solving, or output files")
    parser.add_argument("--baseline-only", action="store_true", help="Run only the 8 original coursework methods")
    parser.add_argument("--extended-methods", nargs="+", choices=COURSEWORK_13_EXTENSIONS,
                        help="Choose a subset of the 5 extensions")
    args = parser.parse_args(argv)
    if not math.isfinite(args.time_limit) or args.time_limit <= 0 or args.repeats < 1:
        parser.error("--time-limit must be finite and positive; --repeats must be positive")
    if not 0 <= args.seed <= 2**31 - args.repeats:
        parser.error("--seed + repeat must fit a nonnegative signed 32-bit integer")
    data = "all" if args.data == "all" else str(Path(args.data).resolve())
    groups = [("baseline", BASELINE_METHODS)]
    if args.baseline_only and args.extended_methods:
        parser.error("--baseline-only cannot be combined with --extended-methods")
    if args.extended_methods and len(args.extended_methods) != len(set(args.extended_methods)):
        parser.error("Choose unique --extended-methods")
    if not args.baseline_only:
        groups.append(("extended", tuple(args.extended_methods) if args.extended_methods else COURSEWORK_13_EXTENSIONS))

    def benchmark_command(interpreter, methods):
        return [str(interpreter), str(ROOT / "scripts/run_benchmark.py"),
                "--data", data, "--methods", *methods, "--time-limit", str(args.time_limit),
                "--repeats", str(args.repeats), "--seed", str(args.seed), "--workers", "1", "--isolated"]

    if args.dry_run:
        for number, (name, methods) in enumerate(groups, start=1):
            print(f"Phase {number}/{len(groups)}: {name} ({len(methods)} methods)", flush=True)
            code = subprocess.run([*benchmark_command(sys.executable, methods), "--dry-run"], cwd=ROOT).returncode
            if code:
                return code
        return 0
    base = (args.output or ROOT / "results/raw" / f"coursework-{uuid.uuid4().hex[:12]}.jsonl").resolve()
    summaries = ROOT / "results/summary"
    outputs = []
    for name, methods in groups:
        output = base.with_name(f"{base.stem}-{name}{base.suffix}")
        outputs.append((name, methods, output, summaries / f"{output.stem}-methods.csv",
                        summaries / f"{output.stem}-instances.csv"))
    if base.exists() or any(p.exists() for _, _, *paths in outputs for p in paths):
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
    for number, (name, methods, output, method_csv, instance_csv) in enumerate(outputs, start=1):
        print(f"Phase {number}/{len(groups)}: {name} ({len(methods)} methods)", flush=True)
        command = [*benchmark_command(interpreter, methods), "--output", str(output)]
        run_code = subprocess.run(command, cwd=ROOT).returncode
        if not output.is_file():
            return run_code or 1
        summary_code = 0
        for grouping, path in (("method", method_csv), ("instance", instance_csv)):
            command = [str(interpreter), str(ROOT / "scripts/summarize_results.py"), "--input", str(output),
                       "--group-by", grouping, "--output", str(path)]
            summary_code = max(summary_code, subprocess.run(command, cwd=ROOT).returncode)
        print(f"Raw results: {output}\nMethod summary: {method_csv}\nInstance summary: {instance_csv}", flush=True)
        if run_code or summary_code:
            if number < len(groups):
                print("Baseline phase has errors; extended phase was not started. TIMEOUT/FEASIBLE results do not block it.", flush=True)
            return run_code or summary_code
    return 0


if __name__ == "__main__":
    with keep_awake():
        raise SystemExit(main())
