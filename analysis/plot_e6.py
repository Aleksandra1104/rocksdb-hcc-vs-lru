#!/usr/bin/env python3
"""plot_e6.py - E6: cache size sweep at 14 threads, skew 10 (crossover search).
usage: python3 analysis/plot_e6.py data/results_e6_small.csv"""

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
d, tag, fig_out = load("E6")
g = summarize(d, ["cache_mb", "cache"], tag)
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
for c in (LRU, HCC):
    s = g[g["cache"] == c].sort_values("cache_mb")
    kw = dict(color=COL[c], marker=MRK[c], markersize=5, linewidth=2, label=LBL[c],
              markeredgecolor="white")
    axes[0].errorbar(s["cache_mb"], s["ops"], yerr=s["ops_sd"], capsize=3, **kw)
    axes[1].plot(s["cache_mb"], s["data_miss"] * 100, **kw)
p = g.pivot(index="cache_mb", columns="cache", values="ops")
lead = (p[HCC] / p[LRU] - 1) * 100
axes[2].bar(lead.index, lead.values, width=20,
            color=[COL[HCC] if v > 0 else COL[LRU] for v in lead.values])
axes[2].axhline(0, color="#6b6b68", linewidth=0.8)
style(axes[0], "Throughput", "Block cache size (MB)", "Throughput (ops/sec)")
axes[0].yaxis.set_major_formatter(COMMAS)
axes[0].set_ylim(bottom=0)
style(axes[1], "Data-block miss ratio", "Block cache size (MB)", "Miss ratio (%)")
axes[1].set_ylim(bottom=0)
style(axes[2], "HyperClockCache faster (+) or slower (-)", "Block cache size (MB)", "Difference (%)")
axes[0].legend(frameon=False, fontsize=9, loc="upper left")
finish(fig, "E6 [0.5 GB DB] - Where does fast overtake smart? (14 threads, skew 10, mean of 3 runs)",
       fig_out / f"{tag}_crossover.png")
print(f"wrote {tag}_* charts and summary")