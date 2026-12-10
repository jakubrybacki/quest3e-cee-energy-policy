# Reproduction of Tables and Figures from the Manuscript (`paper/main_cee_energy_policy.tex`)

The `tables_charts/` directory contains standalone, readable Python scripts that reproduce **15 tables** (exported to `.tex` and `.csv`) and **6 figures** (PDF, plus PNG for Figures 1–4 and CSV for Figures 5–6) from `paper/main_cee_energy_policy.tex` using the estimation and simulation results in `outputs/`.

## Usage

To first re-run the counterfactual experiment for Poland at the saved posterior modes, execute `python 6_run_policy_counterfactual.py` from the project root directory. The script requires MATLAB and Dynare. It saves paths A–D, local sensitivity variants, intermediate tariff adjustment cost cases, and alternative elasticity of substitution cases. The generator below reads these paths and also updates the sensitivity tables in the appendix.

Reproduce all tables and figures at once:

```bash
python tables_charts/run_all.py
```

You can also generate only tables or only figures, or point to a different directory with model outputs:

```bash
python tables_charts/run_all.py --only tables
python tables_charts/run_all.py --only charts
python tables_charts/run_all.py --output-dir outputs --dest-dir tables_charts/generated
```

Each individual script under `tables/` and `charts/` can also be executed directly, for example:

```bash
python tables_charts/tables/table1_posterior_modes.py
python tables_charts/charts/fig4_policy_counterfactual.py
```

## 1:1 Mapping to the Manuscript (`paper/main_cee_energy_policy.tex`)

### Tables (`tables_charts/tables/` → `tables_charts/generated/tables/`)

| Number in Manuscript | LaTeX Label | Script | Data Sources in `outputs/` |
| :--- | :--- | :--- | :--- |
| **Table 1** | `tab:table1_posterior_modes` | `tables/table1_posterior_modes.py` | `{c}/tables/estimates.csv` |
| **Table 2** | `tab:cee_irf_audit` | `tables/table2_irf_impact_q1.py` | `{c}/tables/irfs_mode.csv` (`E_EPS_PEW`, horizon Q1) |
| **Table 3** | `tab:cee_irf_audit_q8` | `tables/table3_irf_cumulative_q8.py` | `{c}/tables/irfs_mode.csv` (`E_EPS_PEW` and `E_EPS_M`, sum Q1–Q8) |
| **Table 4** | `tab:cee_energy_contributions` | `tables/table4_energy_contributions.py` | `{c}/tables/annual_contributions_E_PHIC.csv`, `annual_contributions_E_GY.csv` |
| **Table 5** | `tab:energy_split` | `tables/energy_shock_split.py` | Quarterly decompositions and annual energy shock contributions |
| **Table 6** | `tab:wedge_events` | `tables/energy_shock_split.py` | Smoothed shocks and estimated standard deviations |
| **Table 7** | `tab:policy_counterfactual` | `tables/table5_policy_counterfactual.py` | `paper_figures/policy_counterfactual_irfs.csv`, Polish mode `SLC` |
| **Table A.1** | `tab:cee_structural_calibration` | `tables/tableA1_structural_calibration.py` | `{c}/tables/calibration.csv`, `{c}/tables/steady_state.csv` |
| **Tables A.2–A.4** | `tab:observables`, `tab:fixed_inputs`, `tab:effective_priors` | `tables/data_appendix.py` | Observable definitions, country configs, model files, and calibrations |
| **Table B.1** | `tab:prior_posterior` | `tables/table1_posterior_modes.py` | `{c}/tables/estimates.csv` |
| **Tables B.2–B.4** | `tab:policy_sensitivity`, `tab:policy_tariff_grid`, `tab:policy_elasticity` | `tables/table5_policy_counterfactual.py` | Scenario paths, Polish estimates, and parameters |

### Figures (`tables_charts/charts/` → `tables_charts/generated/charts/`)

| Number in Manuscript | LaTeX Label | Script | Output Files |
| :--- | :--- | :--- | :--- |
| **Figure 1** | `fig:cee_irf_comparison` | `charts/fig1_energy_irf_comparison.py` | `CEE_F1_energy_irf_comparison.{pdf,png}` |
| **Figure 2** | `fig:cee_three_tier` | `charts/fig2_three_tier_prices_margins.py` | `CEE_F2_three_tier_prices_and_margins.{pdf,png}` |
| **Figure 3** | `fig:cee_historical_contributions` | `charts/fig3_historical_contributions.py` | `CEE_F3_historical_energy_contributions.{pdf,png}` |
| **Figure 4** | `fig:policy_counterfactual` | `charts/fig4_policy_counterfactual.py` | `CEE_F4_policy_counterfactual_tariff_vs_transfers.{pdf,png}` |
| **Figure 5** | `fig:full_inflation` | `charts/appendix_decomposition.py` | `appendix_B_inflation.{pdf,csv}` |
| **Figure 6** | `fig:full_gdp` | `charts/appendix_decomposition.py` | `appendix_B_gdp.{pdf,csv}` |

### Section 4.3: World Energy Prices and the Retail Wedge

From the project root, run `python -X utf8 tables_charts/run_all.py --only tables`. The module `tables/energy_shock_split.py` writes `energy_split` and `retail_wedge_events` as both CSV and LaTeX under `generated/tables/`. It checks the annual sums against the existing energy contributions for each economy and outcome. The event table selects the largest absolute quarterly wedge innovation per economy during 2021–2023 and the specified policy dates.
