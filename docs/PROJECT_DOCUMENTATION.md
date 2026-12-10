# QUEST3e Project Documentation

Updated 2026-12-04. [Estimation status and results](ESTIMATION_STATUS.md).

## CEE-5 and EU-27 Benchmark Workflow

Run commands from the project root directory. The workflow uses Python and Dynare. Step 5 defaults to the MATLAB backend and generates its own Dynare files. Step 6 requires MATLAB and Dynare at the paths configured in the script.

| Command | Output |
|---|---|
| `python 1_download_cee_data.py` | Downloads and prepares quarterly data. Saves Excel and MATLAB pairs in `model/data/`. |
| `python 2_compute_cee_calibrations.py` | Optional. Computes candidate CEE-5 calibrations and saves `cee_computed_calibrations.json`. |
| `python 3_rebuild_calibrations_xlsx.py` | Optional. Generates `Calibrations_candidate.xlsx` for comparison with the approved workbook. |
| `python 4_generate_mod_inputs.py` | Prepares `Estimation_Setup/cee_estimation.zip` and files for interactive `run_CEE.m`. |
| `python 5_estimate_all_cee.py` | Runs the prepared bundle: mode estimation, smoothing, decompositions, and reports. |
| `python 6_run_policy_counterfactual.py` | Simulates four energy policy counterfactuals for Poland based on step 5. |
| `python 7_generate_cee_paper_figures.py` | Generates figures in `outputs/paper_figures/`. The counterfactual figure uses data from step 6. |

`Calibrations.xlsx` is the source of approved parameters. Step 4 saves a snapshot of data and configuration, ready-to-run Dynare files for solution checks and mode estimation, and the code required for smoothing and reporting. Steps 2 and 3 prepare calibration proposals and are optional. After changing data or calibrations, re-run step 4.

A populated cell for a structural parameter or an estimated shock standard deviation in `Calibrated_Parameters` fixes that value for the given economy and removes the item from its estimation block. For Slovakia, the sheet fixes `SIGEXE = 2.10`, `RHOPWPX = 0.1844`, and the standard deviation of `E_EPS_W = 0.05`. The parameter `RHOPCPM` remains estimated. For Romania, the sheet fixes `A2E = 0.010` and keeps `RHOTR` estimated. Values in `Estimated_Parameters` specify starting points for estimated parameters. When `model/configs/energy_tighter_priors.json` is unavailable, the generator uses the country prior settings stored in the existing `Estimation_Setup/cee_estimation.zip`.

Step 5 can be copied together with `cee_estimation.zip` outside the project and pointed to via `--bundle`. It still requires the appropriate Python environment and MATLAB/Dynare. `--validate-only` checks inputs without launching Dynare. Smoothing uses the mode estimated in the current run. After successfully computing the specified economies, the script replaces their output directories in `outputs/`. The `--output-dir` option selects the target directory; steps 6 and 7 support the same option.

Step 1 saves `EU27.xlsx` and `EU27.mat` pairs in `model/data/`, along with analogous files for `PL`, `CZ`, `HU`, `SK`, and `RO`. Workbooks contain quarterly observations, levels, energy series, and metadata. MAT files contain observed variables with model names and a period vector. Downloaded responses are stored in a temporary cache outside `model/data/`. Existing country files hold a snapshot from recorded runs. Re-running step 1 downloads data according to current availability and overwrites the specified files.

Step 3 reads `model/data/EU27.xlsx` and the results of two reference EU-27 runs. Step 5 reads the prepared country files offline. After changing the data range or preparation configuration, refresh the files with step 1. Step 5 accepts `--countries` and `--jobs`. The CEE generator sets 1000 iterations each for `csminwel` and `newrat`. In the code and outputs, EU-27 appears under the key `EU28`. After estimation, simulation, and figure generation, run `python tables_charts/run_all.py` to refresh the files in `tables_charts/generated/` used by the manuscript.

## EU-27 Reference Workflow

Snapshots of separate specifications are stored as spreadsheets in `model/data/reference/`.

The [run instructions](../model/scripts/README.md) cover data preparation, validation, mode estimation and smoothing, adaptive MCMC, decomposition robustness analysis, optional MCMC resumption, and IRF/convergence auditing. The [methodological notes](../model/ESTIMATION.md) describe the specification, and the [run index](../model/runs/README.md) lists saved results. `model/runs_archiwum/` contains intermediate runs and logs.

In the [quest3 package](../model/quest3/), `spec.py` and `spec_energy.py` define specifications, `data_build.py` prepares data, `modfile.py` generates Dynare files, and `pipeline.py` orchestrates stages. `report.py` creates reports, and `diagnostics.py` computes MCMC diagnostics. `model/` also contains the [notebook](../model/QUEST3_pipeline.ipynb) and the [dependency list](../model/requirements-estimation.txt).

## Reference Materials

- The historical QUEST III replication is launched via `run.m` from the project root directory. Model files are located in [EA_QUEST3_rep/](../EA_QUEST3_rep/). The [original note](replikacja/read_me.txt), [IRF chart](replikacja/EA_QUEST3_irf.pdf), and [source publication](replikacja/publication12918_en.pdf) document the replication. Paths in the note refer to the project root directory.
- The manuscript text, [bibliography](../paper/references.bib), and working literature review spreadsheet are in [paper/](../paper/). OpenAlex citation counts in the spreadsheet represent a point-in-time snapshot.
- The [archived PDF](archiwum/DOKUMENTACJA_PROJEKTU.pdf) documents an earlier state of the project.
