"""Reproduce Figure 4 (fig:policy_counterfactual): Adjustment to a +20% world energy price shock under four Polish policy regimes."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR, configure_matplotlib, save_figure

REGIME_SPECS = [
    ("Strict_Tariff_Freeze", r"Regime A: Strong tariff smoothing ($\gamma_{PEN}=25$)", "#1f77b4", "--", 2.1),
    ("Regulated_Shield_PL", "Regime B: Estimated Polish tariff adjustment", "#ff7f0e", "-.", 2.0),
    ("Liberalized_Market_CZ", "Regime C: Flexible pricing (Czech estimate)", "#d62728", ":", 2.1),
    ("Liberalized_Plus_Targeted_Voucher", r"Regime D: Liberalized Tariff + Targeted $s_{LC}$ Energy Voucher", "#2ca02c", "-", 2.4),
]

def build_fig4(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    plt = configure_matplotlib()
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "charts")

    csv_path = outputs_dir / "paper_figures" / "policy_counterfactual_irfs.csv"
    df = pd.read_csv(csv_path)
    df = df[df["horizon"] <= 20].copy()

    def get_series(r_name: str, var: str) -> tuple[np.ndarray, np.ndarray]:
        s = df[(df["regime"] == r_name) & (df["variable"] == var)].sort_values("horizon")
        return s["horizon"].to_numpy(), s["value"].to_numpy(dtype=float)

    fig, axes = plt.subplots(2, 3, figsize=(14.2, 7.8), sharex=True)
    axes = axes.flatten()

    # Panel (a): Household Retail Energy Price
    ax = axes[0]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in REGIME_SPECS:
        h, v = get_series(r_name, "E_LPEP")
        ax.plot(h, v * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title(r"(a) Household Retail Energy Price ($\mathrm{LPEP}_t$, % dev.)", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (b): Retailers' Net Margin / Tariff Deficit
    ax = axes[1]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in REGIME_SPECS:
        h, v = get_series(r_name, "E_PROFE")
        ax.plot(h, v * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title(r"(b) Retailers' Net Margin / Tariff Deficit ($\mathrm{PROFE}_t$, % GDP)", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (c): Liquidity-Constrained Real Consumption Level
    ax = axes[2]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in REGIME_SPECS:
        h, v = get_series(r_name, "E_GCLC")
        ax.plot(h, np.cumsum(v) * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title(r"(c) Liquidity-Constrained ($LC$) Real Consumption Level (%)", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (d): Aggregate Real Consumption Level
    ax = axes[3]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in REGIME_SPECS:
        h, v = get_series(r_name, "E_GC")
        ax.plot(h, np.cumsum(v) * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title(r"(d) Aggregate Real Consumption Level ($C_t$, %)", fontweight="bold")
    ax.set_xlabel("Quarter")
    ax.grid(True, alpha=0.25)

    # Panel (e): Consumption Deflator Inflation (annualized)
    ax = axes[4]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in REGIME_SPECS:
        h, v = get_series(r_name, "E_PHIC")
        ax.plot(h, v * 400.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title(r"(e) Consumption Deflator Inflation ($\pi_t^C$, pp ann.)", fontweight="bold")
    ax.set_xlabel("Quarter")
    ax.grid(True, alpha=0.25)

    # Panel (f): Household Energy Use per Unit of Real GDP
    ax = axes[5]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in REGIME_SPECS:
        h, v_ecsn = get_series(r_name, "E_ECSN")
        _, v_lpep = get_series(r_name, "E_LPEP")
        _, steady_state = get_series(r_name, "E_ECSN_STEADY_STATE")
        real_ec = (v_ecsn / steady_state.item() - v_lpep) * 100.0
        ax.plot(h, real_ec, label=label, color=col, ls=ls, lw=lw)
    ax.set_title("(f) Household energy use per unit of real GDP (% change)", fontweight="bold")
    ax.set_xlabel("Quarter")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=True, bbox_to_anchor=(0.5, 1.05))
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    pdf_path, png_path = save_figure(fig, dest_dir, "CEE_F4_policy_counterfactual_tariff_vs_transfers")
    print(f"Saved {pdf_path.name} & {png_path.name}")
    return pdf_path, png_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "charts")
    args = parser.parse_args()
    build_fig4(args.output_dir.resolve(), args.dest_dir.resolve())
