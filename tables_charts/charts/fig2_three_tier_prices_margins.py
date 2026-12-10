"""Reproduce Figure 2 (fig:cee_three_tier): Border prices, wholesale costs, household tariffs and retailer margins (2018Q1-2025Q4)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import (
    CHART_LABELS,
    COUNTRIES,
    DEFAULT_GENERATED_DIR,
    DEFAULT_OUTPUTS_DIR,
    configure_matplotlib,
    save_figure,
)

COL_BORDER = "Energy prices relative to the GDP deflator: Import price at the border"
COL_FIRM = "Energy prices relative to the GDP deflator: Price paid by firms"
COL_RETAIL = "Energy prices relative to the GDP deflator: Retail price paid by households"
COL_MARGIN = "Margin of energy retailers: Retail margin"


def build_fig2(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    plt = configure_matplotlib()
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "charts")

    fig, axes = plt.subplots(2, 3, figsize=(14.5, 8.0), sharex=True)
    axes = axes.flatten()

    l1 = l2 = l3 = b1 = None
    for idx, c in enumerate(COUNTRIES):
        ax = axes[idx]
        df = pd.read_csv(outputs_dir / c / "tables" / "energy_block.csv")
        df = df[(df["period"] >= "2018Q1") & (df["period"] <= "2025Q4")].copy()
        pre = df[(df["period"] >= "2018Q1") & (df["period"] <= "2019Q4")]
        for col in [COL_BORDER, COL_FIRM, COL_RETAIL, COL_MARGIN]:
            df[col] = df[col] - pre[col].mean()

        x = np.arange(len(df))
        periods = df["period"].tolist()

        ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
        (l1,) = ax.plot(x, df[COL_BORDER], color="#7f7f7f", lw=1.2, ls=":", label=r"Border import price ($\mathrm{LPEMP}_t$, left)")
        (l2,) = ax.plot(x, df[COL_FIRM], color="#1f77b4", lw=2.0, ls="-", label=r"Firm wholesale cost ($\mathrm{LMCEN}_t$, left)")
        (l3,) = ax.plot(x, df[COL_RETAIL], color="#d62728", lw=2.2, ls="-", label=r"Household retail tariff ($\mathrm{LPEP}_t$, left)")
        ax.set_ylabel("100 × log deviation from 2018–19 mean")

        ax2 = ax.twinx()
        b1 = ax2.bar(x, df[COL_MARGIN], color="#2ca02c", alpha=0.28, width=0.65, label=r"Retailer margin ($\mathrm{PROFE}_t$, % GDP, right)")
        ax2.set_ylabel("Margin (pp of GDP from 2018–19 mean)", color="#1b691b")
        ax2.tick_params(axis="y", labelcolor="#1b691b")
        m_max = max(0.8, float(df[COL_MARGIN].abs().max()) * 1.15)
        ax2.set_ylim(-m_max, m_max)

        est = pd.read_csv(outputs_dir / c / "tables" / "estimates.csv").set_index("name")
        gampen = float(est.loc["GAMPEN", "mode"])
        alphaen = float(est.loc["ALPHAEN", "mode"])
        ax.set_title(f"{CHART_LABELS[c]}\n($\\alpha^{{EN}}={alphaen:.2f},\\; \\gamma_{{PEN}}={gampen:.2f}$)", fontweight="bold")
        ax.grid(True, alpha=0.25)

        tick_idx = [i for i, p in enumerate(periods) if p.endswith("Q1")]
        ax.set_xticks(tick_idx)
        ax.set_xticklabels([periods[i][:4] for i in tick_idx], rotation=0)

    handles = [l1, l2, l3, b1]
    labels = [h.get_label() for h in handles]
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    pdf_path, png_path = save_figure(fig, dest_dir, "CEE_F2_three_tier_prices_and_margins")
    print(f"Saved {pdf_path.name} & {png_path.name}")
    return pdf_path, png_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "charts")
    args = parser.parse_args()
    build_fig2(args.output_dir.resolve(), args.dest_dir.resolve())
