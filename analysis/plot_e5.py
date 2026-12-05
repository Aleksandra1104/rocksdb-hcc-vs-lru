#!/usr/bin/env python3
"""plot_e5.py - E5: LRU high-priority pool ratio 0 / 0.5 / 0.9 vs. HyperClockCache
(64 MB cache, skew 10, 1 and 14 threads).
usage: python3 analysis/plot_e5.py data/results_e5_small.csv"""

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
d, tag, fig_out = load("E5")
g = summarize(d, ["threads", "cache", "hipri"], tag)
g["label"] = g.apply(lambda r: f"LRU\npool {r['hipri']:g}" if r["cache"] == LRU else "HyperClock", axis=1)
g["order"] = g.apply(lambda r: r["hipri"] if r["cache"] == LRU else 9, axis=1)
SHADE = {0.0: "#a9c9ee", 0.5: "#2a78d6", 0.9: "#174a85"}

fig, axes = plt.subplots(1, 3, figsize=(13, 4))
panels = [(1, "ops", "Throughput (ops/sec)", "1 thread: throughput"),
          (14, "ops", "Throughput (ops/sec)", "14 threads: throughput"),
          (1, "data_miss", "Data-block miss ratio (%)", "1 thread: data-block miss ratio")]
for ax, (t, col, ylabel, title) in zip(axes, panels):
    s = g[g["threads"] == t].sort_values("order")
    scale = 100 if col == "data_miss" else 1
    colors = [SHADE.get(r["hipri"], "#2a78d6") if r["cache"] == LRU else COL[HCC] for _, r in s.iterrows()]
    bars = ax.bar(s["label"], s[col] * scale, color=colors,
                  yerr=s["ops_sd"] if col == "ops" else None, capsize=3)
    for b, v in zip(bars, s[col] * scale):
        ax.annotate(f"{v:,.1f}%" if col == "data_miss" else f"{v:,.0f}",
                    (b.get_x() + b.get_width() / 2, b.get_height()), xytext=(0, 3),
                    textcoords="offset points", ha="center", fontsize=8)
    style(ax, title, "", ylabel)
    if col == "ops":
        ax.yaxis.set_major_formatter(COMMAS)
finish(fig, "E5 [0.5 GB DB] - Does LRUCache's lead come from its high-priority pool? "
            "(64 MB cache, skew 10, mean of 3 runs)", fig_out / f"{tag}_hipri.png")
print(f"wrote {tag}_* charts and summary")