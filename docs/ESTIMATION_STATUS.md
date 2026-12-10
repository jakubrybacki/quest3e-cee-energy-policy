# Calibration and Estimation Status of the QUEST3e Model for the CEE Region

**Last updated:** 2026-12-04  
**Scope:** EU-27 (key `EU28`, Eurostat aggregate `EU27_2020`) and CEE-5.

[Run instructions](PROJECT_DOCUMENTATION.md)

## Saved Results

The calibration reference period and the likelihood sample start in 1999Q1 for EU-27, Poland, Czechia, and Hungary, in 2005Q1 for Romania, and in 2009Q1 for Slovakia. The reference period ends in 2019Q4, and the likelihood sample ends in 2026Q2 across all six economies. Observations from the four quarters of 2020 were omitted during mode estimation. Exact dates are reported in `outputs/<code>/tables/summary.json` for each economy.

### Mode Estimation

| Economy | Log-posterior | Positive definite Hessian | Mode estimation time (s) |
|---|---:|:---:|---:|
| EU28 | 8292.29 | True | 907.6 |
| PL | 6205.18 | True | 3415.6 |
| CZ | 6354.38 | True | 1409.8 |
| HU | 6011.86 | True | 2016.2 |
| SK | 3602.39 | True | 674.5 |
| RO | 3604.09 | True | 4149.7 |

[Table source](../outputs/CEE_estimation_summary.csv). A positive definite Hessian describes the local curvature of the negative log-posterior at the found mode. Parameter identification and MCMC convergence require separate diagnostics.

### Selected Posterior Modes

| Parameter | Interpretation | EU-27 | PL | CZ | HU | SK | RO |
|---|---|---:|---:|---:|---:|---:|---:|
| `SE` | Home bias for domestic goods | 0.8329 | 0.7817 | 0.6824 | 0.7087 | 0.8089 | 0.6306 |
| `HABE` | Consumption habit persistence | 0.6025 | 0.5078 | 0.6291 | 0.5257 | 0.4626 | 0.2037 |
| `TINFE` | Interest rate response to inflation | 2.5155 | 2.6878 | 1.7434 | 2.0634 | — | 2.4015 |
| `ILAGE` | Interest rate smoothing | 0.9606 | 0.9411 | 0.9319 | 0.8414 | — | 0.9502 |
| `SLC` | Share of liquidity-constrained households | 0.4922 | 0.3646 | 0.4056 | 0.4993 | 0.4429 | 0.5097 |
| `SIGC` | Inverse intertemporal elasticity of substitution | 4.9363 | 5.0815 | 3.8344 | 0.7287 | 3.5524 | 3.1669 |
| `GAMPE` | Domestic price adjustment cost | 47.8635 | 12.5132 | 32.6685 | 0.7215 | 46.3615 | 14.6897 |
| `GAMWE` | Nominal wage adjustment cost | 2.4118 | 0.2532 | 1.7950 | 1.1432 | 2.0917 | 1.5566 |
| `ALPHAEN` | Weight of imported commodity in energy marginal cost | 0.2629 | 0.1438 | 0.1412 | 0.2757 | 0.1374 | 0.1597 |
| `GAMPEN` | Retail energy price adjustment cost | 0.8246 | 0.9397 | 0.2188 | 1.0976 | 0.4158 | 0.6517 |
| `RHOETAEN` | Persistence of the retail energy price wedge | 0.8559 | 0.9719 | 0.9165 | 0.8514 | 0.8428 | 0.7924 |
| `E_EPS_ETAEN` | Standard deviation of the retail energy wedge innovation | 0.0212 | 0.0243 | 0.0399 | 0.0487 | 0.0231 | 0.0433 |

A dash indicates a parameter omitted from the estimation of Slovakia's interest rate rule due to euro area membership. The lowest persistence of the retail energy price wedge was estimated for Romania (0.7924) and the highest for Poland (0.9719). In Hungary, the weight of imported energy commodities in wholesale energy marginal cost is 27.6%.

[Full posterior modes table](../outputs/CEE_posterior_modes_comparison.csv). The script may adjust the upper prior bound of `ALPHAEN` to preserve positive firm energy use, and modify the prior and starting point of `HABE` in connection with the Blanchard–Kahn condition. Settings of saved runs are recorded in `outputs/<code>/tables/summary.json` and `outputs/<code>/run_config.json`.

In the local copy checked on December 4, 2026, `PL/tables/estimates.csv` and `HU/tables/estimates.csv` in `outputs/` contained only zero bytes. For these economies, posterior modes were verified against the summary export. Full reproduction of their historical results requires readable country exports.

## Historical MCMC Run for EU-27

Earlier documentation of a separate reference run from October 18, 2026 reports four chains of 60,000 draws each. Maximum R-hat is 1.523, minimum bulk ESS is 7.24, and minimum tail ESS is 38.60. Some parameters do not meet the target convergence criteria. The tables above pertain to mode estimation.

## Manuscript Outputs

Run and report files for each economy are located in `outputs/<code>/`, under the `check/`, `mode/`, `smooth/`, `tables/`, and `figures/` subdirectories. [Comparison charts](../tables_charts/generated/charts/) include IRFs, energy prices and margins, historical decompositions, and the counterfactual simulation for Poland. The price impulse in that simulation has a scale of 0.20 log points.

[Decomposition sensitivity for Romania](../outputs/RO/tables/appendix_later_start_sensitivity.csv) covers 2020–2025. Columns report the contributions of initial conditions and both energy shocks to consumption deflator inflation (`E_PHIC`) and real GDP growth (`E_GY`), in percentage points, Q4-on-Q4. Variants differ in the smoothing sample start date: 2003Q2 or 2007Q2. The annual contribution is the sum of four quarterly contributions multiplied by 100.
