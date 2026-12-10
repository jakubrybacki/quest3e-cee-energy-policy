"""Reproduce Table 5 (tab:policy_counterfactual): Household and retailer responses under Polish policy regimes."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR, fmt_math

REGIMES = [
    ("Strict_Tariff_Freeze", "A"),
    ("Regulated_Shield_PL", "B"),
    ("Liberalized_Market_CZ", "C"),
    ("Liberalized_Plus_Targeted_Voucher", "D"),
]

def build_table5(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "tables")
    dest_dir.mkdir(parents=True, exist_ok=True)

    irf_path = outputs_dir / "paper_figures" / "policy_counterfactual_irfs.csv"
    df = pd.read_csv(irf_path)
    estimates = pd.read_csv(outputs_dir / "PL/tables/estimates.csv").set_index("name")
    slc = float(estimates.loc["SLC", "mode"])

    def get_series(regime: str, var: str) -> np.ndarray:
        s = df[(df["regime"] == regime) & (df["variable"] == var)].sort_values("horizon")
        if s["horizon"].tolist() != list(range(1, 41)) or not np.isfinite(s["value"]).all():
            raise ValueError(f"Incomplete IRF: {regime}, {var}")
        return s["value"].to_numpy(dtype=float)

    metrics_by_regime: dict[str, dict[str, float]] = {}
    extra_regimes = [(f"Gamma_{gamma}", str(gamma)) for gamma in (2, 5, 10)]
    extra_regimes += [(f"Sigma_{scale}_{col}", f"{scale} {col}")
                      for scale in ("Half", "Double") for _, col in REGIMES]
    for r_name, col in REGIMES + [("Polish_Low", "Low"), ("Polish_High", "High")] + extra_regimes:
        lpep = get_series(r_name, "E_LPEP")
        profe = get_series(r_name, "E_PROFE")
        gclc = get_series(r_name, "E_GCLC")
        gc = get_series(r_name, "E_GC")
        gy = get_series(r_name, "E_GY")
        phic = get_series(r_name, "E_PHIC")
        ecsn = get_series(r_name, "E_ECSN")
        ecsn0 = df.loc[(df.regime == r_name) & (df.variable == "E_ECSN_STEADY_STATE"), "value"].item()
        real_ec = (ecsn / ecsn0 - lpep) * 100.0
        lc = 100 * np.cumsum(gclc)
        consumption = 100 * np.cumsum(gc)
        energy_use = real_ec + 100 * np.cumsum(gy)
        debt = 100 * get_series(r_name, "E_BGYN")
        metrics_by_regime[col] = {
            "Retail energy tariff, Q1 (\\%)": float(lpep[0] * 100.0),
            "Household energy use per unit of real GDP, Q1 (\\%)": float(real_ec[0]),
            "Real consumption of LC households, Q1 (\\%)": float(gclc[0] * 100.0),
            "Real consumption of LC households, trough in Q1--Q4 (\\%)": float(np.min(np.cumsum(gclc[:4])) * 100.0),
            "Aggregate real private consumption, Q4 (\\%)": float(np.sum(gc[:4]) * 100.0),
            "Real GDP, Q4 (\\%)": float(np.sum(gy[:4]) * 100.0),
            "Consumption deflator inflation, Q1 (pp)": float(phic[0] * 400.0),
            "Consumption deflator inflation, Q5--Q8 average (pp)": float(np.mean(phic[4:8]) * 400.0),
            "Retailer margin, sum over Q1--Q4 (pp of annual GDP)": float(np.sum(profe[:4]) * 25.0),
            r"LC consumption, trough in Q1--Q40 (\%)": lc.min(),
            "Quarter of LC consumption trough": int(lc.argmin() + 1),
            r"LC consumption, Q1--Q20 mean (\%)": lc[:20].mean(),
            r"Aggregate consumption, Q1--Q20 mean (\%)": consumption[:20].mean(),
            r"Household energy use, Q1 (\%)": energy_use[0],
            r"Household energy use, Q1--Q20 mean (\%)": energy_use[:20].mean(),
            r"Energy use per unit of GDP, Q1--Q20 mean (\%)": real_ec[:20].mean(),
            r"Consumption price level, Q20 (\%)": 100 * phic[:20].sum(),
            "Retailer margin, sum over Q1--Q8 (pp of annual GDP)": 25 * profe[:8].sum(),
            "Retailer margin, sum over Q1--Q40 (pp of annual GDP)": 25 * profe.sum(),
            r"Voucher outlays, Q1--Q40 (\% of annual GDP)": 25 * slc * get_series(r_name, "E_ZTRLC").sum(),
            "Public debt, Q40 (pp of annual GDP)": debt[-1] / 4.0,
        }

    row_order = list(next(iter(metrics_by_regime.values())).keys())
    cols = [col for _, col in REGIMES]

    csv_rows = []
    tex_lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\begin{threeparttable}",
        r"\caption{Household and retailer responses to alternative tariff and transfer policies in Poland}",
        r"\label{tab:policy_counterfactual}",
        r"\small",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}Xrrrr@{}}",
        r"\toprule",
        "Outcome and horizon & " + " & ".join(cols) + r" \\",
        r"\midrule",
    ]

    for label in row_order:
        vals = [metrics_by_regime[c][label] for c in cols]
        cells = [str(int(v)) for v in vals] if label.startswith("Quarter of") else [fmt_math(v, 2, signed=True) for v in vals]
        tex_lines.append(f"{label} & " + " & ".join(cells) + r" \\")
        row = {"outcome_and_horizon": label.replace(r"\%", "%").replace("--", "-")}
        for c, v in zip(cols, vals):
            row[c] = round(v, 6)
        csv_rows.append(row)

    tex_lines.extend([
        r"\bottomrule",
        r"\end{tabularx}",
        r"\begin{tablenotes}[flushleft]",
        r"\footnotesize",
        r"\item \emph{Notes.} A imposes strong tariff smoothing ($\gamma_{PEN}=25$), B uses the Polish estimate and C uses the Czech estimate of $\gamma_{PEN}$ (Table~\ref{tab:table1_posterior_modes}). D adds a voucher under C, set at $0.1125\%$ of annual GDP per capita per liquidity-constrained household on impact. All responses are deviations from baseline following a world energy price innovation of $+0.20$ log points. Q1 is the impact quarter. Inflation rates are annualized. Consumption, household energy use and prices are level deviations. Retailer margins and voucher outlays are undiscounted sums relative to annual GDP. Debt is an end-of-quarter stock deviation relative to annual GDP.",
        r"\end{tablenotes}",
        r"\end{threeparttable}",
        r"\end{table}",
    ])

    tex_path = dest_dir / "table5_policy_counterfactual.tex"
    csv_path = dest_dir / "table5_policy_counterfactual.csv"
    tex_path.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")
    pd.DataFrame(csv_rows).to_csv(csv_path, index=False)
    from tables.data_appendix import write_table
    sensitivity = pd.DataFrame({c: metrics_by_regime[c] for c in ("Low", "B", "High")})
    estimates = pd.read_csv(outputs_dir / "PL/tables/estimates.csv").set_index("name")
    mode, se = estimates.loc["GAMPEN", ["mode", "std_at_mode"]]
    gamma = [mode - 2 * se, mode, mode + 2 * se]
    write_table(dest_dir, "policy_sensitivity", "Polish reference regime under alternative tariff adjustment costs",
                r"@{}>{\raggedright\arraybackslash}p{7cm}rrr@{}",
                ["Outcome and horizon", *(f"${v:.4f}$" for v in gamma)],
                [(label.replace(r"\%", "%"), *(str(int(v)) if label.startswith("Quarter of") else f"{v:+.4f}" for v in values))
                 for label, values in sensitivity.iterrows()])
    metrics = pd.DataFrame(metrics_by_regime)
    tariff_rows = [row_order[i] for i in (0, 1, 8, 13)]
    write_table(dest_dir, "policy_tariff_grid", "Intermediate levels of tariff smoothing",
                r"@{}>{\raggedright\arraybackslash}p{6cm}rrrrrr@{}",
                ["Outcome and horizon", "C", "B", "2", "5", "10", "A"],
                [(label.replace(r"\%", "%"), *(f"{v:+.3f}" for v in values)) for label, values in
                 metrics.loc[tariff_rows, ["C", "B", "2", "5", "10", "A"]].iterrows()])
    energy_rows = [row_order[i] for i in (1, 13, 14, 15)]
    sigma = float(pd.read_csv(outputs_dir / "PL/smooth/export/parameters.csv")
                  .set_index("parameter").loc["SIGEN", "value"])
    elasticity_rows = []
    for prefix, value in (("Half ", sigma / 2), ("", sigma), ("Double ", sigma * 2)):
        for label, values in metrics.loc[energy_rows, [prefix + col for col in cols]].iterrows():
            elasticity_rows.append((f"{value:.2f}", label.replace(r"\%", "%"), *(f"{v:+.3f}" for v in values)))
    write_table(dest_dir, "policy_elasticity", "Household energy use under alternative substitution elasticities",
                r"@{}l>{\raggedright\arraybackslash}p{6cm}rrrr@{}",
                [r"$\sigma_{EN}$", "Outcome and horizon", *cols], elasticity_rows)
    print(f"Saved {tex_path.name} & {csv_path.name}")
    return tex_path, csv_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "tables")
    args = parser.parse_args()
    build_table5(args.output_dir.resolve(), args.dest_dir.resolve())
