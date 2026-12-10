# QUEST3e Audit and IRF Tests

Executed on October 6, 2026. The tests read existing CSV exports; they do not re-run Dynare, do not re-estimate the model, and do not modify results in `runs/`.

## Conclusion

**The full estimation result cannot be considered numerically verified.** The local solution and the signs of selected IRFs look correct, but MCMC did not achieve convergence. In addition, the modal export exhibits a small resource-constraint residual under strict tolerance.

| Check | Result |
|---|---|
| Variant | `quest3e`: QUEST III with energy block and pandemic shocks |
| Blanchard–Kahn conditions in logs | 14 unstable eigenvalues / 14 forward-looking variables, rank condition verified; baseline: 13/13 |
| Initial-parameter tests (`check`) | 22/22 passed |
| Modal export tests (`mode`) | 21/22 passed |
| Expected economic signs | 18/18 in both sets |
| Modal IRFs | 2,728 variable–shock pairs, 40 periods each; finite values, no duplicates |
| `E_ACCRES` in modal IRFs | max absolute value 1.34655e-16 |
| Resource constraint linearized at exported steady state | max residual 5.30692e-8; shock `E_EPS_RPREMK`, period 2; 1e-9 threshold exceeded |
| MCMC | max classic R-hat 5.002996 (`GAMPXE`); 38 of 70 parameters above 1.1 |
| Chains | 2 × 20,000 draws, 10,000 retained each; acceptance 17.6% and 20.4% |

MCMC does not currently provide a basis for reliable inference from posterior means, credible intervals, or posterior IRFs. Decent acceptance rates do not prove convergence. In this project, R-hat is the classic estimator (`quest3/pipeline.py`), rather than modern rank-normalized split-R-hat.

The BK condition in the `.mod` file is checked **prior to estimation**. That log message must not be interpreted as a separate BK test at the final mode. Completed `stoch_simul(order=1)` and finite IRFs provide additional evidence of a modal solution, but the export does not contain the final full set of eigenvalues or full equation residuals.

The mode status reports a positive definite Hessian. The last extrema printed by the optimizer are 5.7008e-5 and 5.08628e8 (a ratio of approximately 8.92e12). This indicates very large curvature disparities in the current parameter scaling; by itself it is neither proof of a solution error nor a certificate of accuracy for the final covariance matrix. The log also contains `Try diagonal Hessian`.

The small resource-constraint residual is insufficient to conclude a model-theory error. The test combines IRFs with steady-state weights; the cause (solution accuracy, consistency of linearization point and export) must be determined upon re-solving. The tolerance was intentionally not relaxed merely to obtain a green result. The remaining six tested linear identities pass the 1e-9 threshold. The steady-state resource constraint has a residual of approximately -2.22e-16.

## Log Warnings

- `gaminv: calculation failed to converge for some values`: occurs when computing prior bounds; requires explanation despite stages exiting with code 0.
- `zeros: converting negative dimension to zero`: appears 122 times in `shock_decomposition` in both baseline and energy runs. Does not prove IRF invalidity, but historical decompositions require a separate closure and indexing check.
- Warnings about function shadowing and missing X13 are not by themselves DSGE solution errors.
- No `error:` lines were found across the seven inspected run logs. The old log from the authors' distribution in `sources/` is not evidence of correctness for the modified model.

## Running the Tests

From the `model/` directory (Python 3, standard library only):

```powershell
python -m unittest discover -s tests/irf -v
python tests/irf/run_audit.py
```

The first command tests `mode`. The second tests `check` and `mode`, analyzes logs and MCMC diagnostics, and writes `results/audit.json`, `results/check_tests.txt`, and `results/mode_tests.txt`. The audit exit code is currently **1** intentionally: not all checks pass. The JSON file records input SHA-256 hashes to identify the audited files.

The initial parameter set alone can be selected via an environment variable:

```powershell
$env:QUEST_IRF_STAGE = 'check'
python -m unittest discover -s tests/irf -v
Remove-Item Env:QUEST_IRF_STAGE
```

## Test Scope and Interpretation

Technical tests: finiteness, uniqueness of observations, full 40 periods, presence of required series, zero `E_ACCRES`, seven model identities, stationarity of AR(2) energy price roots, and proper one-standard-deviation shock normalization. Tolerances: 1e-9 for identities, 1e-10 for `E_ACCRES` balance, and 1e-10 for minimum directional effect. Missing series raise an error rather than passing.

Economic tests represent **conditional expectations for this specification**, not universal DSGE theorems. Their rationale follows from the equations in `quest3/dynare/quest3e_model.inc` and the description in `quest3/spec_energy.py`:

| Positive Shock | Expectation and Horizon |
|---|---|
| World energy price | import and retail prices rise on impact; 4-quarter CPI sum positive; 8-quarter GDP growth sum negative; trade balance and retailer margin fall on impact, nominal energy import bill rises |
| Monetary policy | nominal rate rises on impact; 4-quarter sums of GDP growth, investment, and CPI inflation negative |
| Government spending | spending growth positive on impact; 4-quarter GDP growth sum positive |
| Productivity | 4-quarter GDP growth sum positive, CPI inflation negative |
| Producer markup | 4-quarter GDP growth sum negative, CPI inflation positive |
| Capital risk premium | 4-quarter investment sum negative |

`E_EMSN` is the nominal energy import bill relative to value added, not volume. Summing `E_GY` approximates the log-level GDP response; it does not represent cumulative output loss or a fiscal multiplier. Variables in CSV exports are in model units, without multiplying by 100 or annualizing. We do not enforce a return of the GDP level to zero after 40 quarters: a TFP growth shock can permanently shift the level. Horizon tests are intentionally tailored to the current 40-quarter export.

## Remaining Verification Steps

Re-solve the model at the final parameters and save `resid`, `model_diagnostics`, `check`, steady state, parameters, and IRFs from a single consistent run. Explain the resource-constraint residual. Next, improve MCMC mixing, launch independent chains from overdispersed starting points, and evaluate trace plots, split-R-hat, and bulk/tail ESS. Separately verify closure of historical decompositions and nesting into the baseline model (the function exists in `quest3/validate.py` but was not run here). Neither a full algebraic audit nor re-estimation was performed; passing tests on saved CSVs do not guarantee consistency with subsequent code changes.

Methodological references: [Dynare — solution, check, and IRF](https://www.dynare.org/manual/the-model-file.html), [Stan — convergence diagnostics](https://mc-stan.org/learn-stan/diagnostics-warnings.html). Modern Stan diagnostics serve as the reference standard; its R-hat definition should not be equated with this project's export.
