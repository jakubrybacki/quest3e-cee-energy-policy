"""Reproduce Table 4 (tab:cee_energy_contributions): Historical energy shock contributions, 2020-2025."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COUNTRIES, DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR, ROW_LABELS, fmt_math

YEARS = [2020, 2021, 2022, 2023, 2024, 2025]


def build_table4(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "tables")
    dest_dir.mkdir(parents=True, exist_ok=True)

    csv_rows = []
    tex_lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\begin{threeparttable}",
        r"\caption{Contributions of energy shocks to consumption deflator inflation and real GDP growth, 2020--2025}",
        r"\label{tab:cee_energy_contributions}",
        r"\small",
        r"\begin{tabular}{lcccccc}",
        r"\toprule",
        r"\textbf{Economy} & " + " & ".join(f"\\textbf{{{y}}}" for y in YEARS) + r" \\",
        r"\midrule",
    ]

    panels = [
        (
            "Panel A: Energy Shock Contribution to Annual Consumption Inflation (pp, Q4 on Q4)",
            "annual_contributions_E_PHIC.csv",
            "max",
        ),
        (
            "Panel B: Energy Shock Contribution to Annual Real GDP Growth (pp, Q4 on Q4)",
            "annual_contributions_E_GY.csv",
            "min",
        ),
    ]

    for p_idx, (title, fname, highlight) in enumerate(panels):
        if p_idx > 0:
            tex_lines.append(r"\midrule")
        tex_lines.append(rf"\multicolumn{{7}}{{l}}{{\emph{{{title}}}}} \\")
        for c in COUNTRIES:
            df = pd.read_csv(outputs_dir / c / "tables" / fname, index_col=0)
            vals = [float(df.loc[y, "Energy"]) for y in YEARS]
            target_idx = vals.index(max(vals)) if highlight == "max" else vals.index(min(vals))
            cells = [fmt_math(v, 2, signed=True, bold=(i == target_idx)) for i, v in enumerate(vals)]
            tex_lines.append(f"\\textbf{{{ROW_LABELS[c]}}} & " + " & ".join(cells) + r" \\")
            row = {"panel": title, "economy": ROW_LABELS[c]}
            for y, v in zip(YEARS, vals):
                row[str(y)] = round(v, 6)
            csv_rows.append(row)

    tex_lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
        r"\begin{tablenotes}[flushleft]",
        r"\footnotesize",
        r"\item \emph{Notes.} Entries sum the four quarterly contributions of the world energy price and retail pricing wedge shocks within each calendar year, in percentage points (Q4 on Q4). Bold marks the largest inflation contribution in panel A and the most negative growth contribution in panel B for each economy.",
        r"\end{tablenotes}",
        r"\end{threeparttable}",
        r"\end{table}",
    ])

    tex_path = dest_dir / "table4_energy_contributions.tex"
    csv_path = dest_dir / "table4_energy_contributions.csv"
    tex_path.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")
    pd.DataFrame(csv_rows).to_csv(csv_path, index=False)
    print(f"Saved {tex_path.name} & {csv_path.name}")
    return tex_path, csv_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "tables")
    args = parser.parse_args()
    build_table4(args.output_dir.resolve(), args.dest_dir.resolve())
