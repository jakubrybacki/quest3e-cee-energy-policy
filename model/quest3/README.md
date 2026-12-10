# The `quest3` Package

This package contains the implementation of the baseline QUEST III model and the QUEST3e energy-block extension used in the CEE-5 and EU-27 comparison. Scripts `1_download_cee_data.py` through `4_generate_mod_inputs.py` in the project root import its modules. Step 4 bundles a copy of the runtime code into the estimation package (`Estimation_Setup/cee_estimation.zip`) consumed by step 5.

## Key Modules

- `spec.py`, `spec_energy.py` — Baseline QUEST III and QUEST3e energy-block model specifications and calibrations.
- `data_build.py`, `country_data.py`, `data_sources.py` — Quarterly data download and construction from Eurostat, OECD, and BIS.
- `modfile.py`, `dynare/*.inc`, `dynare/*.m` — Dynare model file generation and export helpers.
- `cee_estimation.py`, `pipeline.py`, `engine.py` — Estimation orchestration and MATLAB/Dynare execution.
- `report.py`, `plots.py`, `results.py`, `diagnostics.py` — Reporting, plotting, and convergence diagnostics.

The package CLI is invoked via `python -m quest3`. The end-to-end CEE-5 and EU-27 workflow is documented in the [project documentation](../../docs/PROJECT_DOCUMENTATION.md).
