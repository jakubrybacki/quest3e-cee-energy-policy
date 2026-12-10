"""Reproduce Table 1 (tab:cee_posterior_modes): Estimated energy pricing and macroeconomic parameters."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COL_HEADERS, COUNTRIES, DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR

from tables.data_appendix import PRIOR_PANELS

ENERGY = {"ALPHAEN", "GAMPEN", "RHOETAEN", "stderr E_EPS_ETAEN"}


def write_paired_comparison(path, caption, rows, sections):
    # A single grid aligns each repeated heading with every value below it.
    panel = r"l@{\hspace{3mm}}r@{\hspace{3mm}}r@{\hspace{3mm}}r@{\hspace{3mm}}r"
    grid = "@{}" + panel + r"@{\hspace{8mm}}" + panel + "@{}"
    headings = "Economy & Mean & SD & Mode & SE"
    group = r"& \multicolumn{2}{c}{Prior} & \multicolumn{2}{c}{Posterior}"
    header = [group + " & " + group + r" \\",
              r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){7-8}\cmidrule(lr){9-10}",
              headings + " & " + headings + r" \\\midrule"]
    lines = [r"{\footnotesize\setlength{\tabcolsep}{0pt}",
             r"\begin{longtable}{" + grid + "}",
             r"\caption{" + caption + r"}\label{tab:" + path.stem + r"}\\\toprule",
             *header, r"\endfirsthead", r"\toprule", *header, r"\endhead",
             r"\bottomrule\endfoot"]
    starts = [*sections, len(rows)]
    for i in range(0, len(sections), 2):
        left = rows[starts[i]:starts[i + 1]]
        right = rows[starts[i + 1]:starts[i + 2]] if i + 2 < len(starts) else []
        right_title = sections[starts[i + 1]] if right else ""
        lines.append(r"\multicolumn{5}{@{}p{6.8cm}@{\hspace{8mm}}}{\raggedright\itshape "
                     + sections[starts[i]] + r"} & \multicolumn{5}{@{}p{6.8cm}@{}}{\raggedright\itshape "
                     + right_title + r"} \\*")
        for j in range(max(len(left), len(right))):
            values = (left[j] if j < len(left) else [""] * 5) + (right[j] if j < len(right) else [""] * 5)
            end = r" \\[4pt]" if j + 1 == max(len(left), len(right)) else r" \\*"
            lines.append(" & ".join(values) + end)
    lines.append(r"\end{longtable}}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_table1(outputs_dir: Path = DEFAULT_OUTPUTS_DIR, dest_dir: Path | None = None):
    dest_dir = dest_dir or DEFAULT_GENERATED_DIR / "tables"
    dest_dir.mkdir(parents=True, exist_ok=True)
    estimates = {c: pd.read_csv(outputs_dir / c / "tables/estimates.csv").set_index("name", verify_integrity=True)
                 for c in COUNTRIES}
    fields = ["prior_mean", "prior_std", "mode", "std_at_mode"]
    headings = ["Economy", "Prior mean", "Prior SD", "Mode", "Local SE"]
    full, energy = [], []
    full_sections, energy_sections = {}, {}
    seen = {c: set() for c in COUNTRIES}
    for definitions in PRIOR_PANELS.values():
        for line in definitions.strip().splitlines():
            key, symbol, description = line.split("|")
            name = key.removeprefix("stderr ")
            title = f"${symbol}$ --- {description}"
            full_sections[len(full)] = title
            if key in ENERGY:
                energy_sections[len(energy)] = title
            for c, df in estimates.items():
                if name in df.index:
                    numbers = df.loc[name, fields].astype(float)
                    if numbers.isna().any():
                        raise ValueError(f"Missing estimate for {name} in {c}")
                    row = [COL_HEADERS[c], *(f"{v:.4f}" for v in numbers)]
                    full.append(row)
                    seen[c].add(name)
                    if key in ENERGY:
                        energy.append(row)
    if any(seen[c] != set(df.index) for c, df in estimates.items()):
        raise ValueError("Incomplete prior-posterior comparison")
    for stem, caption, rows, sections in [
        ("table1_posterior_modes", "Energy block: prior distributions and posterior modes", energy, energy_sections),
        ("prior_posterior", "Prior distributions and posterior modes for all estimated parameters", full, full_sections),
    ]:
        write_paired_comparison(dest_dir / (stem + ".tex"), caption, rows, sections)
        data = pd.DataFrame(rows, columns=headings)
        data.insert(0, "Parameter", pd.Series(sections).reindex(data.index).ffill())
        data.to_csv(dest_dir / (stem + ".csv"), index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR / "tables")
    args = parser.parse_args()
    build_table1(args.output_dir.resolve(), args.dest_dir.resolve())
