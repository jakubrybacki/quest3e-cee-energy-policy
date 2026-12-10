"""Master script reproducing all tables (1-5, A.1) and figures (1-4) from paper/main_cee_energy_policy.tex."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from config import DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR
from tables.data_appendix import build_data_appendix
from tables.energy_shock_split import build_energy_split
from tables.table1_posterior_modes import build_table1
from tables.table2_irf_impact_q1 import build_table2
from tables.table3_irf_cumulative_q8 import build_table3
from tables.table4_energy_contributions import build_table4
from tables.table5_policy_counterfactual import build_table5
from tables.tableA1_structural_calibration import build_tableA1
from charts.fig1_energy_irf_comparison import build_fig1
from charts.fig2_three_tier_prices_margins import build_fig2
from charts.fig3_historical_contributions import build_fig3
from charts.fig4_policy_counterfactual import build_fig4


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUTS_DIR, help="Model outputs directory (default: ../outputs)")
    parser.add_argument("--dest-dir", type=Path, default=DEFAULT_GENERATED_DIR, help="Destination directory for generated tables & charts")
    parser.add_argument("--only", choices=["all", "tables", "charts"], default="all")
    args = parser.parse_args()

    outputs_dir = args.output_dir.resolve()
    dest_dir = args.dest_dir.resolve()
    tables_dir = dest_dir / "tables"
    charts_dir = dest_dir / "charts"

    if args.only in ("all", "tables"):
        print("=== Generating Tables (LaTeX + CSV) ===")
        build_table1(outputs_dir, tables_dir)
        build_table2(outputs_dir, tables_dir)
        build_table3(outputs_dir, tables_dir)
        build_table4(outputs_dir, tables_dir)
        build_energy_split(outputs_dir, tables_dir)
        build_table5(outputs_dir, tables_dir)
        build_tableA1(outputs_dir, tables_dir)
        build_data_appendix(outputs_dir, tables_dir)

    if args.only in ("all", "charts"):
        print("=== Generating Charts (PDF + PNG) ===")
        build_fig1(outputs_dir, charts_dir)
        build_fig2(outputs_dir, charts_dir)
        build_fig3(outputs_dir, charts_dir)
        build_fig4(outputs_dir, charts_dir)
        from charts.appendix_decomposition import build_decomposition
        build_decomposition(outputs_dir, charts_dir)

    print(f"Done. Outputs written to: {dest_dir}")


if __name__ == "__main__":
    main()
