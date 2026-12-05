#!/usr/bin/env python3
"""plot_e8.py - E8: compaction churn (readwhilewriting), 2 GB cache, 14 threads, skew 10.
usage: python3 analysis/plot_e8.py data/results_e8_small.csv"""
import numpy as np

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
d, tag, fig_out = load("E8")
d["write_mb_s"] = d["write_mb_s"].fillna(0)
d["filter_per_get"] = (d["filter_hit"] + d["filter_miss"]) / d["reader_ops"]
g = summarize(d, ["write_mb_s", "cache"], tag)
g = g.merge(d.groupby(["write_mb_s", "cache"])["filter_per_get"].mean().reset_index(),
            on=["write_mb_s", "cache"])
rates = sorted(g["write_mb_s"].unique())
x = np.arange(len(rates))
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
panels = [("ops", "Reader throughput (ops/sec)", "Throughput"),
          ("p999", "p99.9 latency (µs)", "p99.9 latency"),
          ("filter_per_get", "Filter-block cache lookups per Get", "Filter lookups per read")]
for ax, (col, ylabel, title) in zip(axes, panels):
    for i, c in enumerate((LRU, HCC)):
        s = g[g["cache"] == c].set_index("write_mb_s").reindex(rates)
        scale = 1
        ax.bar(x + (i - 0.5) * 0.38, s[col] * scale, width=0.38, color=COL[c], label=LBL[c],
               yerr=s["ops_sd"] if col == "ops" else None, capsize=3)
    ax.set_xticks(x, ["no writes" if r == 0 else f"{r:g} MB/s" for r in rates])
    style(ax, title, "Background write rate (compactions on)", ylabel)
    if col == "ops":
        ax.yaxis.set_major_formatter(COMMAS)
for ax in axes:
    ax.set_ylim(top=ax.get_ylim()[1] * 1.2)    # room for the legend
axes[0].legend(frameon=False, fontsize=9, loc="upper left", ncol=2)
finish(fig, "E8 [0.5 GB DB] - Compaction churn (2 GB cache, 14 reader threads, skew 10, mean of 3 runs)",
       fig_out / f"{tag}_churn.png")
print(f"wrote {tag}_* charts and summary")