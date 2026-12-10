"""Reproduce Figure 3 (fig:cee_historical_contributions): Historical contributions of energy shocks (2019-2025)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import (
    CHART_LABELS,
    COLORS,
    COUNTRIES,
    DEFAULT_GENERATED_DIR,
    DEFAULT_OUTPUTS_DIR,
    LINESTYLES,
    LINEWIDTHS,
    configure_matplotlib,
    save_figure,
)

YEARS = [2020, 2021, 2022, 2023, 2024, 2025]


def build_fig3(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    plt = configure_matplotlib()
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "charts")

    phic_mat = {}
    gy_mat = {}
    for c in COUNTRIES:
        df_p = pd.read_csv(outputs_dir / c / "tables" / "annual_contributions_E_PHIC.csv", index_col=0)
        df_y = pd.read_csv(outputs_dir / c / "tables" / "annual_contributions_E_GY.csv", index_col=0)
        phic_mat[c] = [float(df_p.loc[y, "Energy"]) for y in YEARS]
        gy_mat[c] = [float(df_y.loc[y, "Energy"]) for y in YEARS]

    fig, axes = plt.subplots(2, 2, figsize=(13.8, 8.2))
    x = np.arange(len(YEARS))
    width = 0.13

    # Panel (a): Grouped bar chart for consumption inflation
    ax = axes[0, 0]
    ax.axhline(0.0, color="#666666", lw=0.9)
    for i, c in enumerate(COUNTRIES):
        ax.bar(x + (i - 2.5) * width, phic_mat[c], width=width, label=CHART_LABELS[c], color=COLORS[c], alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(YEARS)
    ax.set_ylabel("Percentage points (pp)")
    ax.set_title(r"(a) Energy Shock Contribution to Annual Consumption Inflation ($\pi_t^C$)", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel (b): Grouped bar chart for real GDP growth
    ax = axes[0, 1]
    ax.axhline(0.0, color="#666666", lw=0.9)
    for i, c in enumerate(COUNTRIES):
        ax.bar(x + (i - 2.5) * width, gy_mat[c], width=width, label=CHART_LABELS[c], color=COLORS[c], alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(YEARS)
    ax.set_ylabel("Percentage points (pp)")
    ax.set_title(r"(b) Energy Shock Contribution to Annual Real GDP Growth ($g_{Y,t}$)", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel (c): Quarterly YoY consumption inflation induced by energy shocks
    ax = axes[1, 0]
    ax.axhline(0.0, color="#666666", lw=0.9, ls="--")
    periods = []
    for c in COUNTRIES:
        pw = pd.read_csv(outputs_dir / c / "tables" / "paths_without_energy_shocks.csv")
        pw = pw[(pw["period"] >= "2019Q1") & (pw["period"] <= "2025Q4")].copy()
        diff_p = pw["E_PHIC_series"] - pw["E_PHIC_without_energy_shocks"]
        tx = np.arange(len(pw))
        ax.plot(tx, diff_p, label=CHART_LABELS[c], color=COLORS[c], ls=LINESTYLES[c], lw=LINEWIDTHS[c])
        periods = pw["period"].tolist()
    tick_idx = [i for i, p in enumerate(periods) if p.endswith("Q1")]
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([periods[i][:4] for i in tick_idx])
    ax.set_ylabel("Percentage points YoY (pp)")
    ax.set_title("(c) Quarterly YoY Consumption Inflation Induced by Energy Shocks", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (d): Real consumption level relative to no-energy-shock counterfactual
    ax = axes[1, 1]
    ax.axhline(0.0, color="#666666", lw=0.9, ls="--")
    for c in COUNTRIES:
        pw = pd.read_csv(outputs_dir / c / "tables" / "paths_without_energy_shocks.csv")
        pw = pw[(pw["period"] >= "2019Q1") & (pw["period"] <= "2025Q4")].copy()
        diff_c = (pw["E_GC_series"] / pw["E_GC_without_energy_shocks"] - 1.0) * 100.0
        tx = np.arange(len(pw))
        ax.plot(tx, diff_c, label=CHART_LABELS[c], color=COLORS[c], ls=LINESTYLES[c], lw=LINEWIDTHS[c])
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([periods[i][:4] for i in tick_idx])
    ax.set_ylabel("% deviation in real consumption level")
    ax.set_title("(d) Real Consumption Relative to the No-Energy-Shock Path", fontweight="bold")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6, frameon=True, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    pdf_path, png_path = save_figure(fig, dest_dir, "CEE_F3_historical_energy_contributions")
    print(f"Saved {pdf_path.name} & {png_path.name}")
    return pdf_path, png_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "charts")
    args = parser.parse_args()
    build_fig3(args.output_dir.resolve(), args.dest_dir.resolve())
