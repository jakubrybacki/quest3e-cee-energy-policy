import argparse
import os
import tempfile
os.environ["MPLCONFIGDIR"] = str(os.path.join(tempfile.gettempdir(), "matplotlib"))

import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "model" / ".runtime" / "python"))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUTPUTS_DIR = ROOT / "outputs"
OUTPUT_FIG_DIR = OUTPUTS_DIR / "paper_figures"

COUNTRIES = ["EU28", "PL", "CZ", "HU", "SK", "RO"]
LABELS = {
    "EU28": "EU-27 Benchmark",
    "PL": "Poland (PL)",
    "CZ": "Czechia (CZ)",
    "HU": "Hungary (HU)",
    "SK": "Slovakia (SK)",
    "RO": "Romania (RO)",
}
COLORS = {
    "EU28": "#111111",
    "PL": "#d62728",
    "CZ": "#1f77b4",
    "HU": "#2ca02c",
    "SK": "#9467bd",
    "RO": "#ff7f0e",
}
LINESTYLES = {
    "EU28": "--",
    "PL": "-",
    "CZ": "-",
    "HU": "-",
    "SK": "-.",
    "RO": ":",
}
LINEWIDTHS = {
    "EU28": 2.3,
    "PL": 2.2,
    "CZ": 1.9,
    "HU": 1.9,
    "SK": 1.9,
    "RO": 2.0,
}

plt.rcParams.update({
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.labelsize": 9.5,
    "legend.fontsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "figure.dpi": 300,
})


def save_both(fig, stem):
    pdf_path = OUTPUT_FIG_DIR / f"{stem}.pdf"
    png_path = OUTPUT_FIG_DIR / f"{stem}.png"
    fig.savefig(pdf_path, bbox_inches="tight")
    fig.savefig(png_path, bbox_inches="tight", dpi=300)
    plt.close(fig)
    print(f"Saved {pdf_path.name} & {png_path.name}")


def build_fig1_irf_comparison():
    """Figure 1: Multi-country IRFs to a 1-SD World Real Energy Price Shock (E_EPS_PEW)."""
    panels = [
        ("E_PHIEN", "(a) Retail HICP Energy Inflation ($\\pi_t^{EN}$, pp q/q)", 100.0),
        ("E_PHIC",  "(b) Consumption Deflator Inflation ($\\pi_t^C$, pp q/q)", 100.0),
        ("E_GY",    "(c) Real GDP Growth ($g_{Y,t}$, pp q/q)", 100.0),
        ("E_GC",    "(d) Real Private Consumption Growth ($g_{C,t}$, pp q/q)", 100.0),
        ("E_INOM",  "(e) Nominal Policy Interest Rate ($i_t$, pp annualized)", 400.0),
        ("E_TBYN",  "(f) Nominal Trade Balance / GDP ($\\mathrm{TBYN}_t$, pp of GDP)", 100.0),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(14.0, 7.8), sharex=True)
    axes = axes.flatten()

    irf_data = {}
    for c in COUNTRIES:
        df = pd.read_csv(OUTPUTS_DIR / c / "tables" / "irfs_mode.csv")
        irf_data[c] = df[df["shock"] == "E_EPS_PEW"]

    for idx, (var, title, scale) in enumerate(panels):
        ax = axes[idx]
        ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
        for c in COUNTRIES:
            sub = irf_data[c]
            s = sub[(sub["variable"] == var) & (sub["horizon"] <= 20)].sort_values("horizon")
            if not s.empty:
                ax.plot(
                    s["horizon"],
                    s["value"] * scale,
                    label=LABELS[c],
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
    save_both(fig, "CEE_F1_energy_irf_comparison")


def build_fig2_three_tier_prices():
    """Figure 2: 2x3 Country Panel of Three-Tier Energy Prices & Retailer Margins (2018Q1-2025Q4)."""
    fig, axes = plt.subplots(2, 3, figsize=(14.5, 8.0), sharex=True)
    axes = axes.flatten()

    col_border = "Energy prices relative to the GDP deflator: Import price at the border"
    col_firm   = "Energy prices relative to the GDP deflator: Price paid by firms"
    col_retail = "Energy prices relative to the GDP deflator: Retail price paid by households"
    col_margin = "Margin of energy retailers: Retail margin"

    for idx, c in enumerate(COUNTRIES):
        ax = axes[idx]
        df = pd.read_csv(OUTPUTS_DIR / c / "tables" / "energy_block.csv")
        df = df[(df["period"] >= "2018Q1") & (df["period"] <= "2025Q4")].copy()
        # Normalize relative prices & margin to 2018Q1-2019Q4 pre-crisis baseline average
        pre = df[(df["period"] >= "2018Q1") & (df["period"] <= "2019Q4")]
        for col in [col_border, col_firm, col_retail, col_margin]:
            df[col] = df[col] - pre[col].mean()

        x = np.arange(len(df))
        periods = df["period"].tolist()

        ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
        l1, = ax.plot(x, df[col_border], color="#7f7f7f", lw=1.2, ls=":", label="Border import price ($\\mathrm{LPEMP}_t$, left)")
        l2, = ax.plot(x, df[col_firm],   color="#1f77b4", lw=2.0, ls="-", label="Firm wholesale cost ($\\mathrm{LMCEN}_t$, left)")
        l3, = ax.plot(x, df[col_retail], color="#d62728", lw=2.2, ls="-", label="Household retail tariff ($\\mathrm{LPEP}_t$, left)")
        ax.set_ylabel("100 × log deviation from 2018–19 mean")

        ax2 = ax.twinx()
        b1 = ax2.bar(x, df[col_margin], color="#2ca02c", alpha=0.28, width=0.65, label="Retailer margin ($\\mathrm{PROFE}_t$, % GDP, right)")
        ax2.set_ylabel("Margin (pp of GDP from 2018–19 mean)", color="#1b691b")
        ax2.tick_params(axis="y", labelcolor="#1b691b")
        m_max = max(0.8, float(df[col_margin].abs().max()) * 1.15)
        ax2.set_ylim(-m_max, m_max)

        est = pd.read_csv(OUTPUTS_DIR / c / "tables" / "estimates.csv").set_index("name")
        gampen = est.loc["GAMPEN", "mode"]
        alphaen = est.loc["ALPHAEN", "mode"]
        ax.set_title(f"{LABELS[c]}\n($\\alpha^{{EN}}={alphaen:.2f},\\; \\gamma_{{PEN}}={gampen:.2f}$)", fontweight="bold")
        ax.grid(True, alpha=0.25)

        tick_idx = [i for i, p in enumerate(periods) if p.endswith("Q1")]
        ax.set_xticks(tick_idx)
        ax.set_xticklabels([periods[i][:4] for i in tick_idx], rotation=0)

    handles = [l1, l2, l3, b1]
    labels = [h.get_label() for h in handles]
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    save_both(fig, "CEE_F2_three_tier_prices_and_margins")


def build_fig3_historical_contributions():
    """Figure 3: Annual Energy Shock Contributions (2020-2025) to Consumption Inflation & Real GDP Growth."""
    years = [2020, 2021, 2022, 2023, 2024, 2025]
    phic_mat = {}
    gy_mat = {}

    for c in COUNTRIES:
        df_p = pd.read_csv(OUTPUTS_DIR / c / "tables" / "annual_contributions_E_PHIC.csv", index_col=0)
        df_y = pd.read_csv(OUTPUTS_DIR / c / "tables" / "annual_contributions_E_GY.csv", index_col=0)
        phic_mat[c] = [df_p.loc[y, "Energy"] for y in years]
        gy_mat[c]   = [df_y.loc[y, "Energy"] for y in years]

    fig, axes = plt.subplots(2, 2, figsize=(13.8, 8.2))

    # Panel (a): Grouped Bar Chart for Consumption Inflation (E_PHIC)
    ax = axes[0, 0]
    x = np.arange(len(years))
    width = 0.13
    ax.axhline(0.0, color="#666666", lw=0.9)
    for i, c in enumerate(COUNTRIES):
        offset = (i - 2.5) * width
        ax.bar(x + offset, phic_mat[c], width=width, label=LABELS[c], color=COLORS[c], alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.set_ylabel("Percentage points (pp)")
    ax.set_title("(a) Energy Shock Contribution to Annual Consumption Inflation ($\\pi_t^C$)", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel (b): Grouped Bar Chart for Real GDP Growth (E_GY)
    ax = axes[0, 1]
    ax.axhline(0.0, color="#666666", lw=0.9)
    for i, c in enumerate(COUNTRIES):
        offset = (i - 2.5) * width
        ax.bar(x + offset, gy_mat[c], width=width, label=LABELS[c], color=COLORS[c], alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.set_ylabel("Percentage points (pp)")
    ax.set_title("(b) Energy Shock Contribution to Annual Real GDP Growth ($g_{Y,t}$)", fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel (c): Counterfactual Consumption Inflation Impact (Actual minus No-Energy Counterfactual, 2019Q1-2025Q4)
    ax = axes[1, 0]
    ax.axhline(0.0, color="#666666", lw=0.9, ls="--")
    for c in COUNTRIES:
        pw = pd.read_csv(OUTPUTS_DIR / c / "tables" / "paths_without_energy_shocks.csv")
        pw = pw[(pw["period"] >= "2019Q1") & (pw["period"] <= "2025Q4")].copy()
        diff_p = pw["E_PHIC_series"] - pw["E_PHIC_without_energy_shocks"]
        tx = np.arange(len(pw))
        ax.plot(tx, diff_p, label=LABELS[c], color=COLORS[c], ls=LINESTYLES[c], lw=LINEWIDTHS[c])
        periods = pw["period"].tolist()
    tick_idx = [i for i, p in enumerate(periods) if p.endswith("Q1")]
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([periods[i][:4] for i in tick_idx])
    ax.set_ylabel("Percentage points YoY (pp)")
    ax.set_title("(c) Quarterly YoY Consumption Inflation Induced by Energy Shocks", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (d): Counterfactual Real Private Consumption Level Loss (Actual vs No-Energy %, 2019Q1-2025Q4)
    ax = axes[1, 1]
    ax.axhline(0.0, color="#666666", lw=0.9, ls="--")
    for c in COUNTRIES:
        pw = pd.read_csv(OUTPUTS_DIR / c / "tables" / "paths_without_energy_shocks.csv")
        pw = pw[(pw["period"] >= "2019Q1") & (pw["period"] <= "2025Q4")].copy()
        diff_c = (pw["E_GC_series"] / pw["E_GC_without_energy_shocks"] - 1.0) * 100.0
        tx = np.arange(len(pw))
        ax.plot(tx, diff_c, label=LABELS[c], color=COLORS[c], ls=LINESTYLES[c], lw=LINEWIDTHS[c])
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([periods[i][:4] for i in tick_idx])
    ax.set_ylabel("% deviation in real consumption level")
    ax.set_title("(d) Real Consumption Relative to the No-Energy-Shock Path", fontweight="bold")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6, frameon=True, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    save_both(fig, "CEE_F3_historical_energy_contributions")


def build_fig4_policy_counterfactual():
    """Figure 4: Policy Counterfactual Simulation (Tariff Freeze vs. Liberalized Market vs. Targeted Vouchers)."""
    csv_path = OUTPUT_FIG_DIR / "policy_counterfactual_irfs.csv"
    if not csv_path.exists():
        print(f"Skipping Figure 4: {csv_path} not found yet.")
        return

    df = pd.read_csv(csv_path)
    df = df[df["horizon"] <= 20].copy()

    pl_est = pd.read_csv(OUTPUTS_DIR / "PL" / "tables" / "estimates.csv").set_index("name")
    cz_est = pd.read_csv(OUTPUTS_DIR / "CZ" / "tables" / "estimates.csv").set_index("name")
    g_pl = float(pl_est.loc["GAMPEN", "mode"])
    g_cz = float(cz_est.loc["GAMPEN", "mode"])

    regime_specs = [
        ("Strict_Tariff_Freeze",              "Regime A: Strong tariff smoothing ($\\gamma_{PEN}=25$)",                  "#1f77b4", "--", 2.1),
        ("Regulated_Shield_PL",               f"Regime B: Regulated Tariff Shield (PL Mode, $\\gamma_{{PEN}}={g_pl:.2f}$)", "#ff7f0e", "-.", 2.0),
        ("Liberalized_Market_CZ",             f"Regime C: Liberalized Tariff, No Support ($\\gamma_{{PEN}}={g_cz:.2f}$)",  "#d62728", ":",  2.1),
        ("Liberalized_Plus_Targeted_Voucher", "Regime D: Liberalized Tariff + Targeted $s_{LC}$ Energy Voucher",          "#2ca02c", "-",  2.4),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(14.2, 7.8), sharex=True)
    axes = axes.flatten()

    def get_series(r_name, var):
        s = df[(df["regime"] == r_name) & (df["variable"] == var)].sort_values("horizon")
        return s["horizon"].to_numpy(), s["value"].to_numpy()

    # Panel (a): Relative Retail Energy Price Paid by Households (E_LPEP, %)
    ax = axes[0]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in regime_specs:
        h, v = get_series(r_name, "E_LPEP")
        ax.plot(h, v * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title("(a) Household Retail Energy Price ($\\mathrm{LPEP}_t$, % dev.)", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (b): Energy Retailers' Net Margin / Quasi-Fiscal Deficit (E_PROFE, % of GDP)
    ax = axes[1]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in regime_specs:
        h, v = get_series(r_name, "E_PROFE")
        ax.plot(h, v * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title("(b) Retailers' Net Margin / Tariff Deficit ($\\mathrm{PROFE}_t$, % GDP)", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (c): Liquidity-Constrained (Energy-Poor) Households' Real Consumption Level (cum E_GCLC, %)
    ax = axes[2]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in regime_specs:
        h, v = get_series(r_name, "E_GCLC")
        ax.plot(h, np.cumsum(v) * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title("(c) Liquidity-Constrained ($LC$) Real Consumption Level (%)", fontweight="bold")
    ax.grid(True, alpha=0.25)

    # Panel (d): Aggregate Real Private Consumption Level (cum E_GC, %)
    ax = axes[3]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in regime_specs:
        h, v = get_series(r_name, "E_GC")
        ax.plot(h, np.cumsum(v) * 100.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title("(d) Aggregate Real Consumption Level ($C_t$, %)", fontweight="bold")
    ax.set_xlabel("Quarters after +20% energy shock")
    ax.grid(True, alpha=0.25)

    # Panel (e): Consumption Deflator Inflation (E_PHIC, pp annualized)
    ax = axes[4]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    for r_name, label, col, ls, lw in regime_specs:
        h, v = get_series(r_name, "E_PHIC")
        ax.plot(h, v * 400.0, label=label, color=col, ls=ls, lw=lw)
    ax.set_title("(e) Consumption Deflator Inflation ($\\pi_t^C$, pp ann.)", fontweight="bold")
    ax.set_xlabel("Quarters after +20% energy shock")
    ax.grid(True, alpha=0.25)

    # Panel (f): Real Household Energy Volume (E_ECSN/ECSN0 - E_LPEP, % change in physical energy consumption)
    ax = axes[5]
    ax.axhline(0.0, color="#888888", lw=0.8, ls="--")
    pl_ss = pd.read_csv(OUTPUTS_DIR / "PL" / "tables" / "steady_state.csv").set_index("variable")["value"]
    ecsn0 = float(pl_ss["E_ECSN"])  # PL steady-state ECSN0
    for r_name, label, col, ls, lw in regime_specs:
        h, v_ecsn = get_series(r_name, "E_ECSN")
        _, v_lpep = get_series(r_name, "E_LPEP")
        real_ec = (v_ecsn / ecsn0 - v_lpep) * 100.0
        ax.plot(h, real_ec, label=label, color=col, ls=ls, lw=lw)
    ax.set_title("(f) Household energy use per unit of real GDP (% change)", fontweight="bold")
    ax.set_xlabel("Quarters after +20% energy shock")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=True, bbox_to_anchor=(0.5, 1.05))
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save_both(fig, "CEE_F4_policy_counterfactual_tariff_vs_transfers")

    # Print summary metrics for Table 5 in the paper
    print("\n=== POLICY COUNTERFACTUAL SUMMARY METRICS (FOR TABLE 5) ===")
    summary_rows = []
    for r_name, label, _, _, _ in regime_specs:
        _, lpep  = get_series(r_name, "E_LPEP")
        _, profe = get_series(r_name, "E_PROFE")
        _, gclc  = get_series(r_name, "E_GCLC")
        _, gc    = get_series(r_name, "E_GC")
        _, gy    = get_series(r_name, "E_GY")
        _, phic  = get_series(r_name, "E_PHIC")
        _, ecsn  = get_series(r_name, "E_ECSN")
        real_ec  = (ecsn / ecsn0 - lpep) * 100.0
        summary_rows.append({
            "Regime": r_name,
            "Retail_Price_Q1_%": lpep[0] * 100.0,
            "Retail_Margin_Q1_%GDP": profe[0] * 100.0,
            "Cum_Margin_4Q_%GDP": np.sum(profe[:4]) * 100.0,
            "LC_Cons_Q1_%": gclc[0] * 100.0,
            "LC_Cons_Min_4Q_%": np.min(np.cumsum(gclc[:4])) * 100.0,
            "Agg_Cons_Q4_%": np.sum(gc[:4]) * 100.0,
            "Real_GDP_Q4_%": np.sum(gy[:4]) * 100.0,
            "Inflation_Q1_ann_pp": phic[0] * 400.0,
            "Inflation_Y2_ann_pp": np.mean(phic[4:8]) * 400.0,
            "Physical_Energy_Use_Q1_%": real_ec[0],
        })
    sum_df = pd.DataFrame(summary_rows).set_index("Regime")
    sum_df.to_csv(OUTPUT_FIG_DIR / "policy_counterfactual_summary.csv", float_format="%.4f")
    print(sum_df.round(3).to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUTPUTS_DIR)
    OUTPUTS_DIR = parser.parse_args().output_dir.resolve()
    OUTPUT_FIG_DIR = OUTPUTS_DIR / "paper_figures"
    OUTPUT_FIG_DIR.mkdir(parents=True, exist_ok=True)
    build_fig1_irf_comparison()
    build_fig2_three_tier_prices()
    build_fig3_historical_contributions()
    build_fig4_policy_counterfactual()
