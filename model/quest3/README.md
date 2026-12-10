# The `quest3` Package

This package contains the implementation of the baseline QUEST III model and the QUEST3e extension used in the CEE-5 and EU-27 comparison. Scripts 1–4 in the project root import its modules. Step 4 bundles a copy of the runtime code into the estimation package consumed by step 5. The original replication files are in [EA_QUEST3_rep](../../EA_QUEST3_rep/).

## Execution Order for the Reference Analysis

Run scripts from the `model/` directory. Commands and options are documented in the [workflow guide](../scripts/README.md).

| Stage | Script | Role |
|---|---|---|
| 01 | [01_prepare_data_and_validate.py](../scripts/01_prepare_data_and_validate.py) | Data preparation and optional validation |
| 02 | [02_estimate_mode_and_smooth.py](../scripts/02_estimate_mode_and_smooth.py) | Mode estimation and smoothing |
| 03 | [03_sample_mcmc_adaptive.py](../scripts/03_sample_mcmc_adaptive.py) | MCMC sampling |
| 04 | [04_robustness_decomposition.py](../scripts/04_robustness_decomposition.py) | Decomposition robustness analysis |
| 05 | [05_resume_mcmc.py](../scripts/05_resume_mcmc.py) | Resuming interrupted standard MCMC, if needed |
| 06 | [06_audit_irf_and_convergence.py](../scripts/06_audit_irf_and_convergence.py) | IRF and convergence diagnostics audit |

Python files in this directory are library modules imported by the scripts. The package CLI is invoked via `python -m quest3`. The workflow for the current CEE-5 and EU-27 comparison is documented in the [project documentation](../../docs/PROJECT_DOCUMENTATION.md).
