"""Configure and run the comparative QUEST3e estimations."""
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pandas as pd

from . import data_build, pipeline


def country_config(country, dataset, df_cal, df_est, prior_defaults, df_cfg=None):
    _, _, _, extra = data_build.load(dataset)
    cfg_data = data_build.DataConfig(**extra["info"]["config"])
    starts = {name: float(value) for name, value in df_est[country].dropna().items()}
    if country in ("HU", "RO", "SK"):
        starts["HABE"] = 0.45
    if country == "RO":
        starts.update({"GAMPE": 15.0, "E_EPS_M": 0.005, "E_EPS_PC": 0.01, "E_EPS_PPI": 0.02, "E_EPS_G": 0.05})

    # Workbook rows for fixed shocks, pandemic variances and measurement constants
    # are separate from the structural Dynare parameters.
    cells = df_cal[country].dropna()
    fixed_shocks = {name: float(cells[name]) for name in (
        "E_EPS_INOMW", "E_EPS_PW", "E_EPS_YW", "E_EPS_PPI", "E_EPS_PEW",
    )}
    pandemic_values = {
        name: float(cells[f"{name}_PANDEMIC"]) for name in ("E_EPS_FS", "E_EPS_LH")
    }
    rate_constants = {
        name: float(cells[f"RATE_CONST_{name}"]) for name in ("E_INOM", "E_INOMW")
    } if cfg_data.rate_constant else {}
    special_rows = set(fixed_shocks)
    special_rows.update(f"{name}_PANDEMIC" for name in pandemic_values)
    special_rows.update(("RATE_CONST_E_INOM", "RATE_CONST_E_INOMW"))
    estimated_shocks = set(df_est.index[df_est["Kind"].eq("stderr")])
    fixed_estimated_shocks = {
        name: float(value) for name, value in cells.items()
        if name in estimated_shocks and name not in special_rows
    }
    cal_overrides = {name: float(value) for name, value in cells.items()
                     if name not in special_rows and name not in fixed_estimated_shocks}

    tighter_priors = prior_defaults.copy()
    # Uniform, SUT-anchored prior for ALPHAEN across all economies:
    # mean from Eurostat SUT (Country_Config.ALPHAEN_Prior_Mean), uniform std = 0.04,
    # bounds = [0.05, min(0.50, round(amax - 0.02, 3))] where amax is evaluated at RPREMK = 0.04.
    emsn0_v = float(df_cal.loc["EMSN0", country])
    sce_v = float(df_cal.loc["SCE", country])
    betae_v = float(df_cal.loc["BETAE", country])
    deltae_v = float(df_cal.loc["DELTAE", country])
    tp_v = float(df_cal.loc["TP", country])
    taue_v = float(df_cal.loc["TAUE", country])
    alphae_v = float(df_cal.loc["ALPHAE", country])
    igsn_v = float(df_cal.loc["IGSN", country])
    gsn_v = float(df_cal.loc["GSN", country])
    gpop0_v = float(df_cal.loc["GPOP0", country])
    gy0_v = float(df_cal.loc["GY0", country])
    ykn_max = (1.0 / betae_v - 1.0 + 0.04 + deltae_v) / (1.0 - tp_v) / (1.0 - taue_v) / (1.0 - alphae_v)
    csn_min = 1.0 - igsn_v - gsn_v - (deltae_v + gpop0_v + gy0_v) / ykn_max
    amax = emsn0_v / (sce_v * csn_min)
    alphaen_ub = min(0.50, round(amax - 0.02, 3))
    alphaen_mean = 0.25
    if df_cfg is not None and country in df_cfg.index and "ALPHAEN_Prior_Mean" in df_cfg.columns:
        val = df_cfg.loc[country, "ALPHAEN_Prior_Mean"]
        if pd.notna(val):
            alphaen_mean = round(float(val), 4)
    alphaen_mean = min(alphaen_mean, round(alphaen_ub - 0.05, 4))
    tighter_priors["ALPHAEN"] = [alphaen_mean, 0.04, 0.05, alphaen_ub]
    starts["ALPHAEN"] = alphaen_mean
    print(f"[{country}] ALPHAEN prior: Beta(mean={alphaen_mean:.4f}, std=0.04, bounds=[0.05, {alphaen_ub:.3f}], amax={amax:.3f})")

    # Ensure SE prior accommodates country home bias (openness)
    se_v = float(df_est.loc["SE", country]) if "SE" in df_est.index and pd.notna(df_est.loc["SE", country]) else 0.8
    if se_v < 0.60:
        se_lb = max(0.10, round(se_v - 0.25, 2))
        se_mean = round(se_v, 3)
        tighter_priors["SE"] = [se_mean, 0.10, se_lb, 0.95]
        print(f"[{country}] Adjusted SE prior to mean={se_mean}, LB={se_lb}")

    # Ensure HABE prior accommodates Blanchard-Kahn determinacy
    # In HU, RO and SK (MUFLAG=1), high habit persistence (>0.50) creates an explosive root in consumption Euler dynamics
    habe_v = float(df_est.loc["HABE", country]) if "HABE" in df_est.index and pd.notna(df_est.loc["HABE", country]) else 0.70
    if country in ("HU", "RO", "SK") or habe_v > 0.50:
        if country in ("HU", "RO", "SK"):
            habe_target = 0.45
            tighter_priors["HABE"] = [habe_target, 0.10, 0.05, 0.85]
            print(f"[{country}] Adjusted HABE prior to mean={habe_target} for BK determinacy")

    return pipeline.RunConfig(
        name=country,
        model="quest3e",
        data=cfg_data,
        start_from="prior_mean",
        mode_compute=(4, 5),
        mode_tolfun=1e-3,
        mode_maxiter=1000,
        mode_h0_scale=0.05 if country == "RO" else 0.0,
        newrat_hessian=2,
        newrat_tolfun=1e-2,
        newrat_maxiter=1000,
        progress=30,
        likelihood_end="end",
        hessian=True,
        dataset_file=str(dataset),
        starting_values=starts,
        calibration=cal_overrides,
        fixed_shocks=fixed_shocks,
        fixed_estimated_shocks=fixed_estimated_shocks,
        pandemic_values=pandemic_values,
        rate_constants=rate_constants,
        priors=tighter_priors,
        decomposition_vars=("E_GY", "E_PHI", "E_PHIC", "E_PHIEN", "E_INOM", "E_LYGAP",
                            "E_GC", "E_GI", "E_LL", "E_TBYN", "E_LER", "E_WRPHI"),
    )




def run_country(cfg, bundle_id, prepared):
    country = cfg.name
    dest = pipeline.run_root(cfg)
    receipt = dest / "estimation_bundle.sha256"
    estimates = dest / "mode" / "export" / "estimates.csv"
    decomposition = dest / "smooth" / "export" / "shock_decomposition.csv"
    if receipt.is_file() and receipt.read_text().strip() == bundle_id and estimates.is_file() and decomposition.is_file() and (dest / "report_complete").is_file():
        print(f"[{country}] Already estimated in {dest}; skipping.")
        return
    if (estimates.is_file() or decomposition.is_file()) and (
        not receipt.is_file() or receipt.read_text().strip() != bundle_id
    ):
        raise FileExistsError(
            f"{dest} contains results from another setup. Use --output-dir to start a separate run."
        )

    dest.mkdir(parents=True, exist_ok=True)
    dataset = dest / Path(cfg.dataset_file).name
    shutil.copyfile(cfg.dataset_file, dataset)
    cfg = replace(cfg, dataset_file=str(dataset))
    (dest / "run_config.json").write_text(cfg.to_json(), encoding="utf-8")
    receipt.write_text(bundle_id + "\n", encoding="ascii")

    print(f"[{country}] Step 1/4: Checking steady state & Blanchard-Kahn...", flush=True)
    chk = pipeline.step_check(cfg, prepared=prepared / "check")
    if not chk["ok"]:
        raise RuntimeError(f"[{country}] Initial check failed: {chk}")
    print(f"[{country}] Check OK ({chk['seconds']} s).", flush=True)

    print(f"[{country}] Step 2/4: Estimating posterior mode (csminwel + newrat)...", flush=True)
    res_mode = pipeline.step_mode(cfg, prepared=prepared / "mode")
    if res_mode["return_code"] != 0:
        raise RuntimeError(f"[{country}] Mode estimation failed: {res_mode}")
    print(f"[{country}] Mode found in {res_mode['seconds']} s | hessian_pd={res_mode['hessian_positive_definite']} | log_post={res_mode['log'].get('final_minus_log_posterior')}", flush=True)

    print(f"[{country}] Step 3/4: Running Kalman smoother & shock decomposition...", flush=True)
    res_smooth = pipeline.step_smooth(cfg)
    if res_smooth["return_code"] != 0:
        raise RuntimeError(f"[{country}] Smoother failed: {res_smooth}")
    print(f"[{country}] Smoother done in {res_smooth['seconds']} s.", flush=True)

    print(f"[{country}] Step 4/4: Building tables & figures...", flush=True)
    from . import report
    report.build(cfg)
    (dest / "report_complete").touch()
    print(f"[{country}] Report built -> {dest / 'tables'} & {dest / 'figures'}", flush=True)


def build_summary_table(output_dir, countries):
    rows = {}
    stats = {}
    for c in countries:
        est_file = output_dir / c / "mode" / "export" / "estimates.csv"
        if not est_file.exists():
            continue
        df = pd.read_csv(est_file)
        m = df[df["statistic"] == "posterior_mode"].set_index("name")["value"]
        rows[c] = m
        st_file = output_dir / c / "mode" / "status.json"
        if st_file.exists():
            st = json.loads(st_file.read_text())
            fval = st.get("log", {}).get("final_minus_log_posterior", [])
            stats[c] = dict(
                log_posterior=-fval[-1] if fval else None,
                hessian_pd=st.get("hessian_positive_definite"),
                seconds=st.get("seconds"),
            )
    if rows:
        comp = pd.DataFrame(rows)
        comp.index.name = "Parameter"
        comp.to_csv(output_dir / "CEE_posterior_modes_comparison.csv", float_format="%.6f")
        pd.DataFrame(stats).T.to_csv(output_dir / "CEE_estimation_summary.csv")
        print(f"\nSaved cross-country comparison to {output_dir / 'CEE_posterior_modes_comparison.csv'}")


