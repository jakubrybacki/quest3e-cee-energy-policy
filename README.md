# QUEST3e: Retail Energy Pricing and Household Protection in Central and Eastern Europe

Replication code, data-preparation scripts, calibrated parameters, and manuscript tables/figures for the paper:

> **Tariff smoothing or income support? Retail energy pricing and household protection in Central and Eastern Europe**  
> Jakub Rybacki (Kozminski University) and Mateusz Mierzejewski (Krakow University of Economics)

This repository implements **QUEST3e**, an open-economy DSGE model extending the European Commission's QUEST III framework (Ratto et al., 2009) with a three-tier energy block (imported energy commodities, wholesale marginal costs, and sticky retail tariffs) and pandemic shocks, estimated for five Central and Eastern European economies (**Poland, Czechia, Hungary, Slovakia, and Romania**) alongside the **EU-27** benchmark.

## Repository Structure

- `1_download_cee_data.py` – `7_generate_cee_paper_figures.py` — End-to-end CEE-5 and EU-27 estimation, counterfactual simulation, and plotting pipeline.
- `Calibrations.xlsx` — Approved structural calibration targets and starting points for all six economies.
- `Estimation_Setup/cee_estimation.zip` — Estimation bundle and default country prior settings used by step 4.
- `QUEST3_CEE.mod`, `run_CEE.m` — Dynare/MATLAB entry points.
- `model/` — Core `quest3` Python package, Dynare `.inc` templates, quarterly datasets (`model/data/`), and Python dependencies (`model/requirements-estimation.txt`).
- `tables_charts/` — Standalone scripts reproducing all 15 manuscript tables (`.tex` and `.csv`) and 6 figures (`.pdf`, `.csv`), along with the currently generated outputs in `tables_charts/generated/`.
- `outputs/` — Summary estimation tables (`CEE_estimation_summary.csv`, `CEE_posterior_modes_comparison.csv`); full country-level Dynare outputs are generated locally by steps 5–6.
- `paper/` — Manuscript LaTeX source (`main_cee_energy_policy.tex`), compiled PDF, and bibliography (`references.bib`).
- `docs/` — Project documentation and estimation status reports.

## Documentation

- [Project Documentation](docs/PROJECT_DOCUMENTATION.md) — Full CEE-5 / EU-27 workflow, calibration rules, and package overview.
- [Estimation Status](docs/ESTIMATION_STATUS.md) — Summary of saved posterior modes, log-posteriors, and diagnostics across all six economies.
- [Manuscript Tables and Figures](tables_charts/README.md) — 1:1 mapping of scripts to every table and figure in the paper.
- [`quest3` Package Overview](model/quest3/README.md) — Structure of the Python package.

## Quick Start

To run the full CEE-5 and EU-27 estimation, Polish policy counterfactuals, and manuscript table/figure generation (requires Python 3, MATLAB, and Dynare):

```bash
python 1_download_cee_data.py
python 4_generate_mod_inputs.py
python 5_estimate_all_cee.py
python 6_run_policy_counterfactual.py
python 7_generate_cee_paper_figures.py
python tables_charts/run_all.py
```
