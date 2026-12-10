"""Reproduce Table 3 (tab:cee_irf_audit_q8): Cumulative effects of a world energy price increase over eight quarters."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COL_HEADERS, COUNTRIES, DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR, fmt_math

PANEL_A_OUTCOMES = [
    ("E_PHIEN", "Retail energy price"),
    ("E_PHIC", "Consumption deflator"),
    ("E_PHI", "GDP deflator"),
    ("E_GY", "Real GDP"),
    ("E_GC", "Real private consumption"),
    ("E_GI", "Real private investment"),
    ("E_TBYN", "Trade balance / GDP (sum)"),
]

PANEL_B_OUTCOMES = [
    ("E_GY", "Real GDP"),
    ("E_GC", "Real private consumption"),
    ("E_GI", "Real private investment"),
]


def build_table3(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "tables")
    dest_dir.mkdir(parents=True, exist_ok=True)

    irfs = {c: pd.read_csv(outputs_dir / c / "tables" / "irfs_mode.csv") for c in COUNTRIES}

    csv_rows = []
    tex_lines = [
        r"\begin{table}[hbp]",
        r"\centering",
        r"\begin{threeparttable}",
        r"\caption{Cumulative effects of a world energy price increase over eight quarters}",
        r"\label{tab:cee_irf_audit_q8}",
        r"\small",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}Xrrrrrr@{}}",
        r"\toprule",
        "Outcome & " + " & ".join(COL_HEADERS[c] for c in COUNTRIES) + r" \\",
        r"\midrule",
        r"\multicolumn{7}{@{}l}{\emph{A. World energy price increase}} \\",
    ]

    for var, label in PANEL_A_OUTCOMES:
        vals = []
        row = {"panel": "A_world_energy_price", "variable": var, "outcome": label}
        for c in COUNTRIES:
            df = irfs[c]
            v = float(df[(df["shock"] == "E_EPS_PEW") & (df["variable"] == var) & (df["horizon"] <= 8)]["value"].sum()) * 100.0
            vals.append(v)
            row[COL_HEADERS[c]] = round(v, 6)
        csv_rows.append(row)
        tex_lines.append(f"{label} & " + " & ".join(fmt_math(v, 3) for v in vals) + r" \\")

    tex_lines.append(r"\midrule")
    tex_lines.append(r"\multicolumn{7}{@{}l}{\emph{B. Absolute energy response relative to the monetary benchmark}} \\")

    for var, label in PANEL_B_OUTCOMES:
        vals = []
        row = {"panel": "B_monetary_multiple", "variable": var, "outcome": label}
        for c in COUNTRIES:
            df = irfs[c]
            e_sum = float(df[(df["shock"] == "E_EPS_PEW") & (df["variable"] == var) & (df["horizon"] <= 8)]["value"].sum())
            if c == "SK":  # No domestic monetary innovation under the currency-union closure.
                vals.append(float("nan"))
                row[COL_HEADERS[c]] = None
                continue
            m_sum = float(df[(df["shock"] == "E_EPS_M") & (df["variable"] == var) & (df["horizon"] <= 8)]["value"].sum())
            ratio = abs(e_sum / m_sum)
            vals.append(ratio)
            row[COL_HEADERS[c]] = round(ratio, 6)
        csv_rows.append(row)
        tex_lines.append(f"{label} & " + " & ".join(fmt_math(v, 2) if pd.notna(v) else "---" for v in vals) + r" \\")

    tex_lines.extend([
        r"\bottomrule",
        r"\end{tabularx}",
        r"\begin{tablenotes}[flushleft]",
        r"\footnotesize",
        r"\item \emph{Notes.} Panel A sums quarterly responses over quarters 1--8. Cumulated log growth and inflation, multiplied by 100, give approximate percentage deviations of levels from baseline at the end of year two. Dividing the trade balance sum by eight gives the average quarterly deviation in percentage points of GDP. Panel B divides the absolute level response to the energy shock by the absolute response to monetary tightening, using unrounded responses. Slovakia has no domestic monetary shock. Each innovation equals one model standard deviation in the respective economy.",
        r"\end{tablenotes}",
        r"\end{threeparttable}",
        r"\end{table}",
    ])

    tex_path = dest_dir / "table3_irf_cumulative_q8.tex"
    csv_path = dest_dir / "table3_irf_cumulative_q8.csv"
    tex_path.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")
    pd.DataFrame(csv_rows).to_csv(csv_path, index=False)
    print(f"Saved {tex_path.name} & {csv_path.name}")
    return tex_path, csv_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "tables")
    args = parser.parse_args()
    build_table3(args.output_dir.resolve(), args.dest_dir.resolve())
