"""Reproduce Table A.1 (tab:cee_structural_calibration): Steady-state calibration targets and parameters."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COL_HEADERS, COUNTRIES, DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR

PANELS = [
    (
        "Panel A: Energy Sector Shares and Trade Exposure",
        [
            ("cal", "EMSN0", r"$\text{EMSN}_0$", "Steady-state net energy imports / GDP"),
            ("cal", "SCE", r"$s_C^E$", "Household energy share in consumption"),
            ("ss", "E_ECSN", r"$\overline{X}^{E,C}$", "Steady-state household energy / GDP"),
            ("ss", "E_EPSN", r"$\overline{X}^{E,P}$", r"Steady-state firm energy input / GDP$^*$"),
            ("cal", "WEMO", r"$\omega_M^E$", "Energy share in total imports deflator"),
            ("cal", "WEXO", r"$\omega_X^E$", "Energy share in total exports deflator"),
            ("cal", "DGPEN", r"$\delta_{\pi,EN}$", "Secular HICP energy inflation drift (quarterly)"),
        ],
    ),
    (
        "Panel B: Macroeconomic, Production, and Fiscal Ratios",
        [
            ("cal", "ALPHAE", r"$\alpha_L$", "Labor elasticity in value-added production"),
            ("cal", "DELTAE", r"$\delta$", "Quarterly private capital depreciation rate"),
            ("cal", "BGTAR", r"$\overline{B/Y}$", "Target public debt to quarterly GDP ratio"),
            ("cal", "GSN", r"$\overline{G}$", r"Steady-state gov.\ consumption / GDP"),
            ("cal", "TP", r"$t_p$", "Effective corporate profit tax rate"),
            ("cal", "TVAT", r"$t_v$", "Effective consumption tax (VAT) rate"),
            ("cal", "TW0", r"$t_{w,0}$", "Steady-state labor income tax rate"),
            ("cal", "SSC", r"$ssc$", "Social security contribution rate"),
        ],
    ),
]


def _fmt_cal(v: float) -> str:
    return f"${v:.4f}$" if v < 0 else f"{v:.4f}"


def build_tableA1(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None) -> tuple[Path, Path]:
    dest_dir = dest_dir or (DEFAULT_GENERATED_DIR / "tables")
    dest_dir.mkdir(parents=True, exist_ok=True)

    cals = {c: pd.read_csv(outputs_dir / c / "tables" / "calibration.csv", index_col=0)["value"] for c in COUNTRIES}
    ss = {c: pd.read_csv(outputs_dir / c / "tables" / "steady_state.csv", index_col=0)["value"] for c in COUNTRIES}

    csv_rows = []
    tex_lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\begin{threeparttable}",
        r"\caption{Steady-state calibration targets and parameters for the EU-27 and CEE-5}",
        r"\label{tab:cee_structural_calibration}",
        r"\small",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabularx}{\linewidth}{@{}l>{\raggedright\arraybackslash}Xcccccc@{}}",
        r"\toprule",
        r"\textbf{Symbol} & \textbf{Structural Target / Parameter} & "
        + " & ".join(f"\\textbf{{{COL_HEADERS[c]}}}" for c in COUNTRIES)
        + r" \\",
        r"\midrule",
    ]

    for p_idx, (panel_title, items) in enumerate(PANELS):
        if p_idx > 0:
            tex_lines.append(r"\midrule")
        tex_lines.append(rf"\multicolumn{{8}}{{l}}{{\emph{{{panel_title}}}}} \\")
        for src, key, sym, desc in items:
            source_map = cals if src == "cal" else ss
            vals = [float(source_map[c].loc[key]) for c in COUNTRIES]
            tex_lines.append(f"{sym} & {desc} & " + " & ".join(_fmt_cal(v) for v in vals) + r" \\")
            row = {"panel": panel_title, "source": src, "key": key, "description": desc}
            for c, v in zip(COUNTRIES, vals):
                row[COL_HEADERS[c]] = round(v, 6)
            csv_rows.append(row)

    tex_lines.extend([
        r"\bottomrule",
        r"\end{tabularx}",
        r"\begin{tablenotes}[flushleft]",
        r"\footnotesize",
        r"\item \emph{Notes.} Shares and quarterly rates are decimals. Debt is expressed relative to quarterly GDP. The reference period for empirical targets is 1999Q1--2019Q4 for the EU-27, Poland, Czechia and Hungary, 2005Q1--2019Q4 for Romania, and 2009Q1--2019Q4 for Slovakia. Data sources include Eurostat national accounts, Comext and DG TAXUD. $^*$Firm energy expenditure relative to GDP is implied by the energy import identity at the estimated border cost share (equation~\eqref{eq:steadystate_energy_split}).",
        r"\end{tablenotes}",
        r"\end{threeparttable}",
        r"\end{table}",
    ])

    tex_path = dest_dir / "tableA1_structural_calibration.tex"
    csv_path = dest_dir / "tableA1_structural_calibration.csv"
    tex_path.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")
    pd.DataFrame(csv_rows).to_csv(csv_path, index=False)
    print(f"Saved {tex_path.name} & {csv_path.name}")
    return tex_path, csv_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "tables")
    args = parser.parse_args()
    build_tableA1(args.output_dir.resolve(), args.dest_dir.resolve())
