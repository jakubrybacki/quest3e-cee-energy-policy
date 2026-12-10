# -*- coding: utf-8 -*-
"""Tables and charts of a finished run -> PROJECT/runs/<name>/tables and /figures."""
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from . import data_build, paths, plots, results, spec

MAIN_SHOCKS = ["E_EPS_M", "E_EPS_G", "E_EPS_Y", "E_EPS_ETA", "E_EPS_ETAM", "E_EPS_C",
               "E_EPS_RPREMK", "E_EPS_RPREME", "E_EPS_W", "E_EPS_YW", "E_EPS_IG", "E_EPS_TR"]
VD_VARIABLES = ["E_GY", "E_GC", "E_GI", "E_PHI", "E_PHIC", "E_INOM", "E_LYGAP", "E_GL",
                "E_WRPHI", "E_TBYN", "E_LER"]
# quarterly growth rates and inflation rates: four quarters add up to the change over a year
FLOW_VARIABLES = {"E_GY", "E_GC", "E_GI", "E_PHI", "E_PHIC", "E_PHIEN", "E_WRPHI", "E_GL"}
RATE_VARIABLES = {"E_INOM", "E_R"}            # quarterly interest rates, shown at annual rate
RECENT_START = "2019Q1"                       # first quarter of the figures on the recent period
COMPARE_YEARS = [2021, 2022, 2023]            # years of the comparison with the original model
# level responses to an energy price shock: (label, variable, cumulate, scale)
ENERGY_IRF_PANELS = [
    ("GDP, percent", "E_GY", True, 100), ("Consumption, percent", "E_GC", True, 100),
    ("Investment, percent", "E_GI", True, 100), ("Employment, percent", "E_LL", False, 100),
    ("Consumer prices, percent", "E_PHIC", True, 100), ("GDP deflator, percent", "E_PHI", True, 100),
    ("Retail energy price, percent", "E_PHIEN", True, 100), ("Real wage, percent", "E_WRPHI", True, 100),
    ("Policy rate, annual, pp", "E_INOM", False, 400), ("Trade balance, pp of GDP", "E_TBYN", False, 100),
    ("Energy imports, pp of GDP", "E_EMSN", False, 100), ("Real exchange rate, percent", "E_LER", False, 100),
]


def build(cfg, all_shocks=False):
    """Create every table and chart available for the run; returns a summary dict."""
    from . import pipeline
    root = pipeline.run_root(cfg)
    tmp = paths.WORK / cfg.name / "report"
    if tmp.exists():
        shutil.rmtree(tmp)
    figs, tabs = tmp / "figures", tmp / "tables"
    figs.mkdir(parents=True)
    tabs.mkdir(parents=True)
    ms = pipeline._ms(cfg)
    obs, cal, fixed, extra = pipeline._load_data(cfg)
    colors = plots.group_colors(ms["shock_groups"])
    d = cfg.data
    made = []

    made.append(plots.observables(obs, d.est_start, d.est_end, figs))
    obs.to_csv(tabs / "observables.csv")
    pd.Series(cal, name="value").to_csv(tabs / "calibration.csv", header=True)

    mode_dir = root / "mode"
    mcmc_dir = root / "mcmc" if (root / "mcmc" / "export" / "estimates.csv").exists() else None
    mcmc_status = root / 'mcmc' / 'status.json'
    convergence = json.loads(mcmc_status.read_text()).get('chains') if mcmc_status.exists() else None
    if not convergence or convergence.get('converged') is not True:
        mcmc_dir = None  # Do not publish unvalidated posterior bands or moments.
    win = pipeline._window(cfg, obs)
    skip = cfg.likelihood_skip or ms.get("likelihood_skip", ())
    summary = dict(run=cfg.name, geo=d.geo, estimation_sample=f"{d.est_start}-{d.est_end}",
                   likelihood_sample=f"{d.est_start}-{obs.index[win['nobs'] - 1]}"
                                     + (f" without {skip[0]}-{skip[1]}" if skip and skip[0] else ""),
                   calibration_overrides=dict(cfg.calibration), prior_overrides=dict(cfg.priors),
                   data_sample=f"{obs.index[0]}-{obs.index[-1]}")
    summary['mcmc_diagnostics'] = convergence
    summary['posterior_validated'] = mcmc_dir is not None
    if (mode_dir / "export" / "estimates.csv").exists():
        tab = results.estimates_table(mode_dir, mcmc_dir, ms["priors"])
        tab.to_csv(tabs / "estimates.csv")
        made.append(plots.prior_to_posterior(tab, figs))
        ex = results.load_export(mode_dir)
        dens = ex["density"].set_index("measure")["value"].to_dict() if "density" in ex else {}
        summary["laplace_log_data_density"] = dens.get("LaplaceApproximation")
        st = json.loads((mode_dir / "status.json").read_text()) if (mode_dir / "status.json").exists() else {}
        fin = st.get("log", {}).get("final_minus_log_posterior")
        if fin:
            summary["log_posterior_at_mode"] = -fin[-1]
        bands = None
        if mcmc_dir is not None:
            exm = results.load_export(mcmc_dir)
            bands = exm.get("posterior_irfs")
            dm = exm["density"].set_index("measure")["value"].to_dict() if "density" in exm else {}
            summary["modified_harmonic_mean"] = dm.get("ModifiedHarmonicMean")
            if "posterior_density" in exm:
                made.append(plots.prior_posterior(exm["posterior_density"], tab, figs, priors=ms["priors"]))
        if "irfs" in ex:
            shocks = [p[0] for p in ms["priors"] if p[1] == "stderr"] if all_shocks \
                else ms.get("main_shocks", MAIN_SHOCKS)
            avail_shocks = set(ex["irfs"]["shock"].unique())
            for i, s in enumerate(shocks):
                if s in avail_shocks:
                    made.append(plots.irf_grid(ex["irfs"], s, ms["irf_variables"], figs,
                                               name=f"F10_irf_{i + 1:02d}_{s}", bands=bands))
            ex["irfs"][ex["irfs"].variable.isin(ms["irf_variables"])].to_csv(tabs / "irfs_mode.csv", index=False)
            if "E_EPS_PEW" in set(ex["irfs"].shock):
                made.append(plots.irf_levels(
                    ex["irfs"], "E_EPS_PEW", ENERGY_IRF_PANELS, figs, "F11_energy_price_shock_levels",
                    norm=("E_LPEMP", 0.10), horizon=cfg.irf_horizon,
                    title="World energy price shock that raises the energy import price by 10 percent on impact",
                    note="Posterior mode. Levels: growth rates and inflation cumulated. Deviation from the path "
                         "without the shock; horizontal axis: quarters."))
        if "variance_decomposition" in ex:
            sh = results.variance_shares(ex["variance_decomposition"], ms.get("vd_variables", VD_VARIABLES),
                                         ms["shock_groups"])
            sh.to_csv(tabs / "variance_decomposition_groups.csv")
            made.append(plots.variance_bars(sh, figs, colors=colors))
        ex["steady_state"].to_csv(tabs / "steady_state.csv", index=False)

    smooth_dir = root / "smooth"
    if (smooth_dir / "export" / "smoothed_shocks.csv").exists():
        ex = results.load_export(smooth_dir)
        sh = results.paths_wide(ex["smoothed_shocks"], obs.index, "shock")
        par = ex["parameters"].set_index("parameter")["value"]
        std = pd.Series({c: par.get(f"stderr_{c}", 1.0) for c in sh.columns})
        # shocks that are active only in a window have a baseline standard deviation of zero
        std.update(pd.Series({k: float(v) for k, v in obs.attrs.get("pandemic_values", {}).items() if k in std.index},
                             dtype=float))
        std = std.where(std > 0, 1.0)
        made.append(plots.shocks_grid(sh / std, figs, start=d.est_start))
        sh.to_csv(tabs / "smoothed_shocks.csv")
        sv = results.paths_wide(ex["smoothed_variables"], obs.index, "variable")
        sv.to_csv(tabs / "smoothed_variables.csv")
        if "shock_decomposition" in ex:
            for i, v in enumerate(cfg.decomposition_vars):
                parts, total = results.group_decomposition(ex["shock_decomposition"], v, obs.index,
                                                           ms["shock_groups"])
                parts.assign(total=total).to_csv(tabs / f"decomposition_{v}.csv")
                made.append(plots.decomposition(parts, total, v, figs, name=f"F20_decomposition_{i + 1:02d}_{v}",
                                                start=d.est_start, colors=colors))
                made += _recent_figures(parts, total, v, i, figs, tabs, colors)
            made += _energy_figures(cfg, ms, ex, obs, extra, sv, figs, tabs)
            made += _comparison_figure(cfg, ms, ex, obs, figs, tabs, colors)

    (tabs / "summary.json").write_text(json.dumps(summary, indent=1))
    (tabs / "data_info.json").write_text(json.dumps(extra["info"], indent=1))
    for sub in ("figures", "tables"):
        dest = root / sub
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copytree(tmp / sub, dest, dirs_exist_ok=True)
    summary["figures"] = len(made)
    return summary


# ====================================================================== figures on the recent period
def _unit(v):
    """(aggregation over a year, scale, axis label of the annual figure, axis label of the quarterly figure)"""
    label = spec.VARIABLE_LABELS.get(v, v)
    if v in FLOW_VARIABLES:
        return "sum", 100, "change over the year (Q4 on Q4), percentage points", "change on a year earlier, percentage points"
    if v in RATE_VARIABLES:
        return "mean", 400, "annual average, percentage points at annual rate", "percentage points at annual rate"
    return "mean", 100, "annual average, percent or percentage points", "percent or percentage points"


def _recent_figures(parts, total, v, i, figs, tabs, colors):
    """Contributions by calendar year and the quarterly decomposition since RECENT_START
    (growth rates and inflation as changes on a year earlier)."""
    how, scale, ylabel_year, ylabel_quarter = _unit(v)
    label = spec.VARIABLE_LABELS.get(v, v)
    pa, ta = results.annual(parts, total, how)
    pa, ta = pa * scale, ta * scale
    pa.assign(total=ta).to_csv(tabs / f"annual_contributions_{v}.csv")
    first_year = max(int(pa.index.min()), pd.Period(RECENT_START, "Q").year)
    out = [plots.annual_contributions(pa, ta, v, figs, f"F30_annual_{i + 1:02d}_{v}", colors=colors,
                                      ylabel=ylabel_year, first_year=first_year)]
    if v in FLOW_VARIABLES:
        py, ty = parts.rolling(4).sum(), total.rolling(4).sum()
        title = f"{label}, change on a year earlier: contributions of shocks"
    else:
        py, ty = parts, total
        title = f"{label}: contributions of shocks"
    out.append(plots.decomposition(py, ty, v, figs, name=f"F31_recent_{i + 1:02d}_{v}", start=RECENT_START,
                                   annualise=v in RATE_VARIABLES, colors=colors, title=title,
                                   ylabel=ylabel_quarter, total_label="Smoothed series (deviation from steady state)"))
    return out


def _energy_figures(cfg, ms, ex, obs, extra, sv, figs, tabs):
    """Paths without the energy shocks and the variables of the energy block (energy variant only)."""
    groups = ms["shock_groups"]
    if "Energy" not in groups or "shock_decomposition" not in ex:
        return []
    out = []
    ss = ex["steady_state"].set_index("variable")["value"]
    panels, table = [], {}
    for v, kind in (("E_PHIC", "yoy"), ("E_PHI", "yoy"), ("E_GY", "level"), ("E_GC", "level")):
        if v not in cfg.decomposition_vars:
            continue
        parts, total = results.group_decomposition(ex["shock_decomposition"], v, obs.index, groups)
        actual, without = total + ss[v], total - parts["Energy"] + ss[v]
        label = spec.VARIABLE_LABELS.get(v, v)
        if kind == "yoy":
            a, b = actual.rolling(4).sum() * 100, without.rolling(4).sum() * 100
            ptitle, ylabel = f"{label}, change on a year earlier", "percent"
        else:
            base = pd.Period(RECENT_START, "Q") - 1
            a = 100 * np.exp(actual.cumsum() - actual.cumsum()[base])
            b = 100 * np.exp(without.cumsum() - without.cumsum()[base])
            ptitle, ylabel = f"{label.replace(' growth', '')}, level", f"{base} = 100"
        panels.append((ptitle, ylabel, {"Smoothed series": a, "Without energy shocks": b}))
        table[f"{v}_series"], table[f"{v}_without_energy_shocks"] = a, b
    if panels:
        pd.DataFrame(table).to_csv(tabs / "paths_without_energy_shocks.csv")
        out.append(plots.line_panels(
            panels, figs, "F32_without_energy_shocks", start=RECENT_START,
            title="Inflation and activity with and without the energy shocks",
            note="Without energy shocks: the smoothed series minus the contributions of the world energy price shock "
                 "and the retail energy mark-up shock (posterior mode)."))
    if "E_ZPEW" in sv.columns:
        en = extra["energy"].reindex(obs.index) if "energy" in extra else None
        p100 = lambda name: sv[name] * 100
        panels = [("World real energy price, deviation from steady state", "log points x 100",
                   {"World real energy price": p100("E_ZPEW")}),
                  ("Energy prices relative to the GDP deflator", "log points x 100",
                   {"Import price at the border": p100("E_LPEMP"), "Price paid by firms": p100("E_LMCEN"),
                    "Retail price paid by households": p100("E_LPEP")}),
                  ("Margin of energy retailers", "percent of GDP", {"Retail margin": p100("E_PROFE")}),
                  ("Energy use", "percent of GDP", {"Households": p100("E_ECSN"), "Firms": p100("E_EPSN")})]
        imports = {"Model": p100("E_EMSN")}
        if en is not None and {"EIMYN", "energy_import_value_meur", "energy_export_value_meur"} <= set(en.columns):
            imports["Data"] = 100 * en["EIMYN"] * (1 - en["energy_export_value_meur"] / en["energy_import_value_meur"])
        panels.append(("Net energy imports (the data are not used in the estimation)", "percent of GDP", imports))
        if "O_PHIEN" in obs.columns:
            panels.append(("HICP energy, change on a year earlier", "percent",
                           {"Data": obs["O_PHIEN"].rolling(4).sum() * 100}))
        pd.DataFrame({f"{t}: {k}": s for t, _, ser in panels for k, s in ser.items()}).to_csv(tabs / "energy_block.csv")
        out.append(plots.line_panels(panels, figs, "F33_energy_block", start="2015Q1", ncols=2,
                                     title="The energy block: smoothed variables at the posterior mode"))
    return out


def _comparison_figure(cfg, ms, ex, obs, figs, tabs, colors):
    """Contributions by year in this model and in the model the run started from (the original
    QUEST III), with the shocks of both arranged in the groups of this model."""
    ref = paths.RUNS / str(cfg.start_from) / "smooth" / "export" / "shock_decomposition.csv"
    if cfg.start_from in ("authors_mode", "prior_mean") or not ref.exists() or "shock_decomposition" not in ex:
        return []
    old = pd.read_csv(ref)
    variables = [v for v in ("E_PHIC", "E_PHI", "E_GY") if v in cfg.decomposition_vars and v in set(old.variable)]
    if not variables or old.t.max() != ex["shock_decomposition"].t.max():
        return []
    models = {"Original": {}, "With energy": {}}
    rows = []
    for v in variables:
        how, scale, _, _ = _unit(v)
        for label, table in (("Original", old), ("With energy", ex["shock_decomposition"])):
            parts, total = results.group_decomposition(table, v, obs.index, ms["shock_groups"])
            pa, ta = results.annual(parts, total, how)
            models[label][v] = (pa * scale, ta * scale)
            rows.append((pa * scale).assign(total=ta * scale, variable=v, model=label))
    pd.concat(rows).to_csv(tabs / "annual_contributions_two_models.csv")
    return [plots.compared_contributions(
        models, variables, COMPARE_YEARS, figs, "F34_original_and_energy_model", colors=colors,
        units={v: _unit(v)[2] for v in variables},
        note=f"Original: run {cfg.start_from} (QUEST III without the energy block). In that model consumer price "
             "inflation is not observed, so its total differs from the data.")]
