"""Draw the paper figures with cnsplots from the CSV files written by analyze.py.

Run from the repository root after analyze.py:

    python report/paper/analysis/figures.py

Each figure is saved as PDF (for LaTeX) and PNG (for quick preview).
"""

from __future__ import annotations

from pathlib import Path

import cnsplots as cns
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PAPER = Path(__file__).resolve().parents[1]
DATA = PAPER / "data"
FIG = PAPER / "figures"

BASELINE8 = ["P-RD", "P-ID", "O-RD", "O-ID", "CP", "CM", "GM", "CS"]
SAT9 = ["P-RD", "P-ID", "O-RD", "O-ID", "H-RD", "H-ID", "P-IB", "O-IB", "H-IB"]
CODE_ORDER = BASELINE8 + ["H-RD", "H-ID", "P-IB", "O-IB", "H-IB"]
BUDGET = 90.0

# One fixed colour per configuration so that every figure is consistent.
PALETTE = {
    "P-RD": "#c6dbef", "P-ID": "#6baed6", "P-IB": "#08519c",
    "O-RD": "#c7e9c0", "O-ID": "#41ab5d", "O-IB": "#00441b",
    "H-RD": "#fdd0a2", "H-ID": "#fd8d3c", "H-IB": "#a63603",
    "CP": "#9e9ac8", "CM": "#969696", "GM": "#252525", "CS": "#e7298a",
}
STYLE = {c: ("--" if c in ("P-RD", "O-RD", "H-RD") else ":" if c.endswith("IB") else "-")
         for c in CODE_ORDER}


def setup() -> None:
    cns.setup_matplotlib()
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]
    plt.rcParams["pdf.fonttype"] = 42


def save(name: str) -> None:
    cns.savefig(FIG / f"{name}.pdf")
    plt.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close("all")


def cactus(runs: pd.DataFrame) -> None:
    """Cumulative number of (graph, run) pairs proved optimal vs solve time."""
    cohort = runs[runs.cohort]
    total = cohort.groupby("code").size().iloc[0]
    rows = []
    for code, d in cohort[cohort.optimal].groupby("code"):
        t = np.sort(d.solve_time_s.clip(lower=1e-3).to_numpy())
        rows += [dict(code=code, time=x, solved=i + 1) for i, x in enumerate(t)]
    cum = pd.DataFrame(rows)
    mp = cns.multipanel(max_width=640)
    panels = [("A", BASELINE8, "8 cấu hình gốc"), ("B", SAT9, "9 cấu hình SAT")]
    for label, codes, title in panels:
        mp.panel(label, width=180, height=165, pad_left=34, pad_top=14,
                 margin_right=62, margin_bottom=26)
        ax = plt.gca()
        for code in codes:
            d = cum[cum.code == code]
            ax.step(np.r_[1e-3, d.time], np.r_[0, d.solved], where="post", color=PALETTE[code],
                    linestyle=STYLE[code], linewidth=1.1, label=f"{code} ({int(d.solved.max())})")
        ax.axvline(BUDGET, color="#b2182b", linewidth=0.7, linestyle="-.")
        ax.text(BUDGET * 0.93, 4, "90 s", color="#b2182b", ha="right", fontsize=6)
        ax.set_xscale("log")
        ax.set_xlim(1e-2, 120)
        ax.set_ylim(0, total)
        ax.set_xlabel("Thời gian solve (s, thang log)")
        ax.set_ylabel(f"Số cặp đồ thị-đợt OPTIMAL (/{total})")
        ax.set_title(title)
        ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=6,
                  handlelength=2.2)
    save("fig_cactus")


def cnf_sizes() -> None:
    sizes = pd.read_csv(DATA / "cnf_sizes.csv")
    sizes["mK"] = sizes.m * sizes.K
    mp = cns.multipanel(max_width=600)
    for label, col, ylab in [("A", "variables", "Số biến"), ("B", "clauses", "Số clause")]:
        mp.panel(label, width=170, height=140, pad_left=40, pad_top=14,
                 margin_right=30 if label == "A" else 70, margin_bottom=26)
        ax = plt.gca()
        cns.scatterplot(sizes, x="mK", y=col, hue="encoding", hue_order=["Pairwise", "Order", "Hybrid"],
                        palette={"Pairwise": PALETTE["P-ID"], "Order": PALETTE["O-ID"],
                                 "Hybrid": PALETTE["H-ID"]}, s=10, ax=ax)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel(r"$m \cdot U_0$ (thang log)")
        ax.set_ylabel(f"{ylab} tại $K=U_0$ (thang log)")
        leg = ax.get_legend()
        if label == "A" and leg:
            leg.remove()
        elif leg:
            leg.set_bbox_to_anchor((1.02, 1.0))
            leg.set_loc("upper left")
            leg.set_frame_on(False)
            leg.set_title(None)
    save("fig_cnf_size")


def build_dumbbell(runs: pd.DataFrame) -> None:
    cohort = runs[runs.cohort]
    med = cohort.groupby(["instance_id", "n", "code"]).build_time_s.median().reset_index()
    mp = cns.multipanel(max_width=620)
    for label, enc, (rd, inc) in [("A", "Pairwise", ("P-RD", "P-ID")), ("B", "Order", ("O-RD", "O-ID"))]:
        d = med[med.code.isin([rd, inc])].copy()
        d["mode"] = d.code.map({rd: "Repeated (RD)", inc: "Incremental (ID)"})
        order = (d[d.code == rd].sort_values("n").instance_id.tolist())
        mp.panel(label, width=150, height=250, pad_left=52, pad_top=14,
                 margin_right=20 if label == "A" else 90, margin_bottom=26)
        ax = plt.gca()
        cns.dumbbellplot(d, x="build_time_s", y="instance_id", hue="mode", order=order,
                         hue_order=["Incremental (ID)", "Repeated (RD)"], markersize=14,
                         linewidth=1.0, ax=ax)
        ax.set_xscale("log")
        ax.set_xlabel("Thời gian build trung vị (s, log)")
        ax.set_ylabel("")
        ax.set_title(enc)
        leg = ax.get_legend()
        if label == "A" and leg:
            leg.remove()
        elif leg:
            leg.set_bbox_to_anchor((1.02, 1.0))
            leg.set_loc("upper left")
            leg.set_frame_on(False)
    save("fig_build_dumbbell")


def paired_scatter(runs: pd.DataFrame) -> None:
    """Paired solve time of Order vs Pairwise (incremental descending) and O-ID vs CP-SAT."""
    cohort = runs[runs.cohort]
    mp = cns.multipanel(max_width=620)
    for label, (a, b), title in [("A", ("O-ID", "P-ID"), "RQ1: Order và Pairwise (ID)"),
                                 ("B", ("O-ID", "CS"), "RQ4: O-ID và CP-SAT")]:
        x = cohort[cohort.code == a].set_index(["instance_id", "run"])
        y = cohort[cohort.code == b].set_index(["instance_id", "run"])
        p = x[["solve_time_s", "optimal"]].join(y[["solve_time_s", "optimal"]], lsuffix="_a", rsuffix="_b")
        p["Trạng thái"] = np.select(
            [p.optimal_a & p.optimal_b, p.optimal_a & ~p.optimal_b, ~p.optimal_a & p.optimal_b],
            ["Cả hai OPT", f"Chỉ {a} OPT", f"Chỉ {b} OPT"], "Cả hai chưa OPT")
        p = p.reset_index()
        p["ta"] = p.solve_time_s_a.clip(lower=0.01)
        p["tb"] = p.solve_time_s_b.clip(lower=0.01)
        mp.panel(label, width=150, height=150, pad_left=36, pad_top=14,
                 margin_right=100 if label == "B" else 30, margin_bottom=26)
        ax = plt.gca()
        hues = ["Cả hai OPT", f"Chỉ {a} OPT", f"Chỉ {b} OPT", "Cả hai chưa OPT"]
        cns.scatterplot(p, x="ta", y="tb", hue="Trạng thái", hue_order=[h for h in hues if h in set(p["Trạng thái"])],
                        palette={hues[0]: "#2b8cbe", hues[1]: "#41ab5d", hues[2]: "#e7298a",
                                 hues[3]: "#969696"}, s=8, ax=ax)
        ax.set_xscale("log")
        ax.set_yscale("log")
        lim = (0.008, 150)
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ax.plot(lim, lim, color="#555555", linewidth=0.6, linestyle="--")
        ax.axvline(BUDGET, color="#b2182b", linewidth=0.5, linestyle="-.")
        ax.axhline(BUDGET, color="#b2182b", linewidth=0.5, linestyle="-.")
        ax.set_xlabel(f"Solve {a} (s, log)")
        ax.set_ylabel(f"Solve {b} (s, log)")
        ax.set_title(title)
        leg = ax.get_legend()
        if leg:
            leg.set_bbox_to_anchor((1.02, 1.0))
            leg.set_loc("upper left")
            leg.set_frame_on(False)
            leg.set_title(None)
    save("fig_paired_scatter")


def heatmap(runs: pd.DataFrame, inst: pd.DataFrame) -> None:
    piv = runs.pivot_table(index="instance_id", columns="code", values="optimal", aggfunc="sum")
    piv = piv.loc[inst.instance_id, CODE_ORDER].astype(float)
    piv.index = [i + ("" if c else "†") for i, c in zip(inst.instance_id, inst.cohort)]
    # cns.heatmapplot (PyComplexHeatmap) drops tick labels for this small matrix,
    # so the annotated matrix is drawn on a cnsplots figure with imshow.
    _heatmap_fallback(piv, int(runs["run"].nunique()))
    save("fig_heatmap")


def _heatmap_fallback(piv: pd.DataFrame, n_runs: int) -> None:
    cns.figure(430, 470)
    ax = plt.gca()
    im = ax.imshow(piv.to_numpy(), cmap="Blues", vmin=0, vmax=n_runs, aspect="auto")
    ax.set_xticks(range(piv.shape[1]), piv.columns, rotation=45, ha="right")
    ax.set_yticks(range(piv.shape[0]), piv.index)
    for (i, j), v in np.ndenumerate(piv.to_numpy()):
        ax.text(j, i, int(v), ha="center", va="center", fontsize=5.5,
                color="white" if v >= 0.7 * n_runs else "#333333")
    ax.axvline(7.5, color="#b2182b", linewidth=0.8)
    for y in (10.5, 21.5):
        ax.axhline(y, color="#555555", linewidth=0.6)
    ax.set_xlabel("Cấu hình (trái: 8 gốc; phải: 5 mở rộng)")
    ax.set_ylabel("Đồ thị († không thuộc tập runtime)")
    cb = plt.colorbar(im, ax=ax, fraction=0.04, pad=0.02, ticks=range(n_runs + 1))
    cb.set_label(f"Số đợt OPTIMAL (/{n_runs})")
    for s in ax.spines.values():
        s.set_visible(False)


def gap_strip(runs: pd.DataFrame) -> None:
    no = runs[~runs.optimal].copy()
    # Two panels side by side: a short, wide figure fits under a table on the same page.
    mp = cns.multipanel(max_width=620)
    for label, col, ylab in [("A", "gap_ref", r"Gap$_{\mathrm{ref}}$ (%)"),
                             ("B", "gap_cert", r"Gap$_{\mathrm{cert}}$ (%)")]:
        mp.panel(label, width=225, height=120, pad_left=34, pad_top=14,
                 margin_right=14, margin_bottom=30)
        ax = plt.gca()
        order = [c for c in CODE_ORDER if c in set(no.code)]
        cns.stripplot(no, x="code", y=col, order=order, size=1.6, showmedian=True, ax=ax,
                      hue="code", hue_order=order, palette=PALETTE)
        if ax.get_legend():
            ax.get_legend().remove()
        ax.set_xlabel("")
        ax.set_ylabel(ylab)
        ax.tick_params(axis="x", rotation=60)
        ax.set_title("Khoảng cách tới nghiệm tham chiếu" if col == "gap_ref"
                     else "Khoảng cận được xác nhận")
    save("fig_gap")


def rq2_solve_scatter(runs: pd.DataFrame) -> None:
    """RQ2: solve time of repeated (x) vs incremental (y) per (graph, run), runtime cohort."""
    cohort = runs[runs.cohort]
    mp = cns.multipanel(max_width=700)
    panels = [("A", "Pairwise", "P-RD", "P-ID"), ("B", "Order", "O-RD", "O-ID"),
              ("C", "Hybrid", "H-RD", "H-ID")]
    labels = ["Cả hai OPT", "Chỉ repeated OPT", "Chỉ incremental OPT", "Cả hai chưa OPT"]
    colors = dict(zip(labels, ["#2b8cbe", "#fd8d3c", "#41ab5d", "#969696"]))
    for label, enc, rd, inc in panels:
        x = cohort[cohort.code == rd].set_index(["instance_id", "run"])
        y = cohort[cohort.code == inc].set_index(["instance_id", "run"])
        p = x[["solve_time_s", "optimal"]].join(y[["solve_time_s", "optimal"]], lsuffix="_rd", rsuffix="_id")
        p["Trạng thái"] = np.select(
            [p.optimal_rd & p.optimal_id, p.optimal_rd & ~p.optimal_id, ~p.optimal_rd & p.optimal_id],
            labels[:3], labels[3])
        p = p.reset_index()
        p["t_rd"] = p.solve_time_s_rd.clip(lower=0.01)
        p["t_id"] = p.solve_time_s_id.clip(lower=0.01)
        last = label == "C"
        mp.panel(label, width=135, height=135, pad_left=36, pad_top=14,
                 margin_right=100 if last else 18, margin_bottom=26)
        ax = plt.gca()
        present = [h for h in labels if h in set(p["Trạng thái"])]
        cns.scatterplot(p, x="t_rd", y="t_id", hue="Trạng thái", hue_order=present,
                        palette={h: colors[h] for h in present}, s=8, ax=ax)
        ax.set_xscale("log")
        ax.set_yscale("log")
        lim = (0.008, 150)
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ax.plot(lim, lim, color="#555555", linewidth=0.6, linestyle="--")
        ax.axvline(BUDGET, color="#b2182b", linewidth=0.5, linestyle="-.")
        ax.axhline(BUDGET, color="#b2182b", linewidth=0.5, linestyle="-.")
        ax.set_xlabel(f"Solve {rd} (s, log)")
        ax.set_ylabel(f"Solve {inc} (s, log)")
        ax.set_title(enc)
        if ax.get_legend():
            ax.get_legend().remove()
        if last:   # one legend listing every status that occurs in any panel
            from matplotlib.lines import Line2D
            handles = [Line2D([], [], marker="o", linestyle="", markersize=4,
                              markerfacecolor=colors[h], markeredgecolor=colors[h]) for h in labels]
            ax.legend(handles, labels, loc="upper left", bbox_to_anchor=(1.02, 1.0),
                      frameon=False, fontsize=6)
    save("fig_rq2_solve")


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    setup()
    runs = pd.read_csv(DATA / "runs_tidy.csv")
    inst = pd.read_csv(DATA / "instances.csv")
    cactus(runs)
    cnf_sizes()
    build_dumbbell(runs)
    rq2_solve_scatter(runs)
    paired_scatter(runs)
    heatmap(runs, inst)
    gap_strip(runs)
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
