# -*- coding: utf-8 -*-
"""Read the flat files exported by Dynare (quest3_export.m) into pandas objects."""
from pathlib import Path

import numpy as np
import pandas as pd

from . import spec

FILES = ["steady_state", "parameters", "estimates", "density", "irfs", "posterior_irfs",
         "smoothed_variables", "smoothed_shocks", "updated_variables", "shock_decomposition",
         "variance_decomposition", "posterior_density"]


def load_export(step_dir):
    """All exported tables of one pipeline step as a dict of DataFrames."""
    d = Path(step_dir) / "export"
    return {f: pd.read_csv(d / f"{f}.csv") for f in FILES if (d / f"{f}.csv").exists()}


def with_periods(df, index, tcol="t"):
    """Replace the integer time column of an exported table by quarterly periods."""
    out = df.copy()
    out["period"] = index[out[tcol].to_numpy() - 1]
    return out.drop(columns=[tcol])


def paths_wide(df, index, name_col):
    """Long (name, t, value) table -> period x name table."""
    w = df.pivot(index="t", columns=name_col, values="value").sort_index()
    w.index = index[w.index.to_numpy() - 1]
    w.index.name = "period"
    return w


def irf_wide(irfs, shock, variables=None, value="value"):
    """Horizon x variable table of responses to one shock."""
    x = irfs[irfs.shock == shock]
    w = x.pivot(index="horizon", columns="variable", values=value)
    if variables is not None:
        w = w.reindex(columns=[v for v in variables if v in w.columns])
    return w


def estimates_table(mode_dir, mcmc_dir=None, priors=None):
    """Prior and posterior summary of the estimated parameters."""
    rows = []
    for name, kind, shape, mean, std, lb, ub in (priors or spec.PRIORS):
        label = spec.SHOCK_LABELS.get(name, name) + " shock, std" if kind == "stderr" \
            else spec.PARAM_LABELS.get(name, name)
        rows.append(dict(name=name, kind=kind, label=label,
                         prior=shape.replace("_PDF", "").lower(), prior_mean=mean, prior_std=std))
    tab = pd.DataFrame(rows).set_index("name")

    def add(step_dir, stats):
        f = Path(step_dir) / "export" / "estimates.csv"
        if not f.exists():
            return
        e = pd.read_csv(f)
        for stat, col in stats.items():
            s = e[e.statistic == stat].set_index("name")["value"]
            if len(s):
                tab[col] = s.reindex(tab.index)

    add(mode_dir, {"posterior_mode": "mode", "posterior_std_at_mode": "std_at_mode"})
    if mcmc_dir is not None:
        add(mcmc_dir, {"posterior_mean": "post_mean", "posterior_std": "post_std",
                       "posterior_hpdinf": "hpd_inf", "posterior_hpdsup": "hpd_sup"})
        diag = Path(mcmc_dir) / "export" / "mcmc_diagnostics.csv"
        if diag.exists():
            dg = pd.read_csv(diag, index_col=0)
            if "rhat" in dg:
                tab["rhat"] = dg["rhat"].reindex(tab.index)     # Gelman-Rubin, close to 1 = chains agree
    return tab


def group_decomposition(decomp, variable, index, groups=None):
    """Historical decomposition of one variable aggregated into shock groups.

    Returns a period x group table (plus 'Initial conditions') and the smoothed total,
    both in deviation from the steady state.
    """
    groups = groups or spec.SHOCK_GROUPS
    x = decomp[decomp.variable == variable]
    w = x.pivot(index="t", columns="component", values="value").sort_index()
    w.index = index[w.index.to_numpy() - 1]
    out = pd.DataFrame(index=w.index)
    used = set()
    for g, shocks in groups.items():
        cols = [s for s in shocks if s in w.columns]
        out[g] = w[cols].sum(axis=1)
        used.update(cols)
    rest = [c for c in w.columns if c not in used and c not in ("initial_values", "smoothed_value")]
    if rest:
        out["Other"] = w[rest].sum(axis=1)
    out["Initial conditions"] = w["initial_values"]
    return out, w["smoothed_value"]


def variance_shares(vd, variables, groups=None):
    """Unconditional variance decomposition (percent) by shock group."""
    groups = groups or spec.SHOCK_GROUPS
    w = vd.pivot(index="variable", columns="shock", values="share_percent")
    out = pd.DataFrame({g: w[[s for s in shocks if s in w.columns]].sum(axis=1)
                        for g, shocks in groups.items()})
    return out.reindex([v for v in variables if v in out.index])


def prior_pdf(shape, mean, std, lb, ub, x):
    """Prior density on the grid ``x`` (Dynare's parametrisation by mean and standard deviation)."""
    from scipy import stats
    x = np.asarray(x, dtype=float)
    if shape == "BETA_PDF":
        a, b = float(lb), float(ub)
        m, s = (mean - a) / (b - a), std / (b - a)
        k = m * (1 - m) / s ** 2 - 1
        return stats.beta.pdf((x - a) / (b - a), m * k, (1 - m) * k) / (b - a)
    if shape == "GAMMA_PDF":
        return stats.gamma.pdf(x - float(lb), (mean / std) ** 2, scale=std ** 2 / mean)
    if shape == "NORMAL_PDF":
        return stats.norm.pdf(x, mean, std)
    raise ValueError(shape)


def annual(parts, total, how="sum"):
    """Calendar-year aggregation of a decomposition (complete years only): sums for growth rates
    and inflation, means for levels. Returns (year x group table, total by year)."""
    g = parts.assign(_total=total)
    years = g.index.year
    agg = g.groupby(years).sum() if how == "sum" else g.groupby(years).mean()
    agg = agg[g.groupby(years).size() == 4]
    agg.index.name = "year"
    return agg.drop(columns="_total"), agg["_total"]
