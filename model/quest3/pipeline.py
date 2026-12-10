# -*- coding: utf-8 -*-
"""End-to-end pipeline: data -> posterior mode -> smoother on the full sample -> MCMC -> report.

Every step runs Dynare in a local scratch folder (paths.WORK) and copies the model
file, the console log and the flat-file results to PROJECT/runs/<run name>/<step>.
"""
import json
import shutil
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pandas as pd

from . import data_build, engine, modfile, paths, spec

MODNAME = "quest3"


@dataclass
class RunConfig:
    name: str = "eu27_baseline"
    model: str = "quest3"                 # "quest3" = original model, "quest3e" = with energy and pandemic shocks
    data: data_build.DataConfig = field(default_factory=data_build.DataConfig)
    start_from: str = "authors_mode"      # "authors_mode", "prior_mean" or a run name whose mode is reused
    # Dynare optimisers, applied one after another: csminwel (4) gets close quickly, newrat (5)
    # then walks along the flat ridges of the adjustment-cost parameters and returns a
    # positive definite Hessian for the MCMC proposal.
    mode_compute: tuple = (4, 5)
    mode_tolfun: float = 1e-3             # csminwel stops when an iteration gains less than this
    mode_maxiter: int = 1000
    mode_h0_scale: float = 0.0            # >0: csminwel's initial inverse Hessian = scale * prior variance
    newrat_hessian: int = 2               # 2 = outer-product Hessian (positive definite by construction)
    newrat_tolfun: float = 1e-2           # newrat stops when a full sweep gains less than this
    newrat_maxiter: int = 60
    irf_horizon: int = 40
    # A draw budget is not a convergence certificate.
    mh_replic: int = 100000
    mh_nblocks: int = 4
    mh_jscale: float = 0.0               # 0 = tune on the first segment only
    mh_drop: float = 0.5
    mh_tune_target: float = 0.25
    mh_tune_guess: float = 0.1
    mh_tune_maxiter: int = 0              # draws of Dynare's scale tuning; 0 = Dynare's default (200,000)
    seed: int = 20261006
    rhat_limit: float = 1.01
    ess_min: int = 400
    progress: int = 60                    # seconds between status lines while Dynare runs (0 = silent)
    # Last quarter that enters the likelihood. "" = data.est_end (the sample that also fixes trends
    # and means of the data); "end" = last available quarter (full-sample estimation).
    likelihood_end: str = ""
    # Quarters left out of the likelihood in the mode and MCMC steps, e.g. ("2020Q1", "2020Q4").
    # () = the default of the model variant; ("", "") = none.
    likelihood_skip: tuple = ()
    hessian: bool = True                  # False skips the Hessian after the mode search (trial runs)
    # Calibrated parameters of this run that differ from the values of the model variant and of the
    # data set (sensitivity runs), e.g. {"SIGEN": 0.2}
    calibration: dict = field(default_factory=dict)
    # Priors that differ from the defaults: name -> (mean, standard deviation) or
    # (mean, standard deviation, lower bound, upper bound), e.g. {"SE": (0.84, 0.05)}
    priors: dict = field(default_factory=dict)
    decomposition_vars: tuple = ("E_GY", "E_PHI", "E_PHIC", "E_INOM", "E_LYGAP", "E_GC", "E_GI",
                                 "E_LL", "E_TBYN", "E_LER", "E_WRPHI")

    dataset_file: str = ""
    starting_values: dict | None = None
    fixed_shocks: dict = field(default_factory=dict)
    fixed_estimated_shocks: dict = field(default_factory=dict)
    pandemic_values: dict = field(default_factory=dict)
    rate_constants: dict = field(default_factory=dict)

    def to_json(self):
        return json.dumps(asdict(self), indent=1)

    def __post_init__(self):
        import re
        if not re.fullmatch(r'[A-Za-z0-9_-]+', self.name):
            raise ValueError('Run name must contain only letters, digits, underscore or hyphen')
        if self.mh_nblocks < 1 or not 0 <= self.mh_drop < 1 or self.mh_replic < 0:
            raise ValueError('Invalid MCMC configuration')


# The authors ran 2 x 400,000 draws. One draw costs about 0.09 s on a Colab CPU, so that is
# roughly 20 hours; 2 x 100,000 (about 5 hours) is a practical setting for final results.
# Chains can be extended across sessions: step_mcmc(cfg, resume=True, mh_replic=N).
FULL_MCMC = dict(mh_replic=100000, mh_nblocks=4, mh_jscale=0.0)


# ------------------------------------------------------------------ helpers
def run_root(cfg):
    return paths.RUNS / cfg.name


def _work(cfg, step):
    d = paths.WORK / cfg.name / step
    if d.exists():
        if not d.resolve().is_relative_to(paths.WORK.resolve()) or d.resolve() == paths.WORK.resolve():
            raise ValueError(f'Unsafe scratch path: {d}')
        shutil.rmtree(d)
    d.mkdir(parents=True)
    return d


def _publish(cfg, step, work, extra_files=()):
    """Copy the light-weight results of a step to the project folder."""
    dest = run_root(cfg) / step
    dest.mkdir(parents=True, exist_ok=True)
    for f in [f"{MODNAME}.mod", f"{MODNAME}_console.log", "data.csv", "status.json", *extra_files]:
        if (work / f).exists():
            shutil.copy(work / f, dest / Path(f).name)
    if (work / "export").exists():
        shutil.copytree(work / "export", dest / "export", dirs_exist_ok=True)
    mode = work / MODNAME / "Output" / f"{MODNAME}_mode.mat"
    if mode.exists():
        shutil.copy(mode, dest / "mode.mat")
    return dest


def _status(work, **kw):
    (work / "status.json").write_text(json.dumps(kw, indent=1, default=str))


def _ms(cfg):
    """Specification of the model variant of this run (see spec.model_spec)."""
    ms = spec.model_spec(cfg.model)
    fixed_parameters = {
        p[0]: cfg.calibration[p[0]]
        for p in ms["priors"]
        if p[1] == "param" and p[0] in cfg.calibration
    }
    if fixed_parameters:
        ms["calibration"] = {**ms["calibration"], **fixed_parameters}
        ms["priors"] = [p for p in ms["priors"] if p[0] not in fixed_parameters]
    is_mu = float(cfg.calibration.get("MUFLAG", 0)) == 1.0
    if is_mu:
        from . import spec_energy
        excl_p = set(spec_energy.MU_EXCLUDED_PRIORS)
        excl_o = set(spec_energy.MU_EXCLUDED_OBSERVABLES)
        ms["priors"] = [p for p in ms["priors"] if p[0] not in excl_p]
        ms["observables"] = [o for o in ms["observables"] if o not in excl_o]
    fixed_shocks = cfg.fixed_estimated_shocks
    if fixed_shocks:
        active_shocks = {p[0] for p in ms["priors"] if p[1] == "stderr"}
        invalid = fixed_shocks.keys() - active_shocks
        if invalid:
            raise ValueError(f"RunConfig.fixed_estimated_shocks: not an estimated shock: {sorted(invalid)}")
        if any(not (0 <= float(value) < float("inf")) for value in fixed_shocks.values()):
            raise ValueError("Fixed shock standard deviations must be finite and nonnegative.")
        ms["priors"] = [p for p in ms["priors"] if p[0] not in fixed_shocks]
    if cfg.priors:
        active_priors = {p[0] for p in ms["priors"]}
        # Allow shared prior dicts to contain inactive MU parameters without erroring
        eff_priors = {k: v for k, v in cfg.priors.items()
                      if k not in fixed_parameters and k not in fixed_shocks and (not is_mu or k in active_priors)}
        unknown = set(eff_priors) - active_priors
        if unknown:
            raise ValueError(f"RunConfig.priors: not an estimated parameter: {sorted(unknown)}")
        wrong = sorted(k for k, v in eff_priors.items() if len(v) not in (2, 4))
        if wrong:
            raise ValueError(f"RunConfig.priors: give (mean, std) or (mean, std, lower, upper) for {wrong}")
        new = {k: tuple(v) + (None, None)[len(v) - 2:] for k, v in eff_priors.items()}   # pad to four
        ms["priors"] = [p if p[0] not in new else
                        (p[0], p[1], p[2], new[p[0]][0], new[p[0]][1],
                         p[5] if new[p[0]][2] is None else new[p[0]][2],
                         p[6] if new[p[0]][3] is None else new[p[0]][3]) for p in ms["priors"]]
    return ms


def _starting_values(cfg):
    """Starting values of all estimated parameters of the model variant."""
    if cfg.starting_values is not None:
        return cfg.starting_values.copy()
    ms = _ms(cfg)
    prior_means = {p[0]: p[3] for p in ms["priors"]}
    if cfg.start_from == "authors_mode":
        start = dict(spec.REFERENCE_MODE_EA2009)
    elif cfg.start_from == "prior_mean":
        start = dict(prior_means)
    else:
        est = paths.RUNS / cfg.start_from / "mode" / "export" / "estimates.csv"
        e = pd.read_csv(est)
        start = e[e.statistic == "posterior_mode"].set_index("name")["value"].to_dict()
    start.update({k: v for k, v in ms["init"].items() if k not in start})
    # parameters of the variant that the starting point does not cover start at the prior mean
    return {name: start.get(name, prior_means[name]) for name in prior_means}


def _data_cfg(cfg):
    """Data configuration, with the energy series switched on when the model needs them."""
    from dataclasses import replace
    return replace(cfg.data, energy=True) if _ms(cfg)["energy_data"] else cfg.data


def dataset_dir(cfg):
    if cfg.dataset_file:
        return Path(cfg.dataset_file)
    return paths.DATA / "reference" / f"{_data_cfg(cfg).tag()}.xlsx"


# ------------------------------------------------------------------ steps
def step_data(cfg, refresh=False):
    """Download, transform and store the data set; returns its folder."""
    paths.ensure()
    out = dataset_dir(cfg)
    if cfg.dataset_file:
        if not out.is_file():
            raise FileNotFoundError(f"Country workbook missing: {out}. Run 1_download_cee_data.py.")
        if refresh:
            raise ValueError("Refresh country workbooks with 1_download_cee_data.py.")
        return out
    if out.is_file() and not refresh:
        return out
    obs, cal, fixed, extra = data_build.build(_data_cfg(cfg))
    data_build.save_workbook(obs, cal, fixed, extra, out)
    return out


def _load_data(cfg):
    """Observables in the order the model variant expects, calibration and fixed shocks."""
    ms = _ms(cfg)
    obs, cal, fixed, extra = data_build.load(step_data(cfg))
    if ms["observable_map"]:
        en = extra["energy"].reindex(obs.index)
        for model_name, (table, column) in ms["observable_map"].items():
            obs[model_name] = obs[column] if table == "base" else en[column]
    pan = ms["pandemic"]
    if pan and pan.get("window_only"):
        outside = (obs.index < pd.Period(pan["start"], "Q")) | (obs.index > pd.Period(pan["end"], "Q"))
        obs.loc[outside, pan["window_only"]] = float("nan")
    obs = obs[ms["observables"]]
    if cfg.rate_constants:
        info = extra["info"]
        previous = info.get("rate_constants", {})
        for name, value in cfg.rate_constants.items():
            if name in obs.columns:
                obs[name] = obs[name] + previous.get(name, 0.0) - value
        info["rate_constants"] = {**previous, **cfg.rate_constants}
    cal.update(ms["calibration"])
    fixed = dict(fixed, **ms.get("fixed_shocks", {}))
    if ms["calibrate"] is not None:
        res = ms["calibrate"](obs, extra, cal)
        cal.update(res["calibration"])
        fixed.update(res.get("fixed_shocks", {}))
        obs.attrs["pandemic_values"] = res.get("pandemic_values", {})
    fixed.update(cfg.fixed_shocks)
    if cfg.pandemic_values:
        obs.attrs["pandemic_values"] = {
            **obs.attrs.get("pandemic_values", {}), **cfg.pandemic_values,
        }
    # a shock whose standard deviation is estimated in this variant is not fixed
    estimated = {p[0] for p in ms["priors"] if p[1] == "stderr"}
    fixed = {k: v for k, v in fixed.items() if k not in estimated}
    fixed.update(cfg.fixed_estimated_shocks)
    if float(cfg.calibration.get("MUFLAG", 0)) == 1.0:
        fixed["E_EPS_M"] = 0
    if cfg.calibration:
        over = {k: v if isinstance(v, str) else repr(float(v)) for k, v in cfg.calibration.items()}
        unknown = set(over) - set(cal)
        if unknown:
            raise ValueError(f"RunConfig.calibration: not a calibrated parameter of {cfg.model}: {sorted(unknown)}")
        cal.update(over)
    if ms.get("check_calibration"):
        ms["check_calibration"](cal, ms["priors"], extra)
    return obs, cal, fixed, extra


def _write_data(obs, path):
    """Data file for Dynare; missing observations are written as NaN."""
    obs.to_csv(path, index=False, float_format="%.12g", na_rep="NaN")


def _pandemic_block(cfg, obs):
    """heteroskedastic_shocks block: the pandemic shocks have their calibrated standard
    deviation inside the window and zero outside (their baseline stderr is 0).

    Periods are rows of the data file, computed from the index of the data set.
    """
    pan = _ms(cfg)["pandemic"]
    values = obs.attrs.get("pandemic_values", {}) if obs is not None else {}
    if not pan or not values:
        return ""
    idx = obs.index
    first = int((idx < pd.Period(pan["start"], "Q")).sum()) + 1      # first row of the window
    last = int((idx <= pd.Period(pan["end"], "Q")).sum())            # last row of the window
    lines = ["heteroskedastic_shocks;"]
    for shock, value in values.items():
        lines.append(f"var {shock}; periods {first}:{last}; values {value};")
    lines += ["end;", ""]
    return "\n".join(lines)


def _estimation_data(cfg, obs):
    """Data for the estimation steps: the quarters of ``likelihood_skip`` are set to missing
    for every observable (the smoother step uses the complete data)."""
    skip = cfg.likelihood_skip or _ms(cfg).get("likelihood_skip", ())
    if not skip or not skip[0]:
        return obs
    out = obs.copy()
    out.attrs = dict(obs.attrs)
    rows = (out.index >= pd.Period(skip[0], "Q")) & (out.index <= pd.Period(skip[1], "Q"))
    out.loc[rows, :] = float("nan")
    return out


def _window(cfg, obs):
    """Dynare first_obs / presample / nobs of the likelihood sample of this run."""
    if cfg.likelihood_end == "end":
        return data_build.estimation_window(obs, cfg.data, through_end=True)
    if cfg.likelihood_end:
        from dataclasses import replace
        return data_build.estimation_window(obs, replace(cfg.data, est_end=cfg.likelihood_end))
    return data_build.estimation_window(obs, cfg.data)


def _estimation_extras(cfg):
    return {"heteroskedastic_filter": True} if _ms(cfg)["pandemic"] else {}


def _observables_used(cfg, obs, nobs=None):
    """Observables with at least one non-missing value in the rows that are used (an all-missing
    column, e.g. the hours wedge in a sample that ends before the pandemic window, is dropped)."""
    data = obs if nobs is None else obs.iloc[:nobs]
    return [c for c in _ms(cfg)["observables"] if c in data and data[c].notna().any()]


def _base_mod_args(cfg, cal, fixed, init, obs=None, nobs=None):
    ms = _ms(cfg)
    all_shocks = {p[0] for p in spec.model_spec(cfg.model)["priors"] if p[1] == "stderr"}
    structural = {k: v for k, v in init.items() if k not in all_shocks and k not in cal}
    return dict(calibration=cal, init_estimated=structural, fixed_shocks=fixed, prior_init=init,
                priors=ms["priors"], variant=ms["variant"],
                observables=_observables_used(cfg, obs, nobs) if obs is not None else ms["observables"],
                extra_blocks=_pandemic_block(cfg, obs) if obs is not None else "")


def _check_mod(cfg, obs, cal, fixed, init):
    return modfile.build_mod(
        title=f"{cfg.name}: solution at the starting values",
        **_base_mod_args(cfg, cal, fixed, init, obs),
        stoch_simul=dict(order=1, irf=cfg.irf_horizon, nograph=True, noprint=True),
        export_vars=list(cfg.decomposition_vars))


def step_check(cfg, prepared=None):
    """Solve the model at the starting values (steady state, Blanchard-Kahn, IRFs). Fast."""
    work = _work(cfg, "check")
    if prepared is None:
        obs, cal, fixed, _ = _load_data(cfg)
        modfile.write_run_files(work, MODNAME, _check_mod(cfg, obs, cal, fixed, _starting_values(cfg)))
    else:
        shutil.copytree(prepared, work, dirs_exist_ok=True)
    rc, secs = engine.run_dynare(work, MODNAME, progress=cfg.progress)
    log = (work / f"{MODNAME}_console.log").read_text(errors="replace")
    ok = rc == 0 and engine.rank_condition_verified(log)
    _status(work, step="check", return_code=rc, seconds=round(secs, 1), ok=ok)
    _publish(cfg, "check", work)
    return dict(ok=ok, return_code=rc, seconds=round(secs, 1), log_tail=log[-1500:] if not ok else "")


def _published_mode(cfg):
    """Posterior mode stored by an earlier step_mode: (path of mode.mat, dict of values)."""
    mode_mat = run_root(cfg) / "mode" / "mode.mat"
    est = run_root(cfg) / "mode" / "export" / "estimates.csv"
    if not (mode_mat.exists() and est.exists()):
        raise FileNotFoundError("Run step_mode first (no published mode).")
    stored = run_root(cfg) / "mode" / "run_config.json"
    if stored.exists():
        # the smoother, the MCMC and the report must use the specification the mode was found with
        old, new = json.loads(stored.read_text()), json.loads(cfg.to_json())
        for c in (old, new):
            # options added later count as switched off in configurations stored before them
            c["data"] = {k: v for k, v in c.get("data", {}).items()
                         if k != "max_age_days" and not (k == "rate_constant" and not v)}
        diff = [k for k in ("model", "data", "calibration", "priors", "likelihood_end", "likelihood_skip")
                if old.get(k) != new.get(k)]
        if old.get("fixed_estimated_shocks", {}) != new.get("fixed_estimated_shocks", {}):
            diff.append("fixed_estimated_shocks")
        if diff:
            raise ValueError(f"The published mode of {cfg.name} was found with another specification; "
                             f"these settings of RunConfig differ: {diff} (see {stored})")
    e = pd.read_csv(est)
    return mode_mat, e[e.statistic == "posterior_mode"].set_index("name")["value"].to_dict()


def _optim_options(cfg, mc):
    if mc == 4:
        opt = f"'MaxIter',{cfg.mode_maxiter},'TolFun',{cfg.mode_tolfun}"
        if cfg.mode_h0_scale:
            # initial inverse Hessian of csminwel = scale * prior variance. The expression is
            # evaluated inside Dynare, where prior_information.p2 holds the prior standard
            # deviations; it must not end with a bracket, hence the trailing *1.
            opt += f",'InitialInverseHessian','{cfg.mode_h0_scale}*diag(prior_information.p2.^2)*1'"
        return f"({opt})"
    if mc == 5:
        return (f"('Hessian',{cfg.newrat_hessian},'TolFun',{cfg.newrat_tolfun},"
                f"'MaxIter',{cfg.newrat_maxiter})")
    return None


def _mode_inputs(cfg, obs, cal, fixed, init, sequence, resume=False):
    est_obs = _estimation_data(cfg, obs)
    win = _window(cfg, obs)
    calls = []
    for i, mc in enumerate(sequence):
        last = i == len(sequence) - 1
        call = dict(datafile="'data.csv'", **win, mode_compute=mc, mh_replic=0, nograph=True,
                    **_estimation_extras(cfg))
        opt = _optim_options(cfg, mc)
        if opt:
            call["optim"] = opt
        if i > 0:
            call["mode_file"] = f"'{MODNAME}/Output/{MODNAME}_mode'"
        elif resume:
            call["mode_file"] = "mode_start"
        if last:
            call["smoother"] = True
        if not last or not cfg.hessian:
            call["cova_compute"] = 0          # the Hessian is needed only at the final mode
        else:
            # Dynare keeps the options of one estimation command for the next ones: without this
            # line the cova_compute=0 of the earlier optimisers carries over to the last call, and
            # Dynare then skips the final Hessian (for newrat: the outer-product Hessian recomputed
            # with the univariate filter), prints no standard errors and leaves in the mode file
            # the rough Hessian of the newrat iterations, which the MCMC uses as its proposal.
            call["cova_compute"] = 1
        calls.append(call)
    text = modfile.build_mod(
        title=f"{cfg.name}: posterior mode, {cfg.data.geo}, likelihood {cfg.data.est_start}-{obs.index[win['nobs'] - 1]}",
        **_base_mod_args(cfg, cal, fixed, init, est_obs, win["nobs"]), estimation_calls=calls,
        stoch_simul=dict(order=1, irf=cfg.irf_horizon, nograph=True, noprint=True),
        export_vars=list(cfg.decomposition_vars))
    return text, est_obs, win


def prepare_estimation(cfg, directory):
    """Generate the check and mode inputs before launching Dynare."""
    obs, cal, fixed, _ = _load_data(cfg)
    init = _starting_values(cfg)
    check = directory / "check"
    mode = directory / "mode"
    check.mkdir(parents=True, exist_ok=True)
    mode.mkdir(parents=True, exist_ok=True)
    modfile.write_run_files(check, MODNAME, _check_mod(cfg, obs, cal, fixed, init))
    text, est_obs, win = _mode_inputs(cfg, obs, cal, fixed, init, cfg.mode_compute)
    modfile.write_run_files(mode, MODNAME, text)
    _write_data(est_obs, mode / "data.csv")
    (mode / "window.json").write_text(json.dumps(win), encoding="utf-8")


def step_mode(cfg, resume=False, mode_compute=None, prepared=None):
    """Posterior mode on the estimation sample, then IRFs at the mode.

    ``cfg.mode_compute`` lists Dynare optimisers that are applied one after another, each
    starting where the previous one stopped; the Hessian is computed only after the last.
    With ``resume`` the search starts from the mode published by an earlier call (use it
    to refine a mode with another optimiser: ``step_mode(cfg, resume=True, mode_compute=(5,))``).
    """
    if prepared is not None and (resume or mode_compute is not None):
        raise ValueError("A prepared mode run uses the optimizers specified in its bundle.")
    sequence = tuple(mode_compute or cfg.mode_compute)
    start_file = None
    if resume:
        start_file, init = _published_mode(cfg)
        tmp = paths.WORK / cfg.name / "mode_start.mat"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(start_file, tmp)
    else:
        init = _starting_values(cfg)
    work = _work(cfg, "mode")
    if resume:
        shutil.move(str(tmp), work / "mode_start.mat")
    if prepared is None:
        obs, cal, fixed, _ = _load_data(cfg)
        text, est_obs, win = _mode_inputs(cfg, obs, cal, fixed, init, sequence, resume)
        _write_data(est_obs, work / "data.csv")
        modfile.write_run_files(work, MODNAME, text)
    else:
        shutil.copytree(prepared, work, dirs_exist_ok=True)
        win = json.loads((prepared / "window.json").read_text(encoding="utf-8"))
    (work / "run_config.json").write_text(cfg.to_json())
    _status(work, step="mode", state="running", started=time.strftime("%Y-%m-%d %H:%M:%S"))
    rc, secs = engine.run_dynare(work, MODNAME, progress=cfg.progress)
    log = (work / f"{MODNAME}_console.log").read_text(errors="replace")
    info = engine.parse_log(log)
    import numpy as np
    import scipy.io as sio
    mode_path = work / MODNAME / 'Output' / f'{MODNAME}_mode.mat'
    hh = sio.loadmat(mode_path).get('hh') if mode_path.exists() else None
    hessian_ok = bool(hh is not None and np.isfinite(hh).all()
                      and np.linalg.eigvalsh((hh + hh.T) / 2).min() > 0)
    _status(work, step="mode", state="done" if rc == 0 else "failed", return_code=rc,
            seconds=round(secs, 1), log=info, window=win, optimisers=list(sequence),
            hessian_positive_definite=hessian_ok)
    # a failed refinement must not wipe out the mode published earlier
    dest = _publish(cfg, "mode" if rc == 0 else "mode_failed", work, extra_files=("run_config.json",))
    return dict(return_code=rc, seconds=round(secs, 1), log=info, published=str(dest),
                hessian_positive_definite=hessian_ok)


def _proposal_mode_file(src, dst, priors):
    """Copy a mode file for the MCMC; if its Hessian is not positive definite, repair it.

    Directions with non-positive curvature (parameters the data hardly identify) get the
    curvature implied by the prior variance, so that the proposal covariance exists.
    Returns the number of repaired directions.
    """
    import numpy as np
    import scipy.io as sio
    m = sio.loadmat(src, squeeze_me=True)
    hh = np.asarray(m["hh"], dtype=float)
    hh = (hh + hh.T) / 2
    w, V = np.linalg.eigh(hh)
    names = [str(n).strip() for n in np.atleast_1d(m["parameter_names"])]
    prior_std = {p[0]: p[4] for p in priors}
    prior_prec = np.diag([1.0 / prior_std[n.removeprefix("stderr ")] ** 2 for n in names])
    floor = np.einsum("ik,ij,jk->k", V, prior_prec, V)      # prior curvature along each eigenvector
    bad = w <= 0
    # Dynare 7 names shock deviations "stderr E_EPS_C", Dynare 6 only "E_EPS_C"
    version = engine.dynare_version()
    rename = version is not None and version[0] < 7 and any(n.startswith("stderr ") for n in names)
    if not bad.any() and not rename:
        shutil.copy(src, dst)
        return 0
    w2 = np.where(bad, floor, w)
    hh2 = (V * w2) @ V.T
    if rename:
        names = [n.removeprefix("stderr ") for n in names]
    names = np.array(names, dtype=object)
    sio.savemat(dst, {"xparam1": np.asarray(m["xparam1"], dtype=float).reshape(-1, 1),
                      "hh": (hh2 + hh2.T) / 2, "parameter_names": names.reshape(-1, 1),
                      "fval": float(m.get("fval", np.nan))})
    return int(bad.sum())


def _has_hessian(mode_mat):
    """True if the mode file holds a Hessian (it does not after a mode search with hessian=False)."""
    import numpy as np
    import scipy.io as sio
    hh = sio.loadmat(mode_mat).get("hh")
    return hh is not None and np.size(hh) > 0 and bool(np.isfinite(hh).all())


def _md5(path):
    import hashlib
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def step_done(cfg, step):
    """True if ``step`` ("mode", "smooth" or "mcmc") is finished for this specification.

    mode   : found with the optimisers of ``cfg`` and, unless cfg.hessian is False, with a Hessian
    smooth : computed at the published mode
    mcmc   : computed at the published mode with at least cfg.mh_replic draws per chain
    A mode found with another model, sample, calibration or priors does not count.
    """
    status = run_root(cfg) / step / "status.json"
    if not status.exists():
        return False
    st = json.loads(status.read_text())
    if st.get("return_code") != 0:
        return False
    try:
        mode_mat, _ = _published_mode(cfg)
    except (FileNotFoundError, ValueError):
        return False
    if step == "mode":
        return (list(st.get("optimisers", [])) == list(cfg.mode_compute)
                and (not cfg.hessian or _has_hessian(mode_mat)))
    if st.get("mode_md5") != _md5(mode_mat):
        return False
    if step == "mcmc":
        diag = st.get("chains") or {}
        return (diag.get("draws_per_chain", 0) >= cfg.mh_replic
                and diag.get("chains") == cfg.mh_nblocks
                and diag.get("converged") is True)
    return True


def step_smooth(cfg):
    """Smoother and historical shock decomposition on the full sample at the posterior mode."""
    obs, cal, fixed, _ = _load_data(cfg)
    mode_mat, mode_vals = _published_mode(cfg)
    init = {**_starting_values(cfg), **mode_vals}
    work = _work(cfg, "smooth")
    _write_data(obs, work / "data.csv")
    shutil.copy(mode_mat, work / "mode_start.mat")
    win = data_build.estimation_window(obs, cfg.data, through_end=True)
    call = dict(datafile="'data.csv'", **win, mode_compute=0, mode_file="mode_start", mh_replic=0,
                nograph=True, smoother=True, **_estimation_extras(cfg))
    if not _has_hessian(mode_mat):
        call["cova_compute"] = 0              # mode of a trial run (hessian=False): no standard errors to print
    text = modfile.build_mod(
        title=f"{cfg.name}: smoother on {obs.index[0]}-{obs.index[-1]} at the posterior mode",
        **_base_mod_args(cfg, cal, fixed, init, obs, win["nobs"]), estimation_calls=[call],
        shock_decomposition=list(cfg.decomposition_vars),
        export_vars=list(cfg.decomposition_vars))
    modfile.write_run_files(work, MODNAME, text)
    rc, secs = engine.run_dynare(work, MODNAME, progress=cfg.progress)
    log = (work / f"{MODNAME}_console.log").read_text(errors="replace")
    _status(work, step="smooth", state="done" if rc == 0 else "failed", return_code=rc,
            seconds=round(secs, 1), log=engine.parse_log(log), window=win, mode_md5=_md5(mode_mat))
    dest = _publish(cfg, "smooth", work)
    return dict(return_code=rc, seconds=round(secs, 1), published=str(dest))


def _draws_by_chain(mdir):
    """Stored draws of a metropolis folder: one array (draws x parameters) per chain, in chain order."""
    import numpy as np
    import scipy.io as sio
    chains = {}
    for f in sorted(Path(mdir).glob(f"{MODNAME}_mh*_blck*.mat"),
                    key=lambda q: int(q.stem.split("_mh")[1].split("_blck")[0])):
        blk = int(f.stem.split("_blck")[1])
        chains.setdefault(blk, []).append(np.atleast_2d(sio.loadmat(f)["x2"]))
    return [np.vstack(v) for _, v in sorted(chains.items())]


def _chain_diagnostics(work, cfg, mdir=None):
    """Compute modern diagnostics from all stored draws; never accept missing chains.

    The draws are read from ``mdir`` (default: the metropolis folder of the Dynare run in ``work``);
    the parameter names from work/mode_start.mat, and the tables are written to work/export."""
    import numpy as np
    import scipy.io as sio
    draws = _draws_by_chain(mdir or work / MODNAME / "metropolis")
    if not draws:
        return None
    if len(draws) != cfg.mh_nblocks or len({len(d) for d in draws}) != 1:
        raise ValueError('Missing chains or unequal chain lengths')
    n = min(len(d) for d in draws)
    keep = [d[int(cfg.mh_drop * n):n] for d in draws]
    mode = sio.loadmat(work / "mode_start.mat", squeeze_me=True)
    names = [str(n).strip() for n in np.atleast_1d(mode["parameter_names"])]
    from .diagnostics import summarize, trace_plot
    kept = np.stack(keep)
    out, summary = summarize(kept, names, cfg.rhat_limit, cfg.ess_min)
    (work / "export").mkdir(exist_ok=True)
    out.to_csv(work / "export" / "mcmc_diagnostics.csv")
    worst = out.sort_values('rhat', ascending=False, na_position='first').head(8).index.tolist()
    trace_plot(kept[:, :, [names.index(v) for v in worst]], worst, work / 'export' / 'trace_worst.png')
    return dict(draws_per_chain=int(n), **summary)


def _write_proposal(cov, dst):
    """Store a proposal covariance for Dynare's ``mcmc_jumping_covariance`` option.

    Dynare 6 treats the matrix it loads as a Hessian and inverts it
    (utilities/estimation/set_mcmc_jumping_covariance.m), so the inverse is stored.
    """
    import numpy as np
    import scipy.io as sio
    cov = np.asarray(cov, dtype=float)
    cov = (cov + cov.T) / 2
    np.linalg.cholesky(cov)                  # raises if the covariance is not positive definite
    sio.savemat(dst, {"jumping_covariance": np.linalg.inv(cov)})


def step_mcmc(cfg, resume=False, mh_replic=None, proposal_cov=None, bayesian_irf=True):
    """Metropolis-Hastings from the posterior mode; posterior moments and Bayesian IRFs.

    ``resume=True`` keeps the draws of an earlier call: with ``mh_replic=0`` only the
    posterior statistics are recomputed, with a positive ``mh_replic`` the chains are
    extended by that many draws. The draws are stored with the run on Drive, so a chain
    can be continued in a later Colab session.
    ``proposal_cov`` (parameters x parameters, in the order of the mode file) replaces the
    inverse Hessian as the covariance of the random-walk proposal of new chains, e.g. the
    covariance of the draws of a pilot run; resumed chains keep the proposal they were
    started with. ``bayesian_irf=False`` skips the posterior IRFs (pilot runs, pieces).
    """
    if resume and proposal_cov is not None:
        raise ValueError("A resumed chain keeps its proposal; start new chains to change it")
    obs, cal, fixed, _ = _load_data(cfg)
    mode_mat, mode_vals = _published_mode(cfg)
    init = {**_starting_values(cfg), **mode_vals}
    if not _has_hessian(mode_mat):
        raise ValueError("The published mode has no Hessian (it was found with hessian=False); run "
                         "step_mode(cfg, resume=True, mode_compute=(5,)) with cfg.hessian = True first.")
    replic = cfg.mh_replic if mh_replic is None else mh_replic
    work = paths.WORK / cfg.name / "mcmc"
    stored = run_root(cfg) / "mcmc" / "metropolis"
    if resume:
        status_file = run_root(cfg) / 'mcmc' / 'status.json'
        if not status_file.exists():
            raise ValueError('Cannot resume without published sampler status')
        previous = json.loads(status_file.read_text())
        if previous.get('mode_md5') != _md5(mode_mat) or (previous.get('chains') or {}).get('chains') != cfg.mh_nblocks:
            raise ValueError('Cannot resume with a different mode or number of chains')
        work.mkdir(parents=True, exist_ok=True)
        local = work / MODNAME / "metropolis"
        if not local.exists() and stored.exists():
            shutil.copytree(stored, local)
        if not local.exists():
            raise FileNotFoundError("No stored draws to resume from; run step_mcmc(cfg) first.")
    else:
        work = _work(cfg, "mcmc")
    est_obs = _estimation_data(cfg, obs)
    _write_data(est_obs, work / "data.csv")
    repaired = _proposal_mode_file(mode_mat, work / "mode_start.mat", _ms(cfg)["priors"])
    win = _window(cfg, obs)
    call = dict(datafile="'data.csv'", **win, mode_compute=0, mode_file="mode_start",
                mh_replic=replic, mh_nblocks=cfg.mh_nblocks, mh_drop=cfg.mh_drop,
                bayesian_irf=bayesian_irf, irf=cfg.irf_horizon, nograph=True, nodiagnostic=True,
                _varlist=" ".join(_ms(cfg)["irf_variables"]), **_estimation_extras(cfg))
    if proposal_cov is not None:
        _write_proposal(proposal_cov, work / "proposal.mat")
        call["mcmc_jumping_covariance"] = "proposal"
    if resume:
        call["load_mh_file"] = True
    if resume:
        pass  # Dynare restores the stored proposal; do not retune retained chains.
    elif cfg.mh_jscale:
        call["mh_jscale"] = cfg.mh_jscale
    else:
        call["mh_tune_jscale"] = cfg.mh_tune_target
        call["mh_tune_guess"] = cfg.mh_tune_guess
    # the tuning stops only after five steps of 1,000 draws within 0.02 of the target, which the noise
    # of the acceptance rate can delay up to Dynare's limit of 200,000 draws; a smaller limit caps it
    pre = (f"options_.mh_tune_jscale.maxiter = {int(cfg.mh_tune_maxiter)};"
           if "mh_tune_jscale" in call and cfg.mh_tune_maxiter else "")
    # Dynare starts the chains from draws around the mode (mh_init_scale_factor times the jump scale,
    # 2 by default). If no valid starting value is found, the step is repeated with draws closer to the mode.
    for init_scale in (None, 0.5, 0.1):
        if init_scale is not None:
            call["mh_init_scale_factor"] = init_scale
        text = modfile.build_mod(
            title=f"{cfg.name}: MCMC, {cfg.mh_nblocks} chains, {replic} new draws each",
            **_base_mod_args(cfg, cal, fixed, init, est_obs, win["nobs"]), estimation_calls=[call],
            export_vars=list(cfg.decomposition_vars), seed=None if resume else cfg.seed,
            pre_estimation=pre)
        modfile.write_run_files(work, MODNAME, text)
        _status(work, step="mcmc", state="running", started=time.strftime("%Y-%m-%d %H:%M:%S"))
        rc, secs = engine.run_dynare(work, MODNAME, progress=cfg.progress)
        log = (work / f"{MODNAME}_console.log").read_text(errors="replace")
        if rc == 0 or "unable to find a starting value" not in log:
            break
        print(f"MCMC: no valid starting values with mh_init_scale_factor = {init_scale or 2}; trying a smaller one",
              flush=True)
    info = engine.parse_log(log)
    info["mh_init_scale_factor"] = init_scale or 2
    if rc == 0 and cfg.mh_nblocks == 1:
        # one chain of step_mcmc_parallel: R-hat needs several chains and is computed after the merge
        n = len(_draws_by_chain(work / MODNAME / "metropolis")[0])
        diag = dict(chains=1, draws_per_chain=n, converged=False)
    else:
        diag = _chain_diagnostics(work, cfg) if rc == 0 else None
    _status(work, step="mcmc", state=("done" if diag and diag.get("converged") else "not_converged") if rc == 0 else "failed", return_code=rc,
            seconds=round(secs, 1), log=info, window=win, chains=diag,
            hessian_directions_repaired=repaired, mode_md5=_md5(mode_mat),
            proposal="draws" if proposal_cov is not None else ("stored" if resume else "hessian"))
    (work / "run_config.json").write_text(cfg.to_json())
    dest = _publish(cfg, "mcmc" if rc == 0 else "mcmc_failed", work, extra_files=("run_config.json",))
    local = work / MODNAME / "metropolis"
    if rc == 0 and local.exists():
        # Always preserve draws; skip Dynare's temporary per-draw IRF scratch files (~235 MB/run).
        shutil.copytree(local, dest / "metropolis",
                        ignore=shutil.ignore_patterns("*_irf_dsge*.mat", "*_IRF_DSGEs*.mat", "*_param_irf*.mat"))
    return dict(return_code=rc, seconds=round(secs, 1), published=str(dest), chains=diag,
                hessian_directions_repaired=repaired, log=info)


def chain_runs(cfg):
    """Single-chain runs <name>_chain<k> that sample the cfg.mh_nblocks chains of ``cfg`` in parallel."""
    from dataclasses import replace
    return [replace(cfg, name=f"{cfg.name}_chain{k}", mh_nblocks=1, seed=cfg.seed + 1000 * k)
            for k in range(1, cfg.mh_nblocks + 1)]


def _sample_chain(run, resume, mh_replic, proposal_cov, delay=0):
    """One chain of step_mcmc_parallel, at module level so that it can run in a separate process.
    ``delay`` seconds of waiting keep the MATLAB instances of the chains from starting at the same moment."""
    time.sleep(delay)
    return step_mcmc(run, resume=resume, mh_replic=mh_replic, proposal_cov=proposal_cov, bayesian_irf=False)


def step_mcmc_parallel(cfg, resume=False, mh_replic=None, proposal_cov=None):
    """step_mcmc with each of the cfg.mh_nblocks chains in its own Dynare process, run at the same time.

    Each chain is a single-chain run <name>_chain<k> (see chain_runs) with its own seed and a copy
    of the published mode of ``cfg``, sampled by its own Python process (the numerical libraries are
    not used from several threads at once); Dynare draws its starting point around the mode as for any
    chain. After the runs, their draws are merged into run_root(cfg)/mcmc/metropolis as one sampler
    with cfg.mh_nblocks chains, the diagnostics are computed on the merged chains, and
    step_mcmc(cfg, resume=True, mh_replic=0) computes the posterior statistics and IRFs from them.
    ``resume=True`` extends every chain run by ``mh_replic`` draws and merges again. Each chain tunes
    its own scale unless cfg.mh_jscale is set, so a common scale requires cfg.mh_jscale.
    """
    from concurrent.futures import ProcessPoolExecutor
    mode_mat, _ = _published_mode(cfg)
    runs = chain_runs(cfg)
    for r in runs:
        root = run_root(r)
        if resume:
            if not (root / "mcmc" / "status.json").exists():
                raise FileNotFoundError(f"No chain to extend in {root}")
            continue
        if root.exists():
            raise FileExistsError(f"Chain run exists; use a new run name or resume=True: {root}")
        root.mkdir(parents=True)
        shutil.copytree(run_root(cfg) / "mode", root / "mode")
        (root / "run_config.json").write_text(r.to_json())
    with ProcessPoolExecutor(len(runs)) as pool:
        futures = [pool.submit(_sample_chain, r, resume, mh_replic, proposal_cov, 20 * k)
                   for k, r in enumerate(runs)]
        outs = [f.result() for f in futures]
    failed = [r.name for r, o in zip(runs, outs) if o["return_code"] != 0]
    seconds = round(max(o["seconds"] for o in outs), 1)
    if failed:
        return dict(return_code=1, seconds=seconds, failed_chains=failed, chain_results=outs)
    dest = run_root(cfg) / "mcmc"
    if dest.exists():
        if not dest.resolve().is_relative_to(paths.RUNS.resolve()):
            raise ValueError(f"Unsafe publish path: {dest}")
        shutil.rmtree(dest)
    mdir = dest / "metropolis"
    mdir.mkdir(parents=True)
    # step_mcmc(cfg, resume=True) reuses local draws when they exist; they are older than the merge
    stale = paths.WORK / cfg.name / "mcmc"
    if stale.exists() and stale.resolve().is_relative_to(paths.WORK.resolve()):
        shutil.rmtree(stale)
    src = ", ".join("'" + (run_root(r) / "mcmc" / "metropolis").resolve().as_posix().replace("'", "''") + "'"
                    for r in runs)
    helper = modfile.DYNARE_DIR.resolve().as_posix().replace("'", "''")
    rc = engine.run_matlab(dest, f"addpath('{helper}'); merge_mh_chains({{{src}}}, "
                                 f"'{mdir.resolve().as_posix()}', '{MODNAME}');", log_name="merge_console.log")
    if rc != 0:
        return dict(return_code=rc, seconds=seconds, error="merging the chains failed, see "
                    + str(dest / "merge_console.log"), chain_results=outs)
    repaired = _proposal_mode_file(mode_mat, dest / "mode_start.mat", _ms(cfg)["priors"])
    diag = _chain_diagnostics(dest, cfg, mdir=mdir)
    logs = [o.get("log") or {} for o in outs]
    info = dict(acceptance_ratio_by_chain={str(k): (lg.get("acceptance_ratio_by_chain") or {}).get("1")
                                           for k, lg in enumerate(logs, start=1)},
                mh_jscale_by_chain=[lg.get("mh_jscale", cfg.mh_jscale or None) for lg in logs])
    first = json.loads((run_root(runs[0]) / "mcmc" / "status.json").read_text())
    _status(dest, step="mcmc", state="done" if diag and diag.get("converged") else "not_converged",
            return_code=0, seconds=seconds, log=info, window=first.get("window"), chains=diag,
            hessian_directions_repaired=repaired, mode_md5=_md5(mode_mat), proposal=first.get("proposal"),
            chain_runs=[r.name for r in runs], parallel=True)
    (dest / "run_config.json").write_text(cfg.to_json())
    return dict(return_code=0, seconds=seconds, published=str(dest), chains=diag, log=info,
                hessian_directions_repaired=repaired, chain_results=outs)


def mcmc_draws(cfg):
    """Draws per chain already stored with the run for the published mode (0 if there are none)."""
    status = run_root(cfg) / "mcmc" / "status.json"
    if not status.exists() or not (run_root(cfg) / "mcmc" / "metropolis").exists():
        return 0
    st = json.loads(status.read_text())
    try:
        mode_mat, _ = _published_mode(cfg)
    except (FileNotFoundError, ValueError):
        return 0
    if st.get("return_code") != 0 or st.get("mode_md5") != _md5(mode_mat):
        return 0
    return int((st.get("chains") or {}).get("draws_per_chain", 0))


def step_mcmc_chunks(cfg, chunk=20000, restart=False):
    """Run the chains to cfg.mh_replic draws per chain in pieces of ``chunk`` draws.

    After every piece the draws and the posterior statistics are stored with the run on Drive. A
    later call (also in a new Colab session) continues from the stored draws, so a lost session
    costs at most one piece. ``restart=True`` throws the stored draws away.
    """
    have = 0 if restart else mcmc_draws(cfg)
    if have:
        print(f"MCMC: continuing from {have} stored draws per chain", flush=True)
        local = paths.WORK / cfg.name / "mcmc" / MODNAME / "metropolis"
        if local.exists():
            if not local.resolve().is_relative_to(paths.WORK.resolve()):
                raise ValueError(f"Unsafe resume path: {local}")
            shutil.rmtree(local)              # possibly the left-over of an interrupted piece: take the stored draws
    out = dict(return_code=0, chains=dict(draws_per_chain=have), log={}, hessian_directions_repaired=0)
    while have < cfg.mh_replic:
        out = step_mcmc(cfg, resume=have > 0, mh_replic=min(chunk, cfg.mh_replic - have))
        if out["return_code"] != 0:
            return out
        got = int((out["chains"] or {}).get("draws_per_chain", 0))
        if got <= have:
            raise RuntimeError(f"MCMC: the chains did not grow ({have} -> {got} draws per chain)")
        have = got
        print(f"MCMC: {have} of {cfg.mh_replic} draws per chain stored", flush=True)
    return out


def run_all(cfg, mcmc=True, report=True):
    """Run every step in order; stops at the first failure."""
    out = {"data": str(step_data(cfg))}
    out["check"] = step_check(cfg)
    if not out["check"]["ok"]:
        return out
    out["mode"] = step_mode(cfg)
    if out["mode"]["return_code"] != 0:
        return out
    out["smooth"] = step_smooth(cfg)
    if mcmc:
        out["mcmc"] = step_mcmc(cfg)
    if mcmc and out["mcmc"]["return_code"] != 0:
        return out
    if report:
        from . import report as rep
        out["report"] = rep.build(cfg)
    (run_root(cfg) / "run_config.json").write_text(cfg.to_json())
    return out
