# -*- coding: utf-8 -*-
"""Replication check against the authors' distribution (JRC, quest1_distrib.zip).

The model file produced by this package is run on the authors' data set at the
authors' posterior mode. The log posterior must match the value printed in their
log (7234.4453) and Dynare must report the same posterior mode. A second, optional
check searches for the mode from the authors' starting values.
"""
import json
import shutil
import subprocess
import zipfile
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd

from . import engine, modfile, paths, spec

JRC_URL = ("https://joint-research-centre.ec.europa.eu/document/download/"
           "5e70d8be-9957-460b-a112-952fa460bcfa_en?filename=quest1_distrib.zip")
_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
       "Chrome/126.0 Safari/537.36")


def fetch_jrc_sources(force=False):
    """Download and unpack the authors' files into PROJECT/sources/quest1_distrib."""
    dest = paths.SOURCES / "quest1_distrib"
    if (dest / "quest1.mod").exists() and (dest / "ddd.mat").exists() and not force:
        return dest
    paths.ensure()
    tmp = paths.WORK / "quest1_distrib.zip"
    for attempt in range(6):
        subprocess.run(["curl", "-L", "--http1.1", "-s", "-S", "-A", _UA, "-o", str(tmp), JRC_URL],
                       check=False)
        if tmp.exists() and zipfile.is_zipfile(tmp):
            break
    else:
        raise RuntimeError("Could not download quest1_distrib.zip from the JRC site.")
    zipfile.ZipFile(tmp).extractall(dest)
    return dest


def jrc_observables():
    """Authors' data set (ddd.mat) as a DataFrame of the 17 observables, 1978Q1-2007Q1."""
    import scipy.io as sio
    src = fetch_jrc_sources()
    m = sio.loadmat(src / "ddd.mat")
    df = pd.DataFrame({k: np.asarray(m[k], dtype=float).ravel() for k in spec.OBSERVABLES})
    df.index = pd.period_range("1978Q1", periods=len(df), freq="Q")
    df.index.name = "period"
    return df


def run(level="evaluate", work=None, irf_horizon=40, mode_compute=4):
    """Run the replication check.

    level = "evaluate": evaluate the posterior at the authors' mode (about a minute).
    level = "search":   additionally search for the mode from the authors' starting values.
    Returns a dict with the comparison; files are written to WORK/validation_<level>.
    """
    paths.ensure()
    src = fetch_jrc_sources()
    run_dir = Path(work) if work else paths.WORK / f"validation_{level}"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)

    jrc_observables().to_csv(run_dir / "jrc_data.csv", index=False, float_format="%.15g")
    shutil.copy(src / "quest1_mode.mat", run_dir / "quest1_mode.mat")

    est = dict(spec.ESTIMATION_EA2009)
    base = dict(datafile="'jrc_data.csv'", **est, mh_replic=0, nograph=True, smoother=True)
    if level == "evaluate":
        calls = [dict(base, mode_compute=0, mode_file="quest1_mode")]
    elif level == "search":
        calls = [dict(base, mode_compute=mode_compute)]
    else:
        raise ValueError(level)
    text = modfile.build_mod(
        title=f"Replication check ({level}) on the authors' euro-area data, 1981Q1-2006Q4",
        calibration=spec.CALIBRATION_EA2009, init_estimated=spec.INIT_ESTIMATED,
        fixed_shocks=spec.FIXED_SHOCKS_EA2009, estimation_calls=calls,
        # cold start of the search: prior means (the authors' starting values lie partly
        # outside the prior support, they always loaded a mode file)
        prior_init=None if level == "evaluate" else {p[0]: p[3] for p in spec.PRIORS},
        stoch_simul=dict(order=1, irf=irf_horizon, nograph=True, noprint=True),
        export_vars=spec.IRF_VARIABLES)
    modfile.write_run_files(run_dir, "quest3", text)
    rc, secs = engine.run_dynare(run_dir, "quest3")
    log = (run_dir / "quest3_console.log").read_text(errors="replace")
    info = engine.parse_log(log)
    result = dict(level=level, return_code=rc, seconds=round(secs, 1), log=info,
                  run_dir=str(run_dir))
    est_file = run_dir / "export" / "estimates.csv"
    if rc == 0 and est_file.exists():
        e = pd.read_csv(est_file)
        mode = e[e.statistic == "posterior_mode"].set_index("name")["value"]
        ref = pd.Series(spec.REFERENCE_MODE_EA2009, name="authors")
        cmp = pd.concat([ref, mode.rename("this_code")], axis=1)
        cmp["abs_diff"] = (cmp["this_code"] - cmp["authors"]).abs()
        # the authors' log prints 4 decimals, so differences below 5e-5 are rounding
        cmp["match"] = cmp["abs_diff"] < 6e-5
        cmp.to_csv(run_dir / "mode_comparison.csv")
        result["mode_max_abs_diff"] = float(cmp["abs_diff"].max())
        result["mode_all_match"] = bool(cmp["match"].all())
        result["mode_mismatches"] = cmp.index[~cmp["match"]].tolist()
    lp = info.get("initial_log_posterior", [None])[0]
    result["log_posterior"] = lp
    result["log_posterior_authors"] = spec.REFERENCE_LOGPOST_AT_MODE_EA2009
    if lp is not None:
        result["log_posterior_diff"] = lp - spec.REFERENCE_LOGPOST_AT_MODE_EA2009
    (run_dir / "validation_result.json").write_text(json.dumps(result, indent=2))
    return result


# ====================================================================== energy variant
def _run_at_mode(run_dir, variant, calibration, fixed, init, priors, observables, obs,
                 mode_mat, win, irf_horizon=20):
    """Evaluate the posterior at a given mode and compute impulse responses; returns exported tables."""
    from . import results
    run_dir = Path(run_dir)
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    obs.to_csv(run_dir / "data.csv", index=False, float_format="%.12g", na_rep="NaN")
    shutil.copy(mode_mat, run_dir / "mode_start.mat")
    shock_names = {p[0] for p in priors if p[1] == "stderr"}
    call = dict(datafile="'data.csv'", **win, mode_compute=0, mode_file="mode_start", mh_replic=0,
                nograph=True, cova_compute=0)
    text = modfile.build_mod(
        title=f"nesting test, variant {variant}", calibration=calibration,
        init_estimated={k: v for k, v in init.items() if k not in shock_names},
        fixed_shocks=fixed, prior_init=init, priors=priors, observables=observables, variant=variant,
        estimation_calls=[call], stoch_simul=dict(order=1, irf=irf_horizon, nograph=True, noprint=True))
    modfile.write_run_files(run_dir, "quest3", text)
    rc, secs = engine.run_dynare(run_dir, "quest3")
    log = (run_dir / "quest3_console.log").read_text(errors="replace")
    info = engine.parse_log(log)
    out = dict(return_code=rc, log_posterior=(info.get("initial_log_posterior") or [None])[0],
               log_tail=log[-1500:] if rc else "")
    if rc == 0:
        out.update(results.load_export(run_dir))
    return out


def nesting(run_name="eu27_baseline"):
    """Variant quest3e with the energy block and the pandemic shocks switched off must
    reproduce the original model: same steady state, same impulse responses, same log
    posterior at the published mode of ``run_name``."""
    from . import data_build, pipeline, spec_energy
    cfg = pipeline.RunConfig(name=run_name, progress=0)
    obs, cal, fixed, _ = pipeline._load_data(cfg)
    mode_mat, init = pipeline._published_mode(cfg)
    win = data_build.estimation_window(obs, cfg.data)
    base = _run_at_mode(paths.WORK / "nesting_base", "quest3", cal, fixed, init, spec.PRIORS,
                        spec.OBSERVABLES, obs, mode_mat, win)
    cal_e = cal.copy()
    cal_e.update(spec_energy.CALIBRATION)
    cal_e.update(spec_energy.NESTING_CALIBRATION)        # zero energy import bill: SCE = SEP = 0
    rename = {col: name for name, (table, col) in spec_energy.OBSERVABLE_MAP.items() if table == "base"}
    obs_e = obs.rename(columns=rename)[spec_energy.BASELINE_OBSERVABLES]
    ext = _run_at_mode(paths.WORK / "nesting_energy", "quest3e", cal_e, fixed, init, spec.PRIORS,
                       spec_energy.BASELINE_OBSERVABLES, obs_e, mode_mat, win)
    out = dict(base_rc=base["return_code"], energy_rc=ext["return_code"],
               log_posterior_base=base["log_posterior"], log_posterior_energy=ext["log_posterior"],
               log_tail=base["log_tail"] or ext["log_tail"])
    if base["return_code"] == 0 and ext["return_code"] == 0:
        sb = base["steady_state"].set_index("variable")["value"]
        se = ext["steady_state"].set_index("variable")["value"].reindex(sb.index)
        out["steady_state_max_abs_diff"] = float((sb - se).abs().max())
        ib = base["irfs"].set_index(["variable", "shock", "horizon"])["value"]
        ie = ext["irfs"].set_index(["variable", "shock", "horizon"])["value"].reindex(ib.index)
        out["irf_max_abs_diff"] = float((ib - ie).abs().max())
        out["irf_rows_compared"] = int(ie.notna().sum())
        chk = ext["irfs"][ext["irfs"].variable == "E_ACCRES"]["value"].abs().max()
        out["accounting_check_max_abs"] = float(chk) if chk == chk else None
        out["passed"] = bool(abs(base["log_posterior"] - ext["log_posterior"]) < 1e-6
                             and out["steady_state_max_abs_diff"] < 1e-10 and out["irf_max_abs_diff"] < 1e-9)
    (paths.WORK / "nesting_result.json").write_text(json.dumps(out, indent=1))
    return out


def energy_checks(run_name="eu27_energy", start_from="eu27_baseline", horizon=40, calibration=None,
                  priors=None):
    """Solve the energy variant at the starting values and check the accounting and the signs of
    the responses to a world energy price shock. Returns a dict of checks."""
    from . import pipeline, results
    cfg = pipeline.RunConfig(name=run_name, model="quest3e", start_from=start_from, progress=0,
                             irf_horizon=horizon, calibration=dict(calibration or {}),
                             priors=dict(priors or {}))
    chk = pipeline.step_check(cfg)
    out = dict(solved=chk["ok"], log_tail=chk["log_tail"])
    if not chk["ok"]:
        return out
    ex = results.load_export(pipeline.run_root(cfg) / "check")
    ss = ex["steady_state"].set_index("variable")["value"]
    par = ex["parameters"].set_index("parameter")["value"]
    irf = ex["irfs"]
    out["steady_state"] = {k: round(float(ss[k]), 6) for k in
                           ["E_PROFE", "E_TBYN", "E_EMSN", "E_ECSN", "E_EPSN", "E_ACCRES"]}
    out["steady_state"].update(CSN=round(float(np.exp(ss["E_LCSN"])), 6),
                               IMYN=round(float(np.exp(ss["E_LIMYN"])), 6),
                               EXYN=round(float(np.exp(ss["E_LEXYN"])), 6))
    out["derived_parameters"] = {k: round(float(par[k]), 6) for k in ["SCE", "SEP", "EXSCALE", "ALPHAEN"]}
    out["accounting_check_max_abs"] = float(irf[irf.variable == "E_ACCRES"]["value"].abs().max())
    w = results.irf_wide(irf, "E_EPS_PEW")
    cum = lambda v, h: float(w[v].iloc[:h].sum())
    out["world_energy_price_shock"] = {
        "import_price_impact": float(w["E_LPEMP"].iloc[0]),
        "import_price_after_8q": float(w["E_LPEMP"].iloc[7]),
        "retail_price_impact": float(w["E_LPEP"].iloc[0]),
        "retail_price_after_8q": float(w["E_LPEP"].iloc[7]),
        "consumer_inflation_first_year": cum("E_PHIC", 4),
        "gdp_deflator_inflation_first_year": cum("E_PHI", 4),
        "gdp_growth_impact": float(w["E_GY"].iloc[0]),
        "gdp_growth_first_two_years": cum("E_GY", 8),
        "trade_balance_impact": float(w["E_TBYN"].iloc[0]),
        "energy_imports_impact": float(w["E_EMSN"].iloc[0]),
        "retail_margin_impact": float(w["E_PROFE"].iloc[0]),
        "policy_rate_peak": float(w["E_INOM"].max()),
    }
    s = out["world_energy_price_shock"]
    out["signs_ok"] = bool(s["import_price_impact"] > 0 and s["retail_price_impact"] > 0
                           and s["consumer_inflation_first_year"] > 0 and s["gdp_growth_first_two_years"] < 0
                           and s["trade_balance_impact"] < 0 and s["energy_imports_impact"] > 0
                           and s["retail_margin_impact"] < 0)
    return out


# ====================================================================== tests without estimation
def _energy_cfg(calibration=None, priors=None, start_from="eu27_baseline", name="eu27_energy", **kw):
    from . import pipeline
    return pipeline.RunConfig(name=name, model="quest3e", start_from=start_from, progress=0,
                              calibration=dict(calibration or {}), priors=dict(priors or {}), **kw)


def _solve(cfg, work):
    """Solve the model of ``cfg`` at its starting values in ``work``; nothing is published."""
    from . import pipeline, results
    obs, cal, fixed, _ = pipeline._load_data(cfg)
    init = pipeline._starting_values(cfg)
    work = Path(work)
    if work.exists():
        shutil.rmtree(work)
    text = modfile.build_mod(title=f"{cfg.name}: solution at the starting values",
                             **pipeline._base_mod_args(cfg, cal, fixed, init, obs),
                             stoch_simul=dict(order=1, irf=cfg.irf_horizon, nograph=True, noprint=True),
                             export_vars=list(cfg.decomposition_vars))
    modfile.write_run_files(work, "quest3", text)
    rc, _secs = engine.run_dynare(work, "quest3")
    log = (work / "quest3_console.log").read_text(errors="replace")
    ok = rc == 0 and engine.rank_condition_verified(log)
    return ok, log, (results.load_export(work) if ok else None)


def regression(reference, calibration=None, start_from="eu27_baseline", horizon=40):
    """Compare the solution of quest3e (default calibration unless ``calibration`` is given) with an
    earlier exported solution in the folder ``reference`` (steady state and impulse responses of the
    variables both have). Used after a change of the code that must not change the model."""
    from . import results
    ok, log, ex = _solve(_energy_cfg(calibration, start_from=start_from, irf_horizon=horizon),
                         paths.WORK / "regression")
    if not ok:
        return dict(solved=False, log_tail=log[-1500:])
    ref = results.load_export(reference)
    sa = ref["steady_state"].set_index("variable")["value"]
    sb = ex["steady_state"].set_index("variable")["value"].reindex(sa.index)
    ia = ref["irfs"].set_index(["variable", "shock", "horizon"])["value"]
    ib = ex["irfs"].set_index(["variable", "shock", "horizon"])["value"].reindex(ia.index)
    return dict(solved=True, steady_state_max_abs_diff=float((sa - sb).abs().max()),
                variables_compared=int(sb.notna().sum()), variables_missing=sorted(sb.index[sb.isna()]),
                irf_max_abs_diff=float((ia - ib).abs().max()),
                irf_rows_compared=int(ib.notna().sum()), irf_rows_missing=int(ib.isna().sum()))


def evaluate(cfg, label="evaluate"):
    """Log posterior of ``cfg`` at its starting values on its likelihood sample. One evaluation, no
    optimisation; numbers of different configurations are comparable only as a first indication."""
    from . import pipeline
    obs, cal, fixed, _ = pipeline._load_data(cfg)
    init = pipeline._starting_values(cfg)
    est_obs = pipeline._estimation_data(cfg, obs)
    win = pipeline._window(cfg, obs)
    work = paths.WORK / "evaluate" / label.replace(" ", "_").replace("+", "_")
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    pipeline._write_data(est_obs, work / "data.csv")
    call = dict(datafile="'data.csv'", **win, mode_compute=0, mh_replic=0, nograph=True, cova_compute=0,
                **pipeline._estimation_extras(cfg))
    text = modfile.build_mod(title=f"{cfg.name}: log posterior at the starting values",
                             **pipeline._base_mod_args(cfg, cal, fixed, init, est_obs, win["nobs"]),
                             estimation_calls=[call])
    modfile.write_run_files(work, "quest3", text)
    rc, secs = engine.run_dynare(work, "quest3")
    log = (work / "quest3_console.log").read_text(errors="replace")
    info = engine.parse_log(log)
    return dict(return_code=rc, seconds=round(secs, 1), window=win,
                log_posterior=(info.get("initial_log_posterior") or [None])[0],
                log_tail="" if rc == 0 else log[-1200:])
