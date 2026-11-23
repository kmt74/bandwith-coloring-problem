"""Build summaries and diagnostics for the consolidated coursework experiment."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from statistics import fmean, median
import sys
import uuid

from check_full_results import ROOT, check
from bcp_bench.summary import instance_class, write_summary

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def backend(row):
    return row.get("sat_configuration", {}).get("backend") or row["method"]


def runtime_cohort(rows):
    """Use identical graphs, excluding backend/environment recovery changes."""
    excluded = {r["instance_id"] for r in rows
                if r.get("recovery_backend_change") or r.get("recovery_environment_change")}
    selected = {r["instance_id"] for r in rows} - excluded
    return selected, excluded


def statuses(rows):
    counts = Counter(r["status"] for r in rows)
    return {name.lower(): counts[name] for name in ("OPTIMAL", "FEASIBLE", "TIMEOUT", "ERROR")}


def runtime_stats(rows, prefix=""):
    fields = ("wall_time_s", "build_time_s", "solve_time_s")
    result = {prefix + "runs": len(rows)}
    for field in fields:
        values = [r[field] for r in rows]
        result[prefix + "mean_" + field] = fmean(values) if values else None
        result[prefix + "median_" + field] = median(values) if values else None
        result[prefix + "max_" + field] = max(values) if values else None
    result[prefix + "isolated_process_runs"] = sum(r.get("execution", {}).get("mode") == "isolated-process" for r in rows)
    return result


def quality(rows, best_known):
    return {"total": len(rows), **statuses(rows),
            "with_incumbent": sum(r.get("validated") is True for r in rows),
            "proof_rate": sum(r["status"] == "OPTIMAL" for r in rows) / len(rows),
            "best_known_matches": sum(r["objective"] == best_known[r["instance_id"]] for r in rows),
            "mean_gap_to_best_known_percent": fmean(
                100 * (r["objective"] - best_known[r["instance_id"]]) / max(1, best_known[r["instance_id"]]) for r in rows),
            "recovered_jobs": sum(bool(r.get("recovery_history")) for r in rows),
            "backend_recovery_jobs": sum(bool(r.get("recovery_backend_change")) for r in rows),
            "environment_recovery_jobs": sum(bool(r.get("recovery_environment_change")) for r in rows),
            "backend_counts": json.dumps(dict(sorted(Counter(backend(r) for r in rows).items())), sort_keys=True)}


def build_tables(rows):
    by_instance, by_method, by_family_method, by_backend = (defaultdict(list) for _ in range(4))
    for row in rows:
        by_instance[row["instance_id"]].append(row)
        by_method[row["method"]].append(row)
        by_family_method[(instance_class(row["instance_id"]), row["method"])].append(row)
        by_backend[(row["method"], backend(row), row.get("environment", {}).get("os", ""),
                    row.get("sat_configuration", {}).get("time_limit_policy", ""))].append(row)
    best_known = {identity: min(r["objective"] for r in group) for identity, group in by_instance.items()}
    cohort, excluded = runtime_cohort(rows)
    methods = []
    for method, group in sorted(by_method.items()):
        paired = [r for r in group if r["instance_id"] in cohort]
        methods.append({"method": method, **quality(group, best_known),
                        "paired_runtime_backend": backend(paired[0]) if paired else "",
                        **runtime_stats(paired, "paired_"),
                        "paired_optimal": sum(r["status"] == "OPTIMAL" for r in paired)})
    families = []
    for (family, method), group in sorted(by_family_method.items()):
        paired = [r for r in group if r["instance_id"] in cohort]
        families.append({"instance_class": family, "method": method, **quality(group, best_known),
                         **runtime_stats(paired, "paired_")})
    instances = []
    for identity, group in sorted(by_instance.items()):
        optima = {r["objective"] for r in group if r["status"] == "OPTIMAL"}
        instances.append({"instance_id": identity, "instance_class": instance_class(identity),
            "vertices": group[0]["vertices"], "edges": group[0]["edges"], "total": len(group),
            **statuses(group), "best_known_objective": best_known[identity],
            "proven_optimum": next(iter(optima)) if optima else None,
            "strongest_reported_lower_bound": max(r.get("best_bound") or 0 for r in group),
            "best_known_methods": ";".join(sorted({r["method"] for r in group if r["objective"] == best_known[identity]})),
            "backend_recovery_jobs": sum(bool(r.get("recovery_backend_change")) for r in group),
            "environment_recovery_jobs": sum(bool(r.get("recovery_environment_change")) for r in group),
            "in_paired_runtime_cohort": identity in cohort,
            "max_build_time_s": max(r["build_time_s"] for r in group),
            "max_wall_time_s": max(r["wall_time_s"] for r in group)})
    backends = [{"method": method, "backend": engine, "environment_os": os_name, "time_limit_policy": policy,
                 **quality(group, best_known), **runtime_stats(group)}
                for (method, engine, os_name, policy), group in sorted(by_backend.items())]
    recoveries = []
    for row in rows:
        history = row.get("recovery_history", [])
        if not history:
            continue
        old = history[0]
        recoveries.append({"experiment_id": row.get("experiment_id", ""), "seed": row.get("seed"),
            "instance_id": row["instance_id"], "method": row["method"],
            "reason": row["recovery_reason"], "old_status": old["status"], "new_status": row["status"],
            "old_backend": backend(old), "new_backend": backend(row), "objective": row["objective"],
            "old_build_time_s": old["build_time_s"], "new_build_time_s": row["build_time_s"],
            "old_solve_time_s": old["solve_time_s"], "new_solve_time_s": row["solve_time_s"],
            "old_wall_time_s": old["wall_time_s"], "new_wall_time_s": row["wall_time_s"],
            "retained_crash_attempts": sum(r.get("error_kind") == "NATIVE_CRASH" for r in history),
            "retained_other_error_attempts": sum(r["status"] == "ERROR" and r.get("error_kind") != "NATIVE_CRASH" for r in history),
            "new_environment_os": row.get("environment", {}).get("os", ""),
            "environment_changed": bool(row.get("recovery_environment_change")),
            "retained_history_entries": len(history)})
    return {"methods": methods, "instances": instances, "classes": families,
            "backends": backends, "recoveries": recoveries}, cohort, excluded


def diagnostic_report(rows, tables, cohort, excluded, raw_path):
    history = [old for row in rows for old in row.get("recovery_history", [])]
    initial = [row.get("recovery_history", [row])[0] for row in rows]
    settings = {"seed": rows[0]["seed"], "search_limit_s": rows[0]["time_limit_s"], "workers": rows[0]["num_workers"]}
    return {"schema_version": 1, "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input": str(raw_path.relative_to(ROOT)) if raw_path.is_relative_to(ROOT) else str(raw_path),
        "input_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
        "validation": {"passed": True, "unique_jobs": len(rows), "validated_incumbents": len(rows),
            "checks": ["complete graph/method/repeat matrix", f"seed={settings['seed']}, search={settings['search_limit_s']}s, workers={settings['workers']}", "dataset checksums",
                       "independent coloring validation", "solver result contracts", "cross-method optimum and bound consistency",
                       "documented backend/environment recovery", "no remaining excessive search-time outliers"]},
        "experiment": {"instances": len(tables["instances"]), "methods": len(tables["methods"]),
            "repeats": 1, **settings,
            "model_build_timeout_s": None, "run_ids": len({r["run_id"] for r in rows})},
        "selected_statuses": statuses(rows), "initial_statuses": statuses(initial),
        "recovery": {"jobs": tables["recoveries"], "retained_native_crash_attempts": sum(r.get("error_kind") == "NATIVE_CRASH" for r in history),
            "retained_other_error_attempts": sum(r["status"] == "ERROR" and r.get("error_kind") != "NATIVE_CRASH" for r in history),
            "selected_sat_backend_counts": dict(Counter(backend(r) for r in rows if r.get("sat_configuration"))),
            "selected_environment_recovery_jobs": sum(bool(r.get("recovery_environment_change")) for r in rows)},
        "timing": {"selected_adapter_wall_sum_s": sum(r["wall_time_s"] for r in rows),
            "selected_build_sum_s": sum(r["build_time_s"] for r in rows),
            "selected_search_sum_s": sum(r["solve_time_s"] for r in rows),
            "search_overruns_above_1s": [{"instance_id": r["instance_id"], "method": r["method"],
                "solve_time_s": r["solve_time_s"], "excess_s": r["solve_time_s"] - r["time_limit_s"]}
                for r in rows if r["solve_time_s"] > r["time_limit_s"] + 1],
            "peak_rss_measured": any(r.get("peak_rss_bytes") is not None for r in rows)},
        "comparison": {"runtime_cohort": sorted(cohort), "excluded_instances": sorted(excluded),
            "paired_rows": len(cohort) * len(tables["methods"]), "all_sat_backends_in_cohort": "m22",
            "note": "All methods use the same graph subset. Quality summaries retain all graphs after recovery."},
        "instances_without_optimum_proof": [r["instance_id"] for r in tables["instances"] if r["proven_optimum"] is None],
        "slowest_model_builds": [{k: row.get(k) for k in ("instance_id", "method", "build_time_s", "solve_time_s", "wall_time_s")}
                                  for row in sorted(rows, key=lambda r: r["build_time_s"], reverse=True)[:10]],
        "limitations": ["One repeat and one seed; no confidence intervals or robust universal ranking.",
            "Backend/environment recovery changes are excluded from the paired runtime cohort; consult row metadata.",
            "Native crashes are preserved in recovery_history; zero selected ERROR rows is a post-recovery result.",
            "Adapter wall time includes worker startup on isolated runs; use separate solve/build metrics too.",
            "Best-known objective gaps are not optimality gaps unless an optimum was proved for that graph.",
            "Sums of selected adapter timings exclude superseded attempts, sleep, idle time and other orchestration overhead.",
            "Peak solver RAM was not recorded; machine RAM metadata is not a peak-memory measurement."]}


def markdown_report(report, tables, stem):
    settings = report["experiment"]
    counts = report["selected_statuses"]
    initial_errors = report["initial_statuses"]["error"]
    environment_changes = report["recovery"]["selected_environment_recovery_jobs"]
    backend_counts = report["recovery"]["selected_sat_backend_counts"]
    lines = ["# Tổng hợp và chẩn đoán kết quả full", "",
        f"Nguồn: [JSONL gốc](../raw/{stem}.jsonl). SHA-256: `{report['input_sha256']}`.", "",
        f"**{report['validation']['unique_jobs']} lượt = {settings['instances']} GEOM × {settings['methods']} cấu hình × {settings['repeats']} lần lặp; seed {settings['seed']}, {settings['workers']} worker, tìm kiếm {settings['search_limit_s']}s/lượt.**",
        "Không giới hạn build. Đã kiểm tra độc lập toàn bộ nghiệm, checksum, ma trận và cận/optimum giữa các engine.", "",
        f"Kết quả sau khôi phục: **{counts['optimal']} OPTIMAL, {counts['feasible']} FEASIBLE, {counts['timeout']} TIMEOUT, {counts['error']} ERROR**. Có {report['validation']['validated_incumbents']} lượt có nghiệm hợp lệ.",
        f"Bộ gốc có {initial_errors} lượt crash; thống kê sau khôi phục không xóa lịch sử lỗi trong `recovery_history`.", "",
        f"## Chất lượng nghiệm trên đủ {settings['instances']} đồ thị", "",
        "Gap trong CSV là phần trăm so với nghiệm tốt nhất ghi nhận trên cùng đồ thị, không lấy trung bình objective thô để xếp hạng.", "",
        f"| Cấu hình | OPTIMAL/{settings['instances']} | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Đổi backend | Đổi môi trường |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in sorted(tables["methods"], key=lambda r: (-r["optimal"], r["method"])):
        lines.append(f"| {row['method']} | {row['optimal']} | {row['feasible']} | {row['timeout']} | {row['best_known_matches']} | {row['backend_recovery_jobs']} | {row['environment_recovery_jobs']} |")
    lines += ["", "## Runtime trên tập đồ thị chung", "",
        f"Chỉ dùng **{len(report['comparison']['runtime_cohort'])} đồ thị × {settings['methods']} cấu hình = {report['comparison']['paired_rows']} lượt** cho các cột `paired_*`.",
        "Loại cùng các đồ thị có lượt đổi backend hoặc môi trường khỏi mọi cấu hình: "
        + ", ".join(report["comparison"]["excluded_instances"]) + ".", "",
        "| Cấu hình | Lượt chung | OPTIMAL trong tập chung | Solve TB (s) | Build TB (s) | Wall TB (s) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for row in sorted(tables["methods"], key=lambda r: (-r["paired_optimal"], r["paired_mean_solve_time_s"])):
        lines.append(f"| {row['method']} | {row['paired_runs']} | {row['paired_optimal']} | {row['paired_mean_solve_time_s']:.3f} | {row['paired_mean_build_time_s']:.3f} | {row['paired_mean_wall_time_s']:.3f} |")
    lines += ["", "Wall có thêm chi phí khởi động worker ở các lượt isolated; xem riêng solve/build khi phân tích.",
        "Bảng theo backend tách cả OS và timeout policy, có số lượng đồ thị khác nhau giữa các nhóm; chỉ dùng để chẩn đoán, không xếp hạng trực tiếp các nhóm đó.", "",
        "## Khôi phục và lỗi native", "",
        f"Backend SAT đang được chọn: {json.dumps(backend_counts, sort_keys=True)}. Có {environment_changes} lượt đổi môi trường; chúng được loại khỏi tập so sánh runtime chung. Lịch sử lỗi, kết quả thay thế và các lần dùng MiniSatGH trước đó vẫn nằm trong file gốc.", "",
        "| Đồ thị | Cấu hình | Lý do | Backend mới | Trạng thái mới | Wall cũ → mới (s) |",
        "| --- | --- | --- | --- | --- | ---: |"]
    for row in tables["recoveries"]:
        lines.append(f"| {row['instance_id']} | {row['method']} | {row['reason']} | {row['new_backend']} | {row['new_status']} | {row['old_wall_time_s']:.3f} → {row['new_wall_time_s']:.3f} |")
    missing = report["instances_without_optimum_proof"]
    lines += ["", "## Các điểm cần lưu ý", "",
        "- Đồ thị chưa được bất kỳ cấu hình nào chứng minh tối ưu: " + (", ".join(missing) if missing else "không có") + ".",
        f"- Có {len(report['timing']['search_overruns_above_1s'])} lượt solve vượt mốc 90s hơn 1 giây; timeout native có thể dừng muộn, chi tiết trong JSON chẩn đoán.",
        "- Chỉ có một lần lặp/seed: kết quả mô tả đợt này, chưa đủ để kết luận xếp hạng tổng quát.",
        "- Không đo peak RSS của solver; không dùng tổng RAM máy để kết luận mức sử dụng bộ nhớ.",
        "- Tổng adapter wall của các kết quả được chọn không phải thời gian từ lúc khởi chạy tới lúc hoàn tất; không cộng lại lượt lỗi hoặc thời gian sleep đã thay thế.", "",
        "## Artifact của cùng đợt full", ""]
    for suffix, values in tables.items():
        lines.append(f"- [{suffix}.csv](../summary/{stem}-{suffix}.csv): {len(values)} dòng dữ liệu.")
    lines += [f"- [Log kết quả đã kiểm tra]({stem}-verified.log): đủ các lượt được chọn, backend và môi trường thực tế.",
        f"- [Chẩn đoán JSON]({stem}-diagnostics.json): kết quả kiểm tra, lịch sử khôi phục và các giới hạn diễn giải.", "",
        "Tạo lại từ repo: `.venv/Scripts/python.exe scripts/build_full_report.py`.", ""]
    return "\n".join(lines)


def verified_log(rows, report):
    """Export the selected measured results; historical attempts stay in JSONL."""
    lines = ["VERIFIED CURRENT RESULTS (exported from JSONL; not a live terminal transcript)",
        f"Saved at UTC: {report['generated_at_utc']}",
        f"Source: {report['input']}", f"Source SHA-256: {report['input_sha256']}",
        f"Verified unique jobs: {len(rows)}; independently validated incumbents: {report['validation']['validated_incumbents']}",
        "Selected statuses: " + json.dumps(report["selected_statuses"], sort_keys=True),
        "Selected SAT backends: " + json.dumps(report["recovery"]["selected_sat_backend_counts"], sort_keys=True),
        f"Linux recovery jobs: {report['recovery']['selected_environment_recovery_jobs']}",
        f"Build unlimited; cumulative search budget {report['experiment']['search_limit_s']}s/job; seed {report['experiment']['seed']}; {report['experiment']['workers']} worker(s).",
        "Historical failures and superseded results are preserved in recovery_history in the source JSONL.", ""]
    for row in rows:
        engine = backend(row)
        engine = {"m22": "MiniSat22", "mgh": "MiniSatGH"}.get(engine, engine)
        lines.append(f"{row['instance_id']} {row['method']} repeat={row['repeat']} {row['status']} "
            f"objective={row['objective']} bound={row.get('best_bound')} "
            f"build={row['build_time_s']:.4f}s solve={row['solve_time_s']:.4f}s wall={row['wall_time_s']:.4f}s "
            f"backend={engine} validated={row.get('validated')} "
            f"os={json.dumps(row.get('environment', {}).get('os', ''), ensure_ascii=False)} "
            f"run_id={row['run_id']}")
    return "\n".join(lines) + "\n"


def comparison_tables(experiments):
    """Retain experiment identity even when separate measured runs share a seed."""
    labels = [label for label, _ in experiments]
    if len(labels) < 2 or len(labels) != len(set(labels)):
        raise ValueError("Comparison requires at least two distinct experiments")
    combined, expected = [], None
    for label, rows in experiments:
        keys = {(r["instance_id"], r["method"], r.get("repeat", 0)) for r in rows}
        if not rows or len(keys) != len(rows) or (expected is not None and keys != expected):
            raise ValueError("Experiments must contain the same complete job matrix without duplicates")
        expected = keys
        if len({r["seed"] for r in rows}) != 1:
            raise ValueError("An experiment mixes seeds")
        combined.extend({**row, "experiment_id": label} for row in rows)
    if len({(r["time_limit_s"], r["num_workers"]) for r in combined}) != 1:
        raise ValueError("Experiments use different search budgets or worker counts")
    sat = [r for r in combined if r["method"].startswith("sat-")]
    if any(backend(r) != "m22" for r in sat):
        raise ValueError("Comparison requires MiniSat22 for every selected SAT result")
    if len({r.get("environment", {}).get("packages", {}).get("python-sat") for r in sat}) > 1:
        raise ValueError("Experiments use different PySAT versions")
    by_graph = defaultdict(list)
    for row in combined:
        by_graph[row["instance_id"]].append(row)
    for graph, rows in by_graph.items():
        optima = {r["objective"] for r in rows if r["status"] == "OPTIMAL"}
        best = min(r["objective"] for r in rows)
        if (len({r["instance_sha256"] for r in rows}) != 1 or len(optima) > 1
                or any(r.get("best_bound") is not None and r["best_bound"] > best for r in rows)):
            raise ValueError(f"Cross-experiment checksum, optimum or bound conflict: {graph}")
    tables, cohort, excluded = build_tables(combined)
    if len({r.get("environment", {}).get("os") for r in combined if r["instance_id"] in cohort}) > 1:
        raise ValueError("Runtime cohort mixes operating systems across experiments")
    best_known = {graph: min(r["objective"] for r in rows) for graph, rows in by_graph.items()}
    tables["experiments"], tables["experiment-methods"] = [], []
    for label, _ in experiments:
        rows = [r for r in combined if r["experiment_id"] == label]
        for method in [None, *sorted({r["method"] for r in rows})]:
            group = rows if method is None else [r for r in rows if r["method"] == method]
            value = {"experiment_id": label, "seed": rows[0]["seed"], **quality(group, best_known),
                     **runtime_stats([r for r in group if r["instance_id"] in cohort], "paired_")}
            if method is None:
                tables["experiments"].append(value)
            else:
                tables["experiment-methods"].append({"method": method, **value})
    return tables, cohort, excluded


def compare_reports(paths, audit_path=None):
    paths = [Path(p).resolve() for p in paths]
    audit_path = Path(audit_path).resolve() if audit_path else None
    if audit_path and not audit_path.is_file():
        raise ValueError("Comparison audit file does not exist")
    digests = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if len(digests) != len(paths) or len(set(digests.values())) != len(paths):
        raise ValueError("Do not count the same source file or a byte-identical copy twice")
    experiments = [(p.stem.removesuffix("-full"), check(p)) for p in paths]
    tables, cohort, excluded = comparison_tables(experiments)
    report = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": [{"path": p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p),
                    "sha256": digests[p]} for p in paths],
        "experiments": tables["experiments"], "selected_runs": sum(len(rows) for _, rows in experiments),
        "seeds_in_run_order": [rows[0]["seed"] for _, rows in experiments],
        "runtime_cohort": sorted(cohort), "excluded_instances": sorted(excluded),
        "paired_rows": sum(r["paired_runs"] for r in tables["methods"]),
        "checks": ["independent full validation for every input", "same graph/method/repeat matrix",
                   "matching graph checksums", "cross-experiment optimum and bound consistency",
                   "same search budget, workers, MiniSat22 backend and PySAT version"],
        "audit": (os.path.relpath(audit_path, ROOT / "results/diagnostics").replace(os.sep, "/")
                  if audit_path else None),
        "limitations": ["Separate measured experiments may share a seed; the experiment count is not the distinct-seed count.",
            "Runtime uses the same graph subset for every method and experiment; quality retains all graphs.",
            "Isolation modes differ across historical runs; adapter wall includes worker startup, so compare solve/build separately too.",
            "Pooled means describe these measured runs; they are not confidence intervals or a universal ranking.",
            "Best-known objective gaps are not optimality gaps unless an optimum was proved.",
            "Sleep-event auditing is separate from this comparison; consult the supplied audit if present."]}
    lines = ["# Tổng hợp các lần chạy full", "",
        f"**{len(experiments)} lần chạy, {report['selected_runs']} lượt hợp lệ.** Mỗi file full giữ riêng một đợt.",
        "Seed theo thứ tự: " + ", ".join(map(str, report["seeds_in_run_order"])) + ". Các lần cùng seed vẫn là hai đợt đo riêng; không đổi seed hay gộp mất dòng.", "",
        "| Lần chạy | Seed | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | ERROR |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in tables["experiments"]:
        lines.append(f"| [{row['experiment_id']}](../raw/{row['experiment_id']}-full.jsonl) | {row['seed']} | {row['total']} | {row['optimal']} | {row['feasible']} | {row['timeout']} | {row['error']} |")
    lines += ["", "## Chất lượng nghiệm và runtime chung", "",
        f"Chất lượng dùng đủ {len(tables['instances'])} đồ thị của mỗi lần; gap tính theo nghiệm tốt nhất trên từng đồ thị trong tất cả các lần.",
        f"Runtime dùng cùng **{len(cohort)} đồ thị × {len(experiments)} lần × {len(tables['methods'])} cấu hình = {report['paired_rows']} lượt cùng môi trường**.",
        "Loại khỏi mọi lần và mọi cấu hình các đồ thị có lượt khôi phục khác môi trường/backend: " + ", ".join(sorted(excluded)) + ".", "",
        "| Cấu hình | Tổng | OPTIMAL | FEASIBLE | TIMEOUT | Khớp nghiệm tốt nhất | Gap TB (%) | Lượt runtime | Solve TB (s) | Build TB (s) | Wall TB (s) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in tables["methods"]:
        lines.append(f"| {row['method']} | {row['total']} | {row['optimal']} | {row['feasible']} | {row['timeout']} | {row['best_known_matches']} | {row['mean_gap_to_best_known_percent']:.3f} | {row['paired_runs']} | {row['paired_mean_solve_time_s']:.3f} | {row['paired_mean_build_time_s']:.3f} | {row['paired_mean_wall_time_s']:.3f} |")
    lines += ["", f"Có {len(set(report['seeds_in_run_order']))} seed khác nhau trong {len(experiments)} đợt; không xem các đợt trùng seed là các seed độc lập.",
        "Một số lượt ở đợt đầu chạy trực tiếp, các đợt sau dùng tiến trình riêng. Wall gồm chi phí khởi động worker; xem solve/build riêng và cột `paired_isolated_process_runs` khi so sánh.",
        "TIMEOUT/FEASIBLE vẫn có nghiệm hợp lệ nhưng chưa chứng minh tối ưu. Không cộng thời gian sleep hoặc lần đo bị thay vào runtime.", "",
        "## File tổng hợp", ""]
    for suffix, values in tables.items():
        lines.append(f"- [{suffix}.csv](../summary/coursework-comparison-{suffix}.csv): {len(values)} dòng.")
    lines += ["- [Metadata và checksum](coursework-comparison-diagnostics.json)."]
    if report["audit"]:
        lines.append(f"- [Biên bản kiểm tra sleep và gộp nguồn]({report['audit']}).")
    lines.append("")
    outputs = [(ROOT / "results/summary" / f"coursework-comparison-{suffix}.csv", values)
               for suffix, values in tables.items()]
    outputs += [(ROOT / "results/diagnostics/coursework-comparison-report.md", "\n".join(lines)),
                (ROOT / "results/diagnostics/coursework-comparison-diagnostics.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")]
    staged = []
    try:
        for target, content in outputs:
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name("." + target.name + "." + uuid.uuid4().hex[:8] + ".tmp")
            staged.append((temporary, target))
            if isinstance(content, str):
                temporary.write_text(content, encoding="utf-8")
            else:
                write_summary(content, temporary)
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != digest for p, digest in digests.items()):
            raise RuntimeError("Input changed while comparison was being built")
        for temporary, target in staged:
            temporary.replace(target)
            print(f"Wrote {target}")
    finally:
        for temporary, _ in staged:
            if temporary.exists():
                temporary.unlink()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--input", type=Path, default=ROOT / "results/raw/coursework-5a3319bb699b-full.jsonl")
    source.add_argument("--compare", nargs="+", type=Path, help="Compare complete full files, retaining each experiment and its seed")
    parser.add_argument("--audit", type=Path, help="Link this audit in the combined report (requires --compare)")
    args = parser.parse_args(argv)
    if args.audit and not args.compare:
        parser.error("--audit requires --compare")
    if args.compare:
        return compare_reports(args.compare, audit_path=args.audit)
    raw = args.input.resolve()
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    rows = check(raw)
    tables, cohort, excluded = build_tables(rows)
    report = diagnostic_report(rows, tables, cohort, excluded, raw)
    stem = raw.stem
    outputs = []
    for suffix, values in tables.items():
        outputs.append((ROOT / "results/summary" / f"{stem}-{suffix}.csv", values))
    outputs += [(ROOT / "results/diagnostics" / f"{stem}-diagnostics.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
                (ROOT / "results/diagnostics" / f"{stem}-report.md", markdown_report(report, tables, stem)),
                (ROOT / "results/diagnostics" / f"{stem}-verified.log", verified_log(rows, report))]
    staged = []
    try:
        for target, content in outputs:
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name("." + target.name + "." + uuid.uuid4().hex[:8] + ".tmp")
            staged.append((temporary, target))
            if isinstance(content, str):
                temporary.write_text(content, encoding="utf-8")
            else:
                write_summary(content, temporary)
        if hashlib.sha256(raw.read_bytes()).hexdigest() != digest:
            raise RuntimeError("Input changed while reports were being built")
        for temporary, target in staged:
            temporary.replace(target)
            print(f"Wrote {target}")
    finally:
        for temporary, _ in staged:
            if temporary.exists():
                temporary.unlink()
    print(f"Verified {len(rows)} jobs. Paired runtime: {len(cohort)} graphs; excluded: {', '.join(sorted(excluded))}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
