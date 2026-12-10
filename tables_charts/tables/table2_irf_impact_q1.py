"""Reproduce Table 2 (tab:cee_irf_audit): Impact of a world energy price increase in the first quarter."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COL_HEADERS, COUNTRIES, DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR, fmt_math

OUTCOMES = [
    ("E_PHIEN", "Retail energy inflation"),
    ("E_PHIC", "Consumption deflator inflation"),
    ("E_PHI", "GDP deflator inflation"),
    ("E_GY", "Real GDP growth"),
    ("E_GC", "Real consumption growth"),
    ("E_GI", "Private investment growth"),
    ("E_TBYN", "Trade balance / GDP"),
]


def build_table2(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "tables")
    dest_dir.mkdir(parents=True, exist_ok=True)

    irfs = {c: pd.read_csv(outputs_dir / c / "tables" / "irfs_mode.csv") for c in COUNTRIES}

    csv_rows = []
    tex_lines = [
        r"\begin{table}[hbp]",
        r"\centering",
        r"\begin{threeparttable}",
        r"\caption{Impact of a world energy price increase in the first quarter}",
        r"\label{tab:cee_irf_audit}",
        r"\small",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}Xrrrrrr@{}}",
        r"\toprule",
        "Outcome & " + " & ".join(COL_HEADERS[c] for c in COUNTRIES) + r" \\",
        r"\midrule",
        r"\multicolumn{7}{@{}l}{\emph{A. World energy price increase}} \\",
    ]

    for var, label in OUTCOMES:
        vals = []
        row = {"variable": var, "outcome": label}
        for c in COUNTRIES:
            df = irfs[c]
            v = float(df[(df["shock"] == "E_EPS_PEW") & (df["variable"] == var) & (df["horizon"] == 1)]["value"].iloc[0]) * 100.0
            vals.append(v)
            row[COL_HEADERS[c]] = round(v, 6)
        csv_rows.append(row)
        tex_lines.append(f"{label} & " + " & ".join(fmt_math(v, 3) for v in vals) + r" \\")

    tex_lines.extend([
        r"\bottomrule",
        r"\end{tabularx}",
        r"\begin{tablenotes}[flushleft]",
        r"\footnotesize",
        r"\item \emph{Notes.} Entries are first-quarter deviations from baseline following a positive world energy price innovation of one country-specific standard deviation. Quarterly inflation and growth responses are in percentage points. The trade balance is in percentage points of GDP.",
        r"\end{tablenotes}",
        r"\end{threeparttable}",
        r"\end{table}",
    ])

    tex_path = dest_dir / "table2_irf_impact_q1.tex"
    csv_path = dest_dir / "table2_irf_impact_q1.csv"
    tex_path.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")
    pd.DataFrame(csv_rows).to_csv(csv_path, index=False)
    print(f"Saved {tex_path.name} & {csv_path.name}")
    return tex_path, csv_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "tables")
    args = parser.parse_args()
    build_table2(args.output_dir.resolve(), args.dest_dir.resolve())
