"""Check missing/extra results, independently validate incumbents, and estimate remaining work."""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bcp_bench.progress import audit_coursework, process_state

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def duration(seconds):
    if seconds is None:
        return "no observations"
    minutes = round(seconds / 60)
    return f"{minutes // 60}h {minutes % 60:02d}m"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--extended", type=Path, help="Defaults to the matching *-extended.jsonl")
    parser.add_argument("--data", default="all")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seed", type=int, help="Infer from checkpoint if omitted")
    parser.add_argument("--time-limit", type=float, help="Infer from checkpoint if omitted")
    parser.add_argument("--list-missing", action="store_true", help="Print every pending instance/method/repeat")
    parser.add_argument("--json-output", type=Path, help="Write a new JSON audit, including the full missing-job list")
    args = parser.parse_args(argv)
    try:
        report = audit_coursework(args.baseline, extended=args.extended, data=args.data,
                                  repeats=args.repeats, seed=args.seed, time_limit_s=args.time_limit)
        report["process"] = process_state(report)
        if args.json_output:
            if args.json_output.resolve() in {Path(phase["path"]) for phase in report["phases"].values()}:
                raise ValueError("Audit must not overwrite a checkpoint")
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            with args.json_output.open("x", encoding="utf-8") as stream:
                json.dump(report, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    local = timezone(timedelta(hours=7))
    print("Audit:", "OK" if report["ok"] else "ISSUES FOUND")
    print(f"Settings: {report['settings']}")
    for name, phase in report["phases"].items():
        print(f"{name}: {phase['completed']}/{phase['expected']} completed; {phase['remaining']} pending; "
              f"{phase['completed_instances']} complete instances; statuses={phase['statuses']}")
        print(f"  extras={len(phase['unexpected'])}, duplicates={len(phase['duplicates'])}, holes before last completed job={len(phase['holes'])}")
        source = " (proxy from the other phase; no samples yet)" if phase["reference_uses_other_phase"] else ""
        print(f"  historical reference remaining: {duration(phase['historical_reference_remaining_s'])}{source}")
        print(f"  remaining search allocation: {duration(phase['search_budget_remaining_s'])}; build/overhead additional")
        if args.list_missing:
            for job in phase["missing"]:
                print(f"  PENDING {job['instance_id']} {job['method']} repeat={job['repeat']}")
        elif phase["missing"]:
            job = phase["missing"][0]
            print(f"  next pending: {job['instance_id']} {job['method']} repeat={job['repeat']}")
    print(f"Independently validated incumbents: {report['validations']}")
    last = report["timing"]["last_finished_utc"]
    if last:
        print(f"Last completed: {datetime.fromisoformat(last).astimezone(local):%Y-%m-%d %H:%M:%S} UTC+7; "
              f"age {duration(report['timing']['idle_since_last_result_s'])}")
    print(f"Recorded adapter time: {duration(report['timing']['recorded_wall_s'])}; "
          f"build: {duration(report['timing']['recorded_build_s'])}")
    print(f"Matching producer detected: {report['process']['producer_detected']}; "
          f"PIDs={[p['pid'] for p in report['process']['processes']]}")
    print(f"Last system boot: {datetime.fromisoformat(report['process']['last_boot_utc']).astimezone(local):%Y-%m-%d %H:%M:%S} UTC+7")
    print("Historical reference for all remaining work:", duration(report["totals"]["historical_reference_remaining_s"]))
    print(report["timing"]["note"])
    if not report["process"]["producer_detected"] and report["totals"]["remaining"]:
        print("No completion time of day: no matching benchmark producer is running. Estimates describe work after restarting/resuming.")
    for row in report["slowest"][:3]:
        print(f"Slow run: {row['instance_id']} {row['method']}: wall={row['wall_time_s']:.1f}s, build={row['build_time_s']:.1f}s")
    for issue in report["issues"]:
        print("ISSUE:", issue)
    for path in report["partial_final_lines"]:
        print("Partial final line ignored in this snapshot:", path)
    return int(not report["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
