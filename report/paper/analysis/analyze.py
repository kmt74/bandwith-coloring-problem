"""Build every table, figure input and key number used in the BTL2 paper.

Run from the repository root:

    python report/paper/analysis/analyze.py

Inputs are every verified full run in ``results/raw`` and the GEOM JSON
files in ``data/benchmark``. Outputs go to ``report/paper/{data,tables}``.
Figures are drawn by ``figures.py`` from the CSV files written here.

Conventions (see Section 5.2 of the paper):
* U = objective (validated incumbent), L = ceil(best_bound) (certified).
* Gap_ref = 100 (U - B) / B with B the best U over all configurations/runs.
* Gap_cert = 100 (U - L) / U.
* Quality metrics use all 33 graphs x every run; runtime metrics use the cohort
  of graphs measured on Windows in every run: a graph with at least one Linux
  recovery row is excluded from every configuration and run.
"""

from __future__ import annotations

import glob
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
PAPER = ROOT / "report" / "paper"
DATA_OUT = PAPER / "data"
TAB_OUT = PAPER / "tables"
sys.path.insert(0, str(ROOT / "src"))


CODES = {
    "sat-pairwise-repeated": "P-RD", "sat-pairwise-incremental": "P-ID",
    "sat-order-repeated": "O-RD", "sat-order-incremental": "O-ID",
    "sat-hybrid-repeated": "H-RD", "sat-hybrid-incremental": "H-ID",
    "sat-pairwise-incremental-binary": "P-IB", "sat-order-incremental-binary": "O-IB",
    "sat-hybrid-incremental-binary": "H-IB",
    "cplex-cp": "CP", "cplex-mip": "CM", "gurobi-mip": "GM", "cp-sat": "CS",
}
CODE_ORDER = ["P-RD", "P-ID", "O-RD", "O-ID", "CP", "CM", "GM", "CS",
              "H-RD", "H-ID", "P-IB", "O-IB", "H-IB"]
BASELINE8 = CODE_ORDER[:8]
SAT9 = ["P-RD", "P-ID", "O-RD", "O-ID", "H-RD", "H-ID", "P-IB", "O-IB", "H-IB"]
TIME_TIE = 0.10      # relative tolerance for "tie" in paired time comparisons
TIME_FLOOR = 0.01    # seconds, avoids division by ~0 in ratios


def family(instance_id: str) -> str:
    return "GEOM" + ("a" if instance_id.endswith("a") else "b" if instance_id.endswith("b") else "")


def size_of(instance_id: str) -> int:
    return int("".join(ch for ch in instance_id if ch.isdigit()))


def band(n: int) -> str:
    return "20--40" if n <= 40 else "50--80" if n <= 80 else "90--120"


# --------------------------------------------------------------------- load

def load_runs() -> pd.DataFrame:
    rows = []
    for path in sorted(glob.glob(str(ROOT / "results" / "raw" / "coursework-*-full.jsonl"))):
        with open(path, encoding="utf-8-sig") as fh:
            rows += [json.loads(line) for line in fh if line.strip()]
    df = pd.DataFrame(rows)
    df["code"] = df["method"].map(CODES)
    assert df["code"].notna().all(), "unknown method"
    run_order = df.groupby("experiment_id")["started_at_utc"].min().sort_values().index
    df["run"] = df["experiment_id"].map({e: i + 1 for i, e in enumerate(run_order)})
    df["family"] = df["instance_id"].map(family)
    df["n"] = df["vertices"]
    df["m"] = df["edges"]
    df["band"] = df["n"].map(band)
    df["U"] = df["objective"].astype(int)

    def certified(row):
        b = row["best_bound"]
        lo = int(row["initial_lower_bound"])
        if b is None or (isinstance(b, float) and math.isnan(b)):
            return lo
        return max(lo, math.ceil(float(b) - 1e-6))

    df["L"] = df.apply(certified, axis=1)
    df["L0"] = df["initial_lower_bound"].astype(int)
    df["U0"] = df["initial_upper_bound"].astype(int)
    df["optimal"] = df["status"].eq("OPTIMAL")
    df["os"] = df["environment"].map(lambda e: "Linux" if "Linux" in e.get("os", "") else "Windows")
    df["isolated"] = df["execution"].map(lambda e: isinstance(e, dict) and e.get("mode") == "isolated-process")
    linux_graphs = set(df.loc[df["os"] == "Linux", "instance_id"])
    df["cohort"] = ~df["instance_id"].isin(linux_graphs)
    df["build_solve"] = df["build_time_s"] + df["solve_time_s"]
    assert (df["L"] <= df["U"]).all(), "certified bound above incumbent"
    assert (df.loc[df.optimal, "L"] == df.loc[df.optimal, "U"]).all(), "OPTIMAL without matching bound"
    assert df["validated"].all()
    return df


def instance_table(df: pd.DataFrame) -> pd.DataFrame:
    recs = []
    for path in sorted((ROOT / "data" / "benchmark").glob("GEOM*.json")):
        g = json.loads(path.read_text(encoding="utf-8"))
        w = [e[2] for e in g["edges"]]
        n, m = g["vertices"], len(g["edges"])
        recs.append(dict(instance_id=g["id"], n=n, m=m, density=2 * m / (n * (n - 1)),
                         w_min=min(w), w_mean=float(np.mean(w)), w_max=max(w)))
    inst = pd.DataFrame(recs)
    agg = df.groupby("instance_id").agg(L0=("L0", "first"), U0=("U0", "first"),
                                        B=("U", "min"), Lbest=("L", "max"),
                                        n_opt=("optimal", "sum"))
    inst = inst.merge(agg, on="instance_id")
    inst["family"] = inst["instance_id"].map(family)
    inst["band"] = inst["n"].map(band)
    inst["closed"] = inst["B"] == inst["Lbest"]
    inst = inst.merge(df.groupby("instance_id").cohort.first().reset_index(), on="instance_id")
    # every OPTIMAL row must report the same value, equal to B
    opt = df[df.optimal].groupby("instance_id")["U"].agg(["min", "max"])
    assert (opt["min"] == opt["max"]).all()
    inst = inst.sort_values(["family", "n"], key=lambda s: s if s.name != "family" else s.map(
        {"GEOM": 0, "GEOMa": 1, "GEOMb": 2})).reset_index(drop=True)
    return inst


# ------------------------------------------------------------- comparisons

def paired(df: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    key = ["instance_id", "run"]
    cols = key + ["optimal", "U", "L", "solve_time_s", "build_time_s", "build_solve",
                  "num_sat_calls", "cohort", "family", "band"]
    left = df[df.code == a][cols]
    right = df[df.code == b][cols]
    p = left.merge(right, on=key, suffixes=("_a", "_b"))
    assert len(p) == 33 * df["run"].nunique(), (a, b, len(p))
    return p


def wtl(values) -> tuple[int, int, int]:
    v = np.asarray(values)
    return int((v > 0).sum()), int((v == 0).sum()), int((v < 0).sum())


def compare(df: pd.DataFrame, a: str, b: str) -> dict:
    """Wins are counted for configuration ``a``."""
    p = paired(df, a, b)
    proof = wtl(p.optimal_a.astype(int) - p.optimal_b.astype(int))
    quality = wtl(p.U_b - p.U_a)
    both = p[p.optimal_a & p.optimal_b & p.cohort_a]
    ta = both.solve_time_s_a.clip(lower=TIME_FLOOR)
    tb = both.solve_time_s_b.clip(lower=TIME_FLOOR)
    rel = (tb - ta) / np.maximum(ta, tb)
    time = wtl(np.where(rel.abs() <= TIME_TIE, 0, np.sign(rel)))
    ratio = float(np.exp(np.mean(np.log(tb / ta)))) if len(both) else float("nan")
    tsa = both.build_solve_a.clip(lower=TIME_FLOOR)
    tsb = both.build_solve_b.clip(lower=TIME_FLOOR)
    ratio_total = float(np.exp(np.mean(np.log(tsb / tsa)))) if len(both) else float("nan")
    return dict(a=a, b=b, proof_w=proof[0], proof_t=proof[1], proof_l=proof[2],
                q_w=quality[0], q_t=quality[1], q_l=quality[2],
                pairs_both_opt=int((p.optimal_a & p.optimal_b).sum()),
                pairs_neither_opt=int((~p.optimal_a & ~p.optimal_b).sum()),
                both_opt=len(both), time_w=time[0], time_t=time[1], time_l=time[2],
                gm_ratio_solve=ratio, gm_ratio_total=ratio_total)


def summary_by_code(df: pd.DataFrame) -> pd.DataFrame:
    out = []
    for code in CODE_ORDER:
        d = df[df.code == code]
        c = d[d.cohort]
        nonopt = d[~d.optimal]
        out.append(dict(
            code=code, total=len(d), optimal=int(d.optimal.sum()),
            feasible=int(d.status.eq("FEASIBLE").sum()), timeout=int(d.status.eq("TIMEOUT").sum()),
            error=int(d.status.eq("ERROR").sum()),
            match_best=int(d.U.eq(d.B).sum()),
            gap_ref_mean=d.gap_ref.mean(), gap_cert_mean=d.gap_cert.mean(),
            gap_cert_median_nonopt=nonopt.gap_cert.median() if len(nonopt) else 0.0,
            graphs_opt_any=int(d.groupby("instance_id").optimal.any().sum()),
            graphs_opt_all=int(d.groupby("instance_id").optimal.all().sum()),
            rt_runs=len(c), solve_mean=c.solve_time_s.mean(), solve_median=c.solve_time_s.median(),
            build_mean=c.build_time_s.mean(), build_median=c.build_time_s.median(),
            build_max=c.build_time_s.max(), wall_mean=c.wall_time_s.mean(),
            total_mean=c.build_solve.mean(), total_median=c.build_solve.median(),
            calls_median=d.num_sat_calls.median() if d.num_sat_calls.notna().any() else float("nan"),
            calls_mean=d.num_sat_calls.mean() if d.num_sat_calls.notna().any() else float("nan"),
            vars_median=d.num_variables.median(), clauses_median=d.num_constraints.median(),
        ))
    return pd.DataFrame(out)


# --------------------------------------------------------------- CNF size

def cnf_sizes(inst: pd.DataFrame) -> pd.DataFrame:
    """Rebuild each encoding at the same domain K = U0 and count variables/clauses.

    Only sizes are measured (no solving, no timing), so this is independent of
    the benchmark machine.
    """
    from bcp_bench.sat_encodings.hybrid_assignment_order import encode_hybrid
    from bcp_bench.sat_encodings.order_threshold import encode_order_threshold
    from bcp_bench.sat_encodings.pairwise_assignment import encode_pairwise
    from bcp_bench.weighted_graph import load_graph

    encoders = {"Pairwise": encode_pairwise, "Order": encode_order_threshold, "Hybrid": encode_hybrid}
    recs = []
    for row in inst.itertuples():
        graph = load_graph(ROOT / "data" / "benchmark" / f"{row.instance_id}.json")
        for name, encode in encoders.items():
            enc = encode(graph, int(row.U0))
            literals = sum(len(c) for c in enc.clauses)
            # Clause groups: "one color" = ALO + pairwise AMO (Pairwise) or the monotone
            # order chain (Order/Hybrid, plus channeling for Hybrid); "distance" = edge clauses.
            one_color = (getattr(enc, "num_alo_clauses", 0) + getattr(enc, "num_amo_clauses", 0)
                         + getattr(enc, "num_order_clauses", 0)
                         + getattr(enc, "num_channeling_clauses", 0))
            if name == "Hybrid":   # HybridEncoding inherits ALO/AMO counters it never fills
                one_color = enc.num_order_clauses + enc.num_channeling_clauses
            recs.append(dict(instance_id=row.instance_id, n=row.n, m=row.m, K=int(row.U0),
                             encoding=name, variables=enc.num_variables,
                             clauses=enc.num_clauses, literals=literals,
                             one_color_clauses=one_color, distance_clauses=enc.num_edge_clauses))
            del enc
    return pd.DataFrame(recs)


# ------------------------------------------------------------- LaTeX utils

def fmt(x, nd=1):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "--"
    if isinstance(x, (int, np.integer)):
        return f"{int(x):,}".replace(",", "\\,")
    return f"{x:,.{nd}f}".replace(",", "\\,")


def write(name: str, body: str) -> None:
    (TAB_OUT / name).write_text(body, encoding="utf-8")


def tex_overall(s: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}lrrrrrrrrr@{}}", r"\toprule",
             r"Mã & OPT & FEAS/TO & Khớp $B$ & $\overline{\mathrm{Gap}}_{\mathrm{ref}}$ (\%) & "
             r"$\overline{\mathrm{Gap}}_{\mathrm{cert}}$ (\%) & Solve TV (s) & Solve TB (s) & "
             r"Build TB (s) & Build max (s)\\",
             r"\midrule"]
    for i, r in enumerate(s.itertuples()):
        if i == 8:
            lines.append(r"\midrule")
        lines.append(f"{r.code} & {r.optimal} & {r.feasible + r.timeout} & {r.match_best} & "
                     f"{fmt(r.gap_ref_mean, 2)} & {fmt(r.gap_cert_mean, 2)} & {fmt(r.solve_median, 2)} & "
                     f"{fmt(r.solve_mean, 2)} & {fmt(r.build_mean, 2)} & {fmt(r.build_max, 1)}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_compare(rows: list[dict], title_a="A", title_b="B") -> str:
    lines = [r"\begin{tabular}{@{}llccrrrcc@{}}", r"\toprule",
             r" & & & & \multicolumn{2}{c}{Mọi cặp} & \multicolumn{3}{c}{Tập runtime}\\",
             r"\cmidrule(lr){5-6}\cmidrule(l){7-9}",
             r"$A$ & $B$ & OPT ($+/=/-$) & $U$ ($+/=/-$) & Cả hai OPT & Cả hai chưa OPT & "
             r"Cùng OPT & Solve ($+/=/-$) & $\mathrm{GM}(t_B/t_A)$\\", r"\midrule"]
    for r in rows:
        if r is None:
            lines.append(r"\midrule")
            continue
        lines.append(f"{r['a']} & {r['b']} & {r['proof_w']}/{r['proof_t']}/{r['proof_l']} & "
                     f"{r['q_w']}/{r['q_t']}/{r['q_l']} & {r['pairs_both_opt']} & "
                     f"{r['pairs_neither_opt']} & {r['both_opt']} & "
                     f"{r['time_w']}/{r['time_t']}/{r['time_l']} & {fmt(r['gm_ratio_solve'], 2)}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_bands(df: pd.DataFrame, inst: pd.DataFrame) -> str:
    groups = [("band", "20--40"), ("band", "50--80"), ("band", "90--120"),
              ("family", "GEOM"), ("family", "GEOMa"), ("family", "GEOMb")]
    head = " & ".join(f"$n$ {g}" if k == "band" else g for k, g in groups)
    runs = df["run"].nunique()
    counts = [int((inst[k] == g).sum()) * runs for k, g in groups]
    lines = [r"\begin{tabular}{@{}l" + "r" * len(groups) + "r@{}}", r"\toprule",
             f"Mã & {head} & Tổng\\\\",
             "Số lượt & " + " & ".join(str(c) for c in counts) + f" & {33 * runs}\\\\", r"\midrule"]
    for i, code in enumerate(CODE_ORDER):
        if i == 8:
            lines.append(r"\midrule")
        d = df[df.code == code]
        cells = [str(int(d[d[k] == g].optimal.sum())) for k, g in groups]
        lines.append(f"{code} & " + " & ".join(cells) + f" & {int(d.optimal.sum())}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_rq2(df: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}llrrrrrrr@{}}", r"\toprule",
             r"Encoding & Mã & OPT & Build TV & Build TB & Solve TV & Build+solve TV & "
             r"Lời gọi SAT TV & $\overline{\mathrm{Gap}}_{\mathrm{ref}}$ (\%)\\", r"\midrule"]
    for enc, pair in [("Pairwise", ("P-RD", "P-ID")), ("Order", ("O-RD", "O-ID")),
                      ("Hybrid", ("H-RD", "H-ID"))]:
        for code in pair:
            d = df[df.code == code]
            c = d[d.cohort]
            lines.append(f"{enc if code.endswith('RD') else ''} & {code} & {int(d.optimal.sum())} & "
                         f"{fmt(c.build_time_s.median(), 3)} & {fmt(c.build_time_s.mean(), 3)} & "
                         f"{fmt(c.solve_time_s.median(), 2)} & {fmt(c.build_solve.median(), 2)} & "
                         f"{fmt(d.num_sat_calls.median(), 0)} & {fmt(d.gap_ref.mean(), 2)}\\\\")
        if enc != "Hybrid":
            lines.append(r"\addlinespace")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_rq3(df: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule",
             r"Mã & OPT & Khớp $B$ & $\overline{\mathrm{Gap}}_{\mathrm{ref}}$ (\%) & "
             r"Gap$_{\mathrm{ref}}$ TB khi chưa OPT (\%) & Lời gọi SAT TV\\", r"\midrule"]
    for i, code in enumerate(["O-ID", "O-IB", "P-ID", "P-IB", "H-ID", "H-IB"]):
        d = df[df.code == code]
        no = d[~d.optimal]
        lines.append(f"{code} & {int(d.optimal.sum())} & {int(d.U.eq(d.B).sum())} & "
                     f"{fmt(d.gap_ref.mean(), 2)} & {fmt(no.gap_ref.mean(), 2)} & "
                     f"{fmt(d.num_sat_calls.median(), 0)}\\\\")
        if i % 2 == 1 and i < 5:
            lines.append(r"\addlinespace")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_sizes(sizes: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}lrrrrrr@{}}", r"\toprule",
             r"Encoding & \multicolumn{3}{c}{Số biến} & \multicolumn{3}{c}{Số clause}\\",
             r"\cmidrule(lr){2-4}\cmidrule(l){5-7}",
             r" & Nhỏ nhất & Trung vị & Lớn nhất & Nhỏ nhất & Trung vị & Lớn nhất\\", r"\midrule"]
    for enc in ["Pairwise", "Order", "Hybrid"]:
        d = sizes[sizes.encoding == enc]
        lines.append(f"{enc} & {fmt(int(d.variables.min()))} & {fmt(int(d.variables.median()))} & "
                     f"{fmt(int(d.variables.max()))} & {fmt(int(d.clauses.min()))} & "
                     f"{fmt(int(d.clauses.median()))} & {fmt(int(d.clauses.max()))}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_instance_groups(inst: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}llrrrrrrr@{}}", r"\toprule",
             r"Họ & $n$ & Số đồ thị & $m$ & Mật độ & $w_{\max}$ & $L_0$ & $U_0$ & Đã đóng\\",
             r"\midrule"]
    for fam in ["GEOM", "GEOMa", "GEOMb"]:
        for b in ["20--40", "50--80", "90--120"]:
            d = inst[(inst.family == fam) & (inst.band == b)]
            def rng(s, nd=0):
                lo, hi = f"{s.min():.{nd}f}", f"{s.max():.{nd}f}"
                return lo if lo == hi else f"{lo}--{hi}"
            lines.append(f"{fam if b == '20--40' else ''} & {b} & {len(d)} & {rng(d.m)} & "
                         f"{rng(d.density, 2)} & {rng(d.w_max)} & {rng(d.L0)} & {rng(d.U0)} & "
                         f"{int(d.closed.sum())}/{len(d)}\\\\")
        if fam != "GEOMb":
            lines.append(r"\addlinespace")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_instances_full(inst: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}lrrrrrrrrrc@{}}", r"\toprule",
             r"Đồ thị & $n$ & $m$ & Mật độ & $w_{\min}$ & $\bar w$ & $w_{\max}$ & $L_0$ & $U_0$ & "
             r"$B$ & $L^\ast$ \\", r"\midrule"]
    for r in inst.itertuples():
        star = r"$^\ast$" if r.closed else ""
        lines.append(f"{r.instance_id}{'' if r.cohort else r'$^\dagger$'} & {r.n} & {r.m} & "
                     f"{r.density:.3f} & {r.w_min} & {r.w_mean:.2f} & {r.w_max} & {r.L0} & {r.U0} & "
                     f"{r.B}{star} & {r.Lbest}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_matrix(df: pd.DataFrame, inst: pd.DataFrame) -> str:
    cols = CODE_ORDER
    lines = [r"\begin{tabular}{@{}l" + "c" * len(cols) + "@{}}", r"\toprule",
             "Đồ thị & " + " & ".join(cols) + r"\\", r"\midrule"]
    piv = df.pivot_table(index="instance_id", columns="code", values="optimal", aggfunc="sum")
    best = df.groupby(["instance_id", "code"]).U.min().unstack()
    runs = df["run"].nunique()
    for r in inst.itertuples():
        cells = []
        for c in cols:
            k = int(piv.loc[r.instance_id, c])
            u = int(best.loc[r.instance_id, c])
            mark = "" if u == r.B else r"\,$\uparrow$"
            cells.append((rf"\textbf{{{k}}}" if k == runs else str(k)) + mark)
        lines.append(f"{r.instance_id} & " + " & ".join(cells) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_runs(df: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}clrrrrrrr@{}}", r"\toprule",
             r"Đợt & ID & Seed & Lượt & OPT & FEAS & TIMEOUT & ERROR & Tiến trình riêng\\",
             r"\midrule"]
    for run, d in df.groupby("run"):
        lines.append(f"{run} & \\texttt{{{d.experiment_id.iloc[0].replace('coursework-', '')}}} & "
                     f"{d.seed.iloc[0]} & {len(d)} & {int(d.optimal.sum())} & "
                     f"{int(d.status.eq('FEASIBLE').sum())} & {int(d.status.eq('TIMEOUT').sum())} & "
                     f"{int(d.status.eq('ERROR').sum())} & {int(d.isolated.sum())}\\\\")
    lines += [r"\midrule",
              f"Tổng & & & {len(df)} & {int(df.optimal.sum())} & {int(df.status.eq('FEASIBLE').sum())} & "
              f"{int(df.status.eq('TIMEOUT').sum())} & {int(df.status.eq('ERROR').sum())} & "
              f"{int(df.isolated.sum())}\\\\", r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


RQ1_CODES = [("P-RD", "Pairwise"), ("O-RD", "Order"), ("P-ID", "Pairwise"), ("O-ID", "Order")]
RQ1_GROUPS = [("band", "20--40", "$n$ 20--40"), ("band", "50--80", "$n$ 50--80"),
              ("band", "90--120", "$n$ 90--120"), ("family", "GEOM", "GEOM"),
              ("family", "GEOMa", "GEOMa"), ("family", "GEOMb", "GEOMb")]


def rq1_groups(df: pd.DataFrame, inst: pd.DataFrame, sizes: pd.DataFrame) -> pd.DataFrame:
    """Pairwise vs Order by size band and GEOM family (RQ1 table of the outline)."""
    runs = df["run"].nunique()
    recs = []
    for key, value, label in RQ1_GROUPS:
        graphs = inst.loc[inst[key] == value, "instance_id"]
        for code, enc in RQ1_CODES:
            d = df[(df.code == code) & df.instance_id.isin(graphs)]
            c = d[d.cohort]
            sz = sizes[(sizes.encoding == enc) & sizes.instance_id.isin(graphs)]
            recs.append(dict(group=label, graphs=len(graphs), code=code, runs=len(d),
                             optimal=int(d.optimal.sum()), gap_ref=d.gap_ref.mean(),
                             rt_runs=len(c), build_mean=c.build_time_s.mean(),
                             solve_median=c.solve_time_s.median(),
                             clauses_median=int(sz.clauses.median())))
            assert len(d) == len(graphs) * runs
    return pd.DataFrame(recs)


def tex_rq1_groups(t: pd.DataFrame) -> str:
    lines = [r"\begin{tabular}{@{}llrlrrrrr@{}}", r"\toprule",
             r"Nhóm & Số ĐT & Lượt & Mã & OPT & $\overline{\mathrm{Gap}}_{\mathrm{ref}}$ (\%) & "
             r"Build TB (s) & Solve TV (s) & Clause tại $U_0$ (TV)\\", r"\midrule"]
    for i, (group, d) in enumerate(t.groupby("group", sort=False)):
        if i:
            lines.append(r"\addlinespace")
        for j, r in enumerate(d.itertuples()):
            first = j == 0
            lines.append(f"{group if first else ''} & {r.graphs if first else ''} & "
                         f"{r.runs if first else ''} & {r.code} & {r.optimal} & {fmt(r.gap_ref, 2)} & "
                         f"{fmt(r.build_mean, 2)} & {fmt(r.solve_median, 2)} & {fmt(r.clauses_median)}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


RQ3_ORDER = ["O-RD", "H-RD", "O-ID", "H-ID", "O-IB", "H-IB", "P-ID", "P-IB"]


def difficulty_groups(df: pd.DataFrame) -> dict[str, list[str]]:
    """Easy: every configuration proves every run; open: no run proves; hard: the rest."""
    runs = df["run"].nunique()
    per = df.pivot_table(index="instance_id", columns="code", values="optimal", aggfunc="sum")
    easy = sorted(per.index[(per == runs).all(axis=1)])
    open_ = sorted(per.index[(per == 0).all(axis=1)])
    hard = sorted(g for g in per.index if g not in easy and g not in open_)
    return {"easy": easy, "hard": hard, "open": open_}


def tex_rq3_difficulty(df: pd.DataFrame, groups: dict[str, list[str]]) -> str:
    names = [("easy", "Dễ"), ("hard", "Khó, đã giải"), ("open", "Còn mở")]
    runs = df["run"].nunique()
    head = " & ".join(rf"\multicolumn{{3}}{{c}}{{{label} ({len(groups[k])} ĐT)}}" for k, label in names)
    lines = [r"\begin{tabular}{@{}l" + "rrr" * 3 + "@{}}", r"\toprule",
             f" & {head}\\\\",
             r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(l){8-10}",
             "Mã" + r" & OPT & $\overline{\mathrm{Gap}}_{\mathrm{ref}}$ & $\overline{\mathrm{Gap}}_{\mathrm{cert}}$" * 3
             + r"\\", r"\midrule"]
    for i, code in enumerate(RQ3_ORDER):
        if i in (2, 4, 6):
            lines.append(r"\addlinespace")
        cells = []
        for key, _ in names:
            d = df[(df.code == code) & df.instance_id.isin(groups[key])]
            cells += [f"{int(d.optimal.sum())}/{len(groups[key]) * runs}",
                      fmt(d.gap_ref.mean(), 2), fmt(d.gap_cert.mean(), 1)]
        lines.append(f"{code} & " + " & ".join(cells) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def tex_rq3_hybrid_cost(df: pd.DataFrame, sizes: pd.DataFrame) -> str:
    """Model size (at K = U0) and build cost of Order versus Hybrid."""
    o = sizes[sizes.encoding == "Order"].set_index("instance_id")
    h = sizes[sizes.encoding == "Hybrid"].set_index("instance_id")
    channel = h.one_color_clauses - o.one_color_clauses      # Hybrid = order chain + channeling
    rows = {
        "Order": dict(vars=o.variables, chain=o.one_color_clauses, channel=channel * 0,
                      dist=o.distance_clauses, total=o.clauses),
        "Hybrid": dict(vars=h.variables, chain=o.one_color_clauses, channel=channel,
                       dist=h.distance_clauses, total=h.clauses),
    }
    lines = [r"\begin{tabular}{@{}lrrrrrrrr@{}}", r"\toprule",
             r" & \multicolumn{5}{c}{Kích thước tại $K=U_0$ (trung vị 33 đồ thị)} & "
             r"\multicolumn{3}{c}{Build TB (s)}\\",
             r"\cmidrule(lr){2-6}\cmidrule(l){7-9}",
             r"Encoding & Biến & Clause đơn điệu & Clause channeling & Clause khoảng cách & Tổng clause & "
             r"RD & ID & IB\\", r"\midrule"]
    for enc, prefix in [("Order", "O"), ("Hybrid", "H")]:
        r = rows[enc]
        builds = [df[(df.code == f"{prefix}-{m}") & df.cohort].build_time_s.mean() for m in ("RD", "ID", "IB")]
        lines.append(f"{enc} & {fmt(int(r['vars'].median()))} & {fmt(int(r['chain'].median()))} & "
                     f"{fmt(int(r['channel'].median()))} & {fmt(int(r['dist'].median()))} & "
                     f"{fmt(int(r['total'].median()))} & " + " & ".join(fmt(b, 2) for b in builds) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


RQ4_ORDER = ["O-RD", "O-ID", "CS", "CP", "P-RD", "P-ID", "GM", "CM"]
# Second RQ4 table: the five extensions next to the SAT reference (O-ID) and the strongest baseline (CS).
RQ4_EXT_ORDER = ["O-ID", "CS", "H-RD", "H-ID", "O-IB", "H-IB", "P-IB"]


def rq4_criteria(df: pd.DataFrame, codes: list[str] = RQ4_ORDER) -> pd.DataFrame:
    """Per-criterion profile of a list of configurations (RQ4)."""
    runs = df["run"].nunique()
    recs = []
    for code in codes:
        d = df[df.code == code]
        c = d[d.cohort]
        per_graph = d.groupby("instance_id")
        n_opt = per_graph.optimal.sum()
        recs.append(dict(
            code=code, optimal=int(d.optimal.sum()), total=len(d),
            opt_large=int(d[d.band == "90--120"].optimal.sum()),
            large_total=int((d.band == "90--120").sum()),
            gap_ref=d.gap_ref.mean(), gap_cert=d.gap_cert.mean(),
            solve_median=c.solve_time_s.median(), build_mean=c.build_time_s.mean(),
            build_max=d.build_time_s.max(), wall_max=d.wall_time_s.max(),
            wall_over_100=int((d.wall_time_s > 100).sum()),
            graphs_proof_unstable=int(((n_opt > 0) & (n_opt < runs)).sum()),
            graphs_U_varies=int((per_graph.U.nunique() > 1).sum()),
            vars_median=int(d.num_variables.median()), cons_median=int(d.num_constraints.median()),
        ))
    return pd.DataFrame(recs)


def tex_rq4_criteria(t: pd.DataFrame, rule_after: int | None = None) -> str:
    lines = [r"\begin{tabular}{@{}lrrrrrrrrrr@{}}", r"\toprule",
             r" & \multicolumn{2}{c}{Chứng minh} & \multicolumn{2}{c}{Chất lượng / cận}"
             r" & \multicolumn{3}{c}{Chi phí} & \multicolumn{2}{c}{Ổn định} & Mô hình\\",
             r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-8}\cmidrule(lr){9-10}\cmidrule(l){11-11}",
             r"Mã & OPT & OPT $n{\ge}90$ & $\overline{\mathrm{Gap}}_{\mathrm{ref}}$ (\%) & "
             r"$\overline{\mathrm{Gap}}_{\mathrm{cert}}$ (\%) & Solve TV (s) & Build TB (s) & "
             r"Wall $>100$\,s & ĐT đổi OPT & ĐT đổi $U$ & Biến / ràng buộc\\", r"\midrule"]
    for i, r in enumerate(t.itertuples()):
        if rule_after is not None and i == rule_after:
            lines.append(r"\midrule")
        lines.append(f"{r.code} & {r.optimal}/{r.total} & {r.opt_large}/{r.large_total} & "
                     f"{fmt(r.gap_ref, 2)} & {fmt(r.gap_cert, 1)} & {fmt(r.solve_median, 2)} & "
                     f"{fmt(r.build_mean, 2)} & {r.wall_over_100} & {r.graphs_proof_unstable} & "
                     f"{r.graphs_U_varies} & {fmt(r.vars_median)} / {fmt(r.cons_median)}\\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------- main

def main() -> None:
    DATA_OUT.mkdir(parents=True, exist_ok=True)
    TAB_OUT.mkdir(parents=True, exist_ok=True)
    df = load_runs()
    inst = instance_table(df)
    df = df.merge(inst[["instance_id", "B"]], on="instance_id")
    df["gap_ref"] = 100 * (df.U - df.B) / df.B
    df["gap_cert"] = 100 * (df.U - df.L) / df.U

    keep = ["instance_id", "family", "band", "n", "m", "run", "experiment_id", "seed", "method", "code",
            "status", "optimal", "U", "L", "L0", "U0", "B", "gap_ref", "gap_cert", "build_time_s",
            "solve_time_s", "wall_time_s", "build_solve", "num_variables", "num_constraints",
            "num_sat_calls", "os", "isolated", "cohort"]
    df[keep].to_csv(DATA_OUT / "runs_tidy.csv", index=False)
    inst.to_csv(DATA_OUT / "instances.csv", index=False)

    s = summary_by_code(df)
    s.to_csv(DATA_OUT / "summary_by_code.csv", index=False)

    comps = {
        "rq1": [("O-RD", "P-RD"), ("O-ID", "P-ID"), ("O-IB", "P-IB")],
        "rq2": [("P-ID", "P-RD"), ("O-ID", "O-RD"), ("H-ID", "H-RD")],
        "rq3h": [("H-RD", "O-RD"), ("H-ID", "O-ID"), ("H-IB", "O-IB")],
        "rq3b": [("P-IB", "P-ID"), ("O-IB", "O-ID"), ("H-IB", "H-ID")],
        "rq4": [("O-RD", "CS"), ("O-ID", "CS"), ("O-ID", "CP"), ("O-ID", "GM"), ("O-ID", "CM"),
                ("CS", "CP"), ("GM", "CM")],
    }
    all_comp = []
    for key, pairs in comps.items():
        rows = [compare(df, a, b) for a, b in pairs]
        for r in rows:
            r["group"] = key
        all_comp += rows
    comp = pd.DataFrame(all_comp)
    comp.to_csv(DATA_OUT / "paired_comparisons.csv", index=False)
    by = {k: [r for r in all_comp if r["group"] == k] for k in comps}

    write("tab_runs.tex", tex_runs(df))
    write("tab_instance_groups.tex", tex_instance_groups(inst))
    write("tab_instances_full.tex", tex_instances_full(inst))
    write("tab_overall.tex", tex_overall(s))
    write("tab_bands.tex", tex_bands(df, inst))
    write("tab_rq1.tex", tex_compare(by["rq1"]))
    write("tab_rq2_pairs.tex", tex_compare(by["rq2"]))
    write("tab_rq2.tex", tex_rq2(df))
    write("tab_rq3_pairs.tex", tex_compare(by["rq3h"] + [None] + by["rq3b"]))
    write("tab_rq3.tex", tex_rq3(df))
    write("tab_rq4_pairs.tex", tex_compare(by["rq4"]))
    crit = rq4_criteria(df)
    crit.to_csv(DATA_OUT / "rq4_criteria.csv", index=False)
    write("tab_rq4_criteria.tex", tex_rq4_criteria(crit))
    crit_ext = rq4_criteria(df, RQ4_EXT_ORDER)
    crit_ext.to_csv(DATA_OUT / "rq4_criteria_extended.csv", index=False)
    write("tab_rq4_criteria_ext.tex", tex_rq4_criteria(crit_ext, rule_after=2))
    write("tab_matrix.tex", tex_matrix(df, inst))

    sizes = cnf_sizes(inst)
    sizes.to_csv(DATA_OUT / "cnf_sizes.csv", index=False)
    write("tab_sizes.tex", tex_sizes(sizes))
    write("tab_rq3_hybrid_cost.tex", tex_rq3_hybrid_cost(df, sizes))
    g1 = rq1_groups(df, inst, sizes)
    g1.to_csv(DATA_OUT / "rq1_groups.csv", index=False)
    write("tab_rq1_groups.tex", tex_rq1_groups(g1))
    groups = difficulty_groups(df)
    (DATA_OUT / "difficulty_groups.json").write_text(json.dumps(groups, indent=1), encoding="utf-8")
    write("tab_rq3_difficulty.tex", tex_rq3_difficulty(df, groups))

    # ---- key numbers for the text (printed, and saved as JSON for traceability)
    piv = sizes.pivot(index="instance_id", columns="encoding", values="clauses")
    one = sizes.pivot(index="instance_id", columns="encoding", values="one_color_clauses")
    dist = sizes.pivot(index="instance_id", columns="encoding", values="distance_clauses")
    lit = sizes.pivot(index="instance_id", columns="encoding", values="literals")

    def span(series):
        return [round(float(series.min()), 3), round(float(series.median()), 3), round(float(series.max()), 3)]

    structure = dict(
        pairwise_amo_share=span(one.Pairwise / piv.Pairwise),
        pairwise_distance_share=span(dist.Pairwise / piv.Pairwise),
        amo_over_order_chain=span(one.Pairwise / one.Order),
        distance_P_over_O=span(dist.Pairwise / dist.Order),
        literals_P_over_O=span(lit.Pairwise / lit.Order),
    )
    key = dict(
        cnf_structure_min_median_max=structure,
        rows=len(df), opt=int(df.optimal.sum()), feas=int(df.status.eq("FEASIBLE").sum()),
        timeout=int(df.status.eq("TIMEOUT").sum()), error=int(df.status.eq("ERROR").sum()),
        graphs_closed=int(inst.closed.sum()), graphs_any_opt=int((inst.n_opt > 0).sum()),
        linux_rows=int((df.os == "Linux").sum()), isolated_rows=int(df.isolated.sum()),
        runs=int(df["run"].nunique()), seeds=sorted(int(x) for x in df.seed.unique()),
        runtime_graphs=int(inst.cohort.sum()),
        excluded_runtime=sorted(inst.loc[~inst.cohort, "instance_id"]),
        clause_ratio_P_over_O_median=float((piv.Pairwise / piv.Order).median()),
        clause_ratio_P_over_O_min=float((piv.Pairwise / piv.Order).min()),
        clause_ratio_P_over_O_max=float((piv.Pairwise / piv.Order).max()),
        clause_ratio_H_over_O_median=float((piv.Hybrid / piv.Order).median()),
        open_graphs=inst.loc[~inst.closed, ["instance_id", "B", "Lbest"]].to_dict("records"),
    )
    (DATA_OUT / "key_numbers.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 40)
    print(json.dumps(key, indent=1))
    print(s.round(3).to_string())
    print(comp.round(3).to_string())
    print(inst.to_string())


if __name__ == "__main__":
    main()
