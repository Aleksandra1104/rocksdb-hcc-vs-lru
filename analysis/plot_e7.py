#!/usr/bin/env python3
"""plot_e7.py - E7: scan resistance (readwhilescanning vs. readrandom), skew 10.
usage: python3 analysis/plot_e7.py data/results_e7_small.csv"""

import sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "results"
LRU, HCC = "lru_cache", "auto_hyper_clock_cache"
COL = {LRU: "#2a78d6", HCC: "#eb6834"}
LBL = {LRU: "LRUCache", HCC: "HyperClockCache (auto)"}
MRK = {LRU: "o", HCC: "s"}
INK, MUTED, GRID = "#1f1f1e", "#6b6b68", "#e6e6e3"
COMMAS = FuncFormatter(lambda v, _: f"{v:,.0f}")


def load(exp):
    """Read the results file given on the command line, keep rows of `exp`."""
    src = Path(sys.argv[1])
    tag = src.stem.replace("results_", "")
    d = pd.read_csv(src)
    d = d[d["exp"] == exp].copy()
    d["extra_waits"] = d["vol_cs_per_op"] - d["misses_per_op"]
    fig_out = OUT / "figures" / f"{exp.lower()}_plots"
    fig_out.mkdir(parents=True, exist_ok=True)
    return d, tag, fig_out


def summarize(d, keys, tag):
    g = (d.groupby(keys, dropna=False)
           .agg(runs=("ops_sec", "size"), ops=("ops_sec", "mean"), ops_sd=("ops_sec", "std"),
                p50=("p50_us", "mean"), p99=("p99_us", "mean"), p999=("p999_us", "mean"),
                data_miss=("data_miss_ratio", "mean"), cpu_us=("cpu_us_per_op", "mean"),
                extra_waits_per_op=("extra_waits", "mean"))
           .reset_index())
    for c in ("bg_ops", "compact_write_mb"):
        if c in d:
            g = g.merge(d.groupby(keys, dropna=False)[c].mean().reset_index(), on=keys)
    g.round(4).to_csv(OUT / f"{tag}_summary.csv", index=False)
    return g


def style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=8)
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def finish(fig, title, path):
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)

# ---- this experiment
d, tag, fig_out = load("E7")
g = summarize(d, ["threads", "cache_mb", "cache", "bench"], tag)
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
for ax, t in zip(axes[:2], (1, 14)):
    for c in (LRU, HCC):
        for b, ls in (("readrandom", "-"), ("readwhilescanning", "--")):
            s = g[(g["threads"] == t) & (g["cache"] == c) & (g["bench"] == b)].sort_values("cache_mb")
            ax.errorbar(s["cache_mb"], s["ops"], yerr=s["ops_sd"], capsize=3, color=COL[c],
                        marker=MRK[c], linestyle=ls, linewidth=2, markersize=5,
                        markeredgecolor="white",
                        label=f"{LBL[c]}, {'with scan' if b != 'readrandom' else 'no scan'}")
    style(ax, f"{t} reader thread{'s' if t > 1 else ''}", "Block cache size (MB)",
          "Reader throughput (ops/sec)")
    ax.set_xscale("log", base=2)
    ax.set_xticks([64, 128, 256], ["64", "128", "256"])
    ax.minorticks_off()
    ax.set_ylim(0, ax.get_ylim()[1] * 1.3)    # room for the legend
    ax.yaxis.set_major_formatter(COMMAS)
axes[0].legend(frameon=False, fontsize=8, loc="upper left")
# slowdown caused by the scan
p = g.pivot_table(index=["threads", "cache_mb", "cache"], columns="bench", values="ops").reset_index()
p["loss"] = (1 - p["readwhilescanning"] / p["readrandom"]) * 100
for c in (LRU, HCC):
    for t, ls in ((1, "-"), (14, "--")):
        s = p[(p["cache"] == c) & (p["threads"] == t)].sort_values("cache_mb")
        axes[2].plot(s["cache_mb"], s["loss"], color=COL[c], marker=MRK[c], linestyle=ls,
                     linewidth=2, markersize=5, markeredgecolor="white",
                     label=f"{LBL[c]}, {t} thread{'s' if t > 1 else ''}")
style(axes[2], "Throughput lost to the scan", "Block cache size (MB)", "Loss (%)")
axes[2].set_xscale("log", base=2)
axes[2].set_xticks([64, 128, 256], ["64", "128", "256"])
axes[2].minorticks_off()
axes[2].legend(frameon=False, fontsize=8)
p.round(2).to_csv(fig_out.parent.parent / f"{tag}_scan_loss.csv", index=False)
finish(fig, "E7 [0.5 GB DB] - Scan resistance: reader throughput with and without a "
            "background full scan (skew 10, mean of 3 runs)", fig_out / f"{tag}_scan.png")
print(f"wrote {tag}_* charts and summary")