# Estimation Pipeline Scripts (`model/scripts/`)

Scripts in this directory are numbered in the order they are executed in the research workflow (Chapter 4 — extended DSGE model **QUEST III with an energy block and pandemic shocks**, variant `quest3e`, and the baseline reference model `quest3`).

All scripts should be executed from the `model/` directory (they automatically detect the local `.runtime/python` environment):

| Order | Script | Role in Workflow |
|---|---|---|
| **01** | `01_prepare_data_and_validate.py` | **Data and validation**: builds (or verifies) the dataset of 21 observable variables as a spreadsheet in `data/reference/` from Eurostat, OECD, and BIS data. With `--validate`, verifies exact replication of Ratto et al. (2009) and the nesting condition of the energy model (`quest3e`) into the baseline model (`quest3`). |
| **02** | `02_estimate_mode_and_smooth.py` | **Posterior mode and Kalman filter** *(formerly `reestimate.py`)*: verifies the starting point (`check`), searches for the posterior mode from multiple starting points (`--starts`, optionally in parallel via `--parallel`), selects the highest posterior density solution with a positive definite Hessian, and computes smoothed shocks and historical shock decompositions (`smooth`). |
| **03** | `03_sample_mcmc_adaptive.py` | **Adaptive MCMC and final report** *(formerly `mcmc_adaptive.py`)*: two-stage Metropolis–Hastings sampler around the found mode (1. pilot chains using the covariance matrix from earlier draws with scale tuning; 2. main chains with stopping rule $\hat{R} < 1.01$ and $\text{ESS} \ge 400$; 3. posterior statistics, Bayesian IRFs, and generation of tables and figures `F01`–`F34`). |
| **04** | `04_robustness_decomposition.py` | **Decomposition robustness analysis** *(formerly `robustness_decomposition.py`)*: recomputes Kalman smoothing and historical shock decompositions (2021–2023) for HICP inflation (`E_PHIC`), the GDP deflator (`E_PHI`), and GDP growth (`E_GY`) at alternative points of the posterior distribution (mean, 10th and 90th percentiles along the `GAMPXE:E_EPS_ETAX`, `HABE:SIGC`, and `WRLAG:GAMWE` identification ridges, and chain endpoints). |
| **05** | `05_resume_mcmc.py` | **Resume standard MCMC (utility)** *(formerly `resume_estimation.py`)*: resumes an interrupted standard batched sampling run (`step_mcmc_chunks`) from a saved mode and generates the report. |
| **06** | `06_audit_irf_and_convergence.py` | **Numerical audit and unit tests**: runs the MCMC diagnostics test suite (`tests/estimation/`) and the IRF accounting identity and economic sign tests (`tests/irf/`). |

## Full Sequence to Reproduce Current Chapter Results

```powershell
cd model

# Step 1: Verify dataset (with interest rate measurement constants) and validate model
python scripts/01_prepare_data_and_validate.py --rate-constant --validate

# Step 2a: Mode estimation and smoothing for baseline QUEST III (reference benchmark)
python scripts/02_estimate_mode_and_smooth.py --base eu27_baseline --name eu27_baseline_rc_20261018 --rate-constant --starts authors_mode --no-mcmc

# Step 2b: Mode estimation and smoothing for the full energy-block model (quest3e, CORRFLAG=1)
python scripts/02_estimate_mode_and_smooth.py --base eu27_energy_tighter_priors_20261007 --name eu27_energy_corr_20261018 --rate-constant --starts eu27_energy_tighter_priors_20261007 eu27_baseline --parallel --no-mcmc

# Step 3: Two-stage adaptive MCMC sampling and generation of tables and figures (F01-F34)
python scripts/03_sample_mcmc_adaptive.py --source eu27_energy_corr_20261018 --name eu27_energy_corr_mcmc_20261018 --proposal-from eu27_energy_adaptive_20261018_pilot --reference eu27_baseline_rc_20261018 --parallel

# Step 4: Historical decomposition robustness analysis (2021-2023)
python scripts/04_robustness_decomposition.py --run eu27_energy_corr_mcmc_20261018

# Step 6 (optional): Unit tests and IRF audit
python scripts/06_audit_irf_and_convergence.py
```
