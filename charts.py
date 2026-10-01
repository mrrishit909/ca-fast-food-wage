"""Step 3: charts (charts/*.png) from results/.

    ./venv/bin/python charts.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

HERE = Path(__file__).parent
INK, DIM, GRID, BG, BLUE, ORANGE = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926"
plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
    "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
    "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
    "axes.spines.top": False, "axes.spines.right": False,
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 14,
    "axes.titlelocation": "left", "axes.titlepad": 14,
})
PCT = FuncFormatter(lambda v, _: f"{100 * (np.exp(v) - 1):+.0f}%")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(HERE / "charts" / name, dpi=150)
    plt.close(fig)


def mark_law(ax, q):
    for when, label in [("2023Q4", "signed"), ("2024Q2", "$20 in force")]:
        i = q.index(when) - 0.5
        ax.axvline(i, color=DIM, linewidth=1, linestyle=(0, (4, 3)))
        ax.text(i + 0.2, ax.get_ylim()[1], label, color=DIM, fontsize=9, va="top")


def pct_ticks(ax, step):
    """Ticks on round percentages (the data is in logs, so place them at log(1 + p))."""
    lo, hi = ax.get_ylim()
    p = np.arange(np.floor((np.exp(lo) - 1) / step) * step, (np.exp(hi) - 1) + step / 2, step)
    ax.set_yticks(np.log1p(p[p > -1]))
    ax.set_ylim(lo, hi)


def ticks(ax, q):
    idx = [i for i, s in enumerate(q) if s.endswith("Q1")]
    ax.set_xticks(idx, [q[i][:4] for i in idx])


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    ev = pd.read_csv(HERE / "results" / "event_study.csv", index_col=0)
    paths = pd.read_csv(HERE / "results" / "placebo_paths.csv", index_col=0)
    est = json.loads((HERE / "results" / "estimates.json").read_text())
    q = list(ev.index)
    x = np.arange(len(q))

    # 01: event study with the spread of the 50 other states as "treated"
    others = paths.drop(columns="06000")
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.fill_between(x, others.quantile(0.05, axis=1), others.quantile(0.95, axis=1), color="#2a2a2a", label="middle 90% of other states, run the same way")
    ax.plot(x, ev["did_limited"], color=BLUE, linewidth=2.2, marker="o", markersize=4, label="California fast food (limited-service)")
    ax.plot(x, ev["did_full"], color=ORANGE, linewidth=1.8, marker="o", markersize=4, label="California full-service restaurants (not covered)")
    ax.axhline(0, color=DIM, linewidth=1)
    ax.yaxis.set_major_formatter(PCT)
    pct_ticks(ax, 0.05)
    ticks(ax, q)
    mark_law(ax, q)
    ax.legend(frameon=False, loc="lower left", labelcolor=INK, fontsize=9)
    ax.set_title("Employment vs other states, relative to the year before the law (Q4 2022 - Q3 2023)")
    save(fig, "01_event_study.png")

    # 02: where California's estimate falls among all 51 states
    pl = pd.read_csv(HERE / "results" / "placebos.csv", index_col=0, dtype={0: str})
    pl.index = pl.index.astype(str).str.zfill(5)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=False)
    for ax, col, title in [(axes[0], "did", "Fast-food employment, Apr 2024 - Mar 2026"),
                           (axes[1], "ddd", "Fast food minus full-service (triple difference)")]:
        vals = (np.exp(pl[col]) - 1) * 100
        other = vals.drop("06000")
        ax.scatter(other, np.random.default_rng(0).uniform(-0.3, 0.3, len(other)), color=DIM, s=22, label="each other state as if treated")
        ax.scatter([vals["06000"]], [0], color=BLUE, s=90, zorder=3, label="California")
        ax.set_yticks([])
        ax.grid(axis="x", visible=True)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("change vs comparison (%)")
        ax.set_title(title, fontsize=12)
        ax.set_ylim(-1, 1)
    axes[0].legend(frameon=False, loc="upper left", labelcolor=INK, fontsize=9)
    fig.suptitle(f"California's drop is within the normal spread: p = {est['did_p']:.2f} and {est['ddd_p']:.2f}",
                 x=0.01, ha="left", color=INK, fontsize=14)
    save(fig, "02_placebos.png")

    # 03: first stage: did pay go up?
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(x, ev["did_wage"], color=BLUE, linewidth=2.2, marker="o", markersize=4)
    ax.axhline(0, color=DIM, linewidth=1)
    ax.yaxis.set_major_formatter(PCT)
    pct_ticks(ax, 0.02)
    ticks(ax, q)
    mark_law(ax, q)
    ax.set_title("California fast-food average weekly wage vs other states")
    save(fig, "03_wages.png")
    print("charts/01_event_study.png, 02_placebos.png, 03_wages.png")


if __name__ == "__main__":
    main()
