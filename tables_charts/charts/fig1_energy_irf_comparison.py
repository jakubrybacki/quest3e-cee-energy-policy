"""Reproduce Figure 1 (fig:cee_irf_comparison): Multi-country IRFs to a 1-SD world real energy price shock."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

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

PANELS = [
    ("E_PHIEN", r"(a) Retail HICP Energy Inflation ($\pi_t^{EN}$, pp q/q)", 100.0),
    ("E_PHIC", r"(b) Consumption Deflator Inflation ($\pi_t^C$, pp q/q)", 100.0),
    ("E_GY", r"(c) Real GDP Growth ($g_{Y,t}$, pp q/q)", 100.0),
    ("E_GC", r"(d) Real Private Consumption Growth ($g_{C,t}$, pp q/q)", 100.0),
    ("E_INOM", r"(e) Nominal Policy Interest Rate ($i_t$, pp annualized)", 400.0),
    ("E_TBYN", r"(f) Nominal Trade Balance / GDP ($\mathrm{TBYN}_t$, pp of GDP)", 100.0),
]


def build_fig1(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    plt = configure_matplotlib()
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "charts")

    fig, axes = plt.subplots(2, 3, figsize=(14.0, 7.8), sharex=True)
    axes = axes.flatten()

    irf_data = {}
    for c in COUNTRIES:
        df = pd.read_csv(outputs_dir / c / "tables" / "irfs_mode.csv")
        irf_data[c] = df[df["shock"] == "E_EPS_PEW"]

    for idx, (var, title, scale) in enumerate(PANELS):
        ax = axes[idx]
        ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
        for c in COUNTRIES:
            sub = irf_data[c]
            s = sub[(sub["variable"] == var) & (sub["horizon"] <= 20)].sort_values("horizon")
            if not s.empty:
                ax.plot(
                    s["horizon"],
                    s["value"] * scale,
                    label=CHART_LABELS[c],
                    color=COLORS[c],
                    ls=LINESTYLES[c],
                    lw=LINEWIDTHS[c],
                )
        ax.set_title(title, fontweight="bold")
        ax.grid(True, alpha=0.25)
        if idx >= 3:
            ax.set_xlabel("Quarters after shock")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6, frameon=True, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    pdf_path, png_path = save_figure(fig, dest_dir, "CEE_F1_energy_irf_comparison")
    print(f"Saved {pdf_path.name} & {png_path.name}")
    return pdf_path, png_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "charts")
    args = parser.parse_args()
    build_fig1(args.output_dir.resolve(), args.dest_dir.resolve())
