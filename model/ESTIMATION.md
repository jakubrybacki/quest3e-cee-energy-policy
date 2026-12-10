# QUEST3e Re-estimation

New run: `runs/eu27_energy_reestimate_20261006_v2/`.
The initial attempt without the `v2` suffix documents a fixed MATLAB export error.
The older `eu27_energy` and `eu27_baseline` results remain as reference benchmarks.

To launch another separate run:

```powershell
python scripts/02_estimate_mode_and_smooth.py --name NEW_NAME
```

Requirements: MATLAB or Octave, Dynare (locally 7.1), and packages from
`requirements-estimation.txt`. The local launcher uses `.runtime/python`;
it does not modify the system Python installation. The backend can be selected via the
`QUEST_BACKEND` environment variable, and the Dynare path via `DYNARE_MATLAB_PATH`.

The procedure preserves data, priors, and equations from the reference run configuration.
It executes `check`, two optimizations (starting from `energy` and `baseline`), selects
the valid solution with the highest log-posterior, runs the smoother,
and then runs 4 chains of up to 100,000 draws in batches of 20,000.
Half of the draws are discarded according to `mh_drop=0.5`.
The MH proposal is tuned at the start (target acceptance 0.25, initial scale 0.1).
Resuming uses the saved Dynare proposal without re-tuning.

Overall procedure state: `progress.json` in the run directory.
Run logs: `reestimate_v2_stdout.log` and `reestimate_v2_stderr.log`.
Current Dynare logs: the `work` path indicated in `progress.json`;
optimizations carry `_start1` and `_start2` suffixes.
Full draws are copied to the output directory after each batch.
`input_sha256.json` identifies the data and code used at launch.

Acceptance criteria: 4 chains, rank-normalized split/folded R-hat < 1.01,
and bulk and tail ESS >= 400 for all parameters. Missing,
non-finite, or constant chains fail the test. The diagnostic CSV
and a trace plot of the eight worst chains are written to `mcmc/export/`.
The `not_converged` status indicates completed computation without confirmed convergence.
In that case, the report omits posterior moments and intervals while retaining modal results.
Passing these thresholds does not constitute proof of proper identification or a global maximum.

## Two-Stage MCMC with Draw-Based Proposal (2026-10-18)

The `v2` and `tighter_priors` runs did not converge because the inverse-Hessian proposal
is 2–8 times too narrow along several directions (`WRLAG`–`GAMWE` and `HABE`–`SIGC` ridges).
The autocorrelation time of the slowest parameters reached 41,000, so adding more
draws with the same sampler does not achieve convergence.

```powershell
python scripts/03_sample_mcmc_adaptive.py --source eu27_energy_tighter_priors_20261007 --name eu27_energy_adaptive_20261018
```

1. Pilot proposal = covariance of draws from the source run, pooled across chains.
2. Pilot: 4 × 10,000 draws starting from the source mode; its draws provide the proposal for the main run.
3. Main run: fresh chains, 4 × 30,000, discarding the first 20%; until the criterion
   is met, +10,000 per chain, up to a maximum of 60,000.
4. Posterior statistics and IRFs on the final chains, plus report (F34 vs. `eu27_baseline`).

Scale tuning in Dynare terminates only after five steps of 1,000 draws with acceptance
within 0.02 of the target, so acceptance noise can push it to the 200,000-draw limit.
`RunConfig.mh_tune_maxiter` caps it (pilot 30,000; main run 10,000 from the pilot scale).

Dynare 6 treats the matrix passed via `mcmc_jumping_covariance` as a Hessian and inverts it;
therefore `pipeline._write_proposal` saves the inverse covariance (verified against the
proposal stored in the record: difference 1e-14). Dynare 7 mode files name
shock standard deviations `stderr E_EPS_C`; for Dynare 6, `_proposal_mode_file` strips the prefix.
Note: in the `v2` and `tighter_priors` runs, `start_from` points to the energy model, so
Figure F34 there compares two energy variants rather than QUEST III without energy.

## Model Fixes, Rate Constants, and Parallel Chains (2026-10-18)

Fixes in `quest3e_*.inc`, enabled by parameter `CORRFLAG` (`1` in `spec_energy.CALIBRATION`,
`0` in `NESTING_CALIBRATION`, so `validate.nesting` still reproduces QUEST III exactly):

1. Public debt (eq. 35) remunerated at the issuance-period rate: `1+E_INOM(-1)-E_PHI` instead of `1+E_R`;
2. Exporters' margin `E_PROFX = s^EX (1 - PZ/PX)` (eq. E11b) included in the income identity (eq. 29),
   in the corporate profit tax base (eq. 35), and in the E12 accounting check;
3. Profit tax covers the margins of energy retailers and exporters;
4. Disutility of labor computed over hours worked `L*exp(-lh)` (eqs. 1–4),
   with derivative per unit of employment `exp(-lh)`; outside the pandemic `lh = 0`, so unchanged.

Tests 2026-10-18: nesting passes (log-posterior 6007.1533 in both, IRF difference 1e-11),
`E_ACCRES` ~ 1e-16 for both `CORRFLAG = 1` and `0`, signs of energy price shock responses unchanged.

Interest rates: `BETAE` is a growth-adjusted discount factor, so
utility is finite only when `BETAE*(1+GY0) < 1`, i.e. r > g. The average EU real rate
for 1999–2019 (0.1%) lies below trend growth (1.1%), so calibrating `BETAE` from data (`betae=0`)
breaks the household problem; `data_build` now rejects such calibration. Instead,
`DataConfig.rate_constant=True` subtracts measurement equation constants from domestic and foreign rates
(-1.51 and -1.13 percentage points annually) so that the sample mean real rate equals `1/BETAE - 1 = 1.6%`.
The constants are stored in `data_info.json` (`rate_constants`), and the deviations list includes the new item.

```powershell
python scripts/01_prepare_data_and_validate.py --rate-constant --validate
python scripts/02_estimate_mode_and_smooth.py --base eu27_baseline --name eu27_baseline_rc_20261018 --rate-constant --starts authors_mode --no-mcmc
python scripts/02_estimate_mode_and_smooth.py --base eu27_energy_tighter_priors_20261007 --name eu27_energy_corr_20261018 --rate-constant --starts eu27_energy_tighter_priors_20261007 eu27_baseline --parallel --no-mcmc
python scripts/03_sample_mcmc_adaptive.py --source eu27_energy_corr_20261018 --name eu27_energy_corr_mcmc_20261018 --proposal-from eu27_energy_adaptive_20261018_pilot --reference eu27_baseline_rc_20261018 --parallel
python scripts/04_robustness_decomposition.py --run eu27_energy_corr_mcmc_20261018
```

Parallel chains (`--parallel`, `pipeline.step_mcmc_parallel`): each chain is a separate
run `<name>_chain<k>` with one block, its own seed, and its own Python process
(threads ended in segmentation faults). After sampling, `dynare/merge_mh_chains.m` merges
`_mh*_blck1` files and history records into a single 4-chain sampler in `runs/<name>/mcmc/metropolis`;
diagnostics and posterior statistics (`step_mcmc(cfg, resume=True, mh_replic=0)`) are computed
on the merged chains. MATLAB launches are staggered by 20 s, and startup errors
(`"Fatal Startup Error ... CreateFile failed"`) are retried in `engine.run_dynare`.
Memory: 4 chains require 4 MATLAB processes and 5 Python processes (approx. 4.5–6 GB); on Oct 18, the first
attempt was stopped due to out-of-memory (13.9 GB RAM with other applications open).
`QUEST_MATLAB_NOJVM=1` launches MATLAB without Java (Dynare does not need it; approx. 150 MB less
per process, verified on `step_check` with result export).

Tests (with local dependencies):

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) '.runtime/python')
python -m unittest discover -s tests/estimation -v
```

Long computations run in the background. Do not run the notebook concurrently
with the same run name. The launcher refuses to overwrite an existing directory.
Re-running the full launcher requires a new name. After a completed
MCMC batch, `pipeline.step_mcmc(cfg, resume=True, mh_replic=N)` can be called
with the same configuration and published mode to append `N` draws per chain.
Changing the number of chains or the mode requires a new run.
