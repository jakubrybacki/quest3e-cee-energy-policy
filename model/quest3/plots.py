# -*- coding: utf-8 -*-
"""Charts. Every function saves a PNG (300 dpi) and a vector PDF and returns the PNG path.

Nothing is displayed inline: figures are written to disk only.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd

from . import spec

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
GRID = "#e6e5e1"
NEUTRAL = "#b5b3ad"
# categorical slots, fixed order (colour follows the entity, never its rank)
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
def group_colors(groups):
    """Colour of each shock group: categorical slots in the order of the groups (at most 8)."""
    if len(groups) > len(SERIES):
        raise ValueError("at most 8 shock groups can be told apart; merge some")
    colors = {g: SERIES[i] for i, g in enumerate(groups)}
    colors["Initial conditions"] = NEUTRAL
    colors["Other"] = "#8a8883"
    return colors


GROUP_COLORS = group_colors(spec.SHOCK_GROUPS)

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.size": 8.5, "axes.titlesize": 8.5, "axes.titleweight": "regular",
    "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "grid.linestyle": "-",
    "axes.axisbelow": True, "lines.linewidth": 1.5, "lines.solid_capstyle": "round",
    "legend.frameon": False, "legend.fontsize": 8, "font.family": "DejaVu Sans",
})


def _years(index):
    return np.array([p.year + (p.quarter - 1) / 4 for p in index])


def _save(fig, out, name):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    png = out / f"{name}.png"
    fig.savefig(png, dpi=300, bbox_inches="tight")
    fig.savefig(out / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    return png


def _grid(n, ncols, panel=(2.6, 1.75)):
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(panel[0] * ncols, panel[1] * nrows), squeeze=False)
    for ax in axes.ravel()[n:]:
        ax.set_visible(False)
    return fig, axes.ravel()[:n]


def observables(obs, est_start, est_end, out, name="F01_observables"):
    """The 17 observed series; the estimation sample is the unshaded part."""
    fig, axes = _grid(len(obs.columns), 3)
    x = _years(obs.index)
    s, e = pd.Period(est_start, "Q"), pd.Period(est_end, "Q")
    xs, xe = s.year + (s.quarter - 1) / 4, e.year + (e.quarter - 1) / 4
    for ax, v in zip(axes, obs.columns):
        ax.axvspan(x[0], xs, color=GRID, alpha=0.6, lw=0)
        if xe < x[-1]:
            ax.axvspan(xe, x[-1], color=GRID, alpha=0.6, lw=0)
        ax.plot(x, obs[v].to_numpy() * 100, color=SERIES[0])
        ax.set_title(spec.OBSERVABLE_LABELS.get(v, v), loc="left")
        ax.margins(x=0)
    fig.text(0.01, -0.005, "Units: percent or log points x 100. Shaded: training sample before the "
             "estimation window and quarters after it.", fontsize=7.5, color=INK2, ha="left", va="top")
    fig.tight_layout()
    return _save(fig, out, name)


def irf_grid(irfs, shock, variables, out, name=None, bands=None, ncols=4):
    """Responses of ``variables`` to a one-standard-deviation ``shock``.

    ``irfs``: long table (variable, shock, horizon, value) at the posterior mode.
    ``bands``: optional long table with columns mean, hpd_inf, hpd_sup (Bayesian IRFs).
    """
    x = irfs[irfs.shock == shock]
    vs = [v for v in variables if v in set(x.variable)]
    fig, axes = _grid(len(vs), ncols)
    for ax, v in zip(axes, vs):
        y = x[x.variable == v].sort_values("horizon")
        ax.axhline(0, color=INK2, lw=0.6)
        if bands is not None:
            b = bands[(bands.shock == shock) & (bands.variable == v)].sort_values("horizon")
            if len(b):
                ax.fill_between(b.horizon, b.hpd_inf * 100, b.hpd_sup * 100, color=SERIES[0], alpha=0.15, lw=0)
        ax.plot(y.horizon, y["value"].to_numpy() * 100, color=SERIES[0])
        ax.set_title(spec.VARIABLE_LABELS.get(v, v), loc="left")
        ax.margins(x=0)
    note = "Deviation from steady state, percent or percentage points; horizontal axis: quarters."
    if bands is not None:
        note += " Line: posterior mode; band: 90 percent highest posterior density interval."
    fig.text(0.01, -0.005, note, fontsize=7.5, color=INK2, ha="left", va="top")
    fig.suptitle(f"{spec.SHOCK_LABELS.get(shock, shock)} shock (one standard deviation)",
                 x=0.01, ha="left", fontsize=10, y=1.0)
    fig.tight_layout()
    return _save(fig, out, name or f"F_irf_{shock}")


def decomposition(parts, total, variable, out, name=None, start=None, annualise=False, colors=None,
                  title=None, ylabel=None, total_label=None):
    """Historical shock decomposition: stacked contributions by shock group, total as a line."""
    colors = colors or GROUP_COLORS
    if start is not None:
        keep = parts.index >= pd.Period(start, "Q")
        parts, total = parts[keep], total[keep]
    scale = 400 if annualise else 100
    x = _years(parts.index)
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    pos, neg = np.zeros(len(parts)), np.zeros(len(parts))
    for g in parts.columns:
        y = parts[g].to_numpy() * scale
        bottom = np.where(y >= 0, pos, neg)
        ax.bar(x, y, width=0.25, bottom=bottom, align="edge", color=colors.get(g, NEUTRAL),
               edgecolor=SURFACE, linewidth=0.25, label=g)
        pos, neg = pos + np.clip(y, 0, None), neg + np.clip(y, None, 0)
    ax.plot(x + 0.125, total.to_numpy() * scale, color=INK, lw=1.4,
            label=total_label or "Smoothed series (deviation from steady state)")
    ax.axhline(0, color=INK2, lw=0.6)
    ax.margins(x=0.01)
    unit = "annualised, percentage points" if annualise else "percent or percentage points"
    ax.set_ylabel(ylabel or unit)
    ax.set_title(title or f"{spec.VARIABLE_LABELS.get(variable, variable)}: contributions of shocks",
                 loc="left", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=4)
    fig.tight_layout()
    return _save(fig, out, name or f"F_decomposition_{variable}")


def shocks_grid(shocks, out, name="F03_smoothed_shocks", start=None):
    """Smoothed structural innovations, in units of their estimated standard deviation."""
    if start is not None:
        shocks = shocks[shocks.index >= pd.Period(start, "Q")]
    cols = [c for c in spec.SHOCK_LABELS if c in shocks.columns]
    fig, axes = _grid(len(cols), 4)
    x = _years(shocks.index)
    for ax, c in zip(axes, cols):
        ax.axhline(0, color=INK2, lw=0.6)
        ax.bar(x, shocks[c].to_numpy(), width=0.22, color=SERIES[0], align="edge")
        ax.set_title(spec.SHOCK_LABELS[c], loc="left")
        ax.margins(x=0)
    fig.text(0.01, -0.005, "Smoothed innovations divided by their standard deviation.",
             fontsize=7.5, color=INK2, ha="left", va="top")
    fig.tight_layout()
    return _save(fig, out, name)


def variance_bars(shares, out, name="F04_variance_decomposition", colors=None):
    """Unconditional variance decomposition by shock group (horizontal stacked bars)."""
    colors = colors or GROUP_COLORS
    labels = [spec.VARIABLE_LABELS.get(v, v) for v in shares.index]
    fig, ax = plt.subplots(figsize=(8.5, 0.42 * len(shares) + 1.4))
    left = np.zeros(len(shares))
    y = np.arange(len(shares))
    for g in shares.columns:
        ax.barh(y, shares[g].to_numpy(), left=left, height=0.55, color=colors.get(g, NEUTRAL),
                edgecolor=SURFACE, linewidth=1.0, label=g)
        left += shares[g].to_numpy()
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("share of variance, percent")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.12), ncol=4)
    fig.tight_layout()
    return _save(fig, out, name)


def prior_to_posterior(tab, out, name="F02_prior_to_posterior"):
    """How far the data move each parameter: (posterior mode - prior mean) / prior std."""
    t = tab.dropna(subset=["mode"]).copy()
    t["shift"] = (t["mode"] - t["prior_mean"]) / t["prior_std"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 0.2 * (len(t) / 2) + 1.6))
    half = int(np.ceil(len(t) / 2))
    for ax, part in zip(axes, [t.iloc[:half], t.iloc[half:]]):
        y = np.arange(len(part))
        ax.axvline(0, color=INK2, lw=0.6)
        ax.hlines(y, 0, part["shift"], color=SERIES[0], lw=1.5)
        ax.plot(part["shift"], y, "o", color=SERIES[0], ms=4.5, mec=SURFACE, mew=0.8)
        ax.set_yticks(y, [f"{lab}  [{n}]" for n, lab in zip(part.index, part["label"])], fontsize=7)
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
    fig.supxlabel("Posterior mode minus prior mean, in prior standard deviations", fontsize=8.5, color=INK2)
    fig.tight_layout()
    return _save(fig, out, name)


def prior_posterior(density, tab, out, name="F05_prior_posterior", ncols=7, priors=None):
    """Prior and posterior densities of every estimated parameter (after MCMC)."""
    from . import results
    priors = {p[0]: p for p in (priors or spec.PRIORS)}
    names = [n for n in priors if n in set(density.name)]
    fig, axes = _grid(len(names), ncols, panel=(1.75, 1.35))
    for ax, n in zip(axes, names):
        d = density[density.name == n].sort_values("x")
        _, _, shape, mean, std, lb, ub = priors[n]
        lo, hi = d.x.min(), d.x.max()
        span = hi - lo
        grid = np.linspace(lo - 0.6 * span, hi + 0.6 * span, 300)
        if shape == "BETA_PDF":
            grid = grid[(grid > float(lb)) & (grid < float(ub))]
        else:
            grid = grid[grid > 0]
        ax.plot(grid, results.prior_pdf(shape, mean, std, lb, ub, grid), color=NEUTRAL, lw=1.3)
        ax.plot(d.x, d.density, color=SERIES[0], lw=1.5)
        if n in tab.index and "mode" in tab and pd.notna(tab.loc[n, "mode"]):
            ax.axvline(tab.loc[n, "mode"], color=INK2, lw=0.7)
        ax.set_title(n, loc="left", fontsize=7.5)
        ax.set_yticks([])
        ax.xaxis.set_major_locator(MaxNLocator(nbins=3))
        ax.tick_params(labelsize=6.5)
        ax.grid(False)
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], color=NEUTRAL, lw=1.3, label="Prior"),
                        Line2D([], [], color=SERIES[0], lw=1.5, label="Posterior"),
                        Line2D([], [], color=INK2, lw=0.7, label="Posterior mode")],
               loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.03))
    fig.tight_layout()
    return _save(fig, out, name)


def annual_contributions(parts, total, variable, out, name, colors=None, ylabel="percentage points",
                         first_year=None, title=None):
    """Contributions of the shock groups by calendar year (stacked bars); the total is a marker with
    its value. ``parts`` and ``total`` come from results.annual, already in the units of the axis."""
    colors = colors or GROUP_COLORS
    if first_year is not None:
        keep = parts.index >= first_year
        parts, total = parts[keep], total[keep]
    x = np.arange(len(parts))
    fig, ax = plt.subplots(figsize=(7.8, 4.3))
    pos, neg = np.zeros(len(parts)), np.zeros(len(parts))
    for g in parts.columns:
        y = parts[g].to_numpy()
        if np.allclose(y, 0):
            continue                                  # a group that is silent in these years
        ax.bar(x, y, width=0.62, bottom=np.where(y >= 0, pos, neg), color=colors.get(g, NEUTRAL),
               edgecolor=SURFACE, linewidth=0.8, label=g)
        pos, neg = pos + np.clip(y, 0, None), neg + np.clip(y, None, 0)
    t = total.to_numpy()
    ax.plot(x, t, "D", color=INK, ms=5.5, mec=SURFACE, mew=0.9, zorder=5, label="Total (deviation from steady state)")
    for xi, ti, top in zip(x, t, pos):
        ax.annotate(f"{ti:+.1f}", (xi, top), xytext=(0, 4), textcoords="offset points", ha="center",
                    fontsize=7.5, color=INK)
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_xticks(x, [str(y) for y in parts.index])
    ax.grid(axis="x", visible=False)
    ax.margins(y=0.12)
    ax.set_ylabel(ylabel)
    ax.set_title(title or f"{spec.VARIABLE_LABELS.get(variable, variable)}: contributions of shocks by year",
                 loc="left", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4)
    fig.tight_layout()
    return _save(fig, out, name)


def compared_contributions(models, variables, years, out, name, colors=None, units=None, note=None):
    """Contributions by year in several models side by side: one panel per variable, one stacked bar
    per model and year. ``models``: {label: {variable: (parts by year, total by year)}}."""
    colors = colors or GROUP_COLORS
    units = units or {}
    labels = list(models)
    fig, axes = plt.subplots(1, len(variables), figsize=(4.9 * len(variables), 4.4), squeeze=False)
    width = 0.8 / len(labels)
    seen = {}
    for ax, v in zip(axes.ravel(), variables):
        ticks, ticklabels = [], []
        for j, lab in enumerate(labels):
            parts, total = models[lab][v]
            parts, total = parts.reindex(years), total.reindex(years)
            x = np.arange(len(years)) + (j - (len(labels) - 1) / 2) * width
            pos, neg = np.zeros(len(years)), np.zeros(len(years))
            for g in parts.columns:
                y = np.nan_to_num(parts[g].to_numpy())
                if np.allclose(y, 0):
                    continue
                bar = ax.bar(x, y, width=width * 0.88, bottom=np.where(y >= 0, pos, neg),
                             color=colors.get(g, NEUTRAL), edgecolor=SURFACE, linewidth=0.7)
                seen.setdefault(g, bar)
                pos, neg = pos + np.clip(y, 0, None), neg + np.clip(y, None, 0)
            mark, = ax.plot(x, total.to_numpy(), "D", color=INK, ms=4.5, mec=SURFACE, mew=0.8, zorder=5)
            seen.setdefault("Total (deviation from steady state)", mark)
            ticks += list(x)
            ticklabels += [lab] * len(years)
        order = np.argsort(ticks)
        ax.set_xticks(np.array(ticks)[order], np.array(ticklabels)[order], fontsize=7)
        for k, yr in enumerate(years):
            ax.annotate(str(yr), (k, 0), xycoords=("data", "axes fraction"), xytext=(0, -27),
                        textcoords="offset points", ha="center", fontsize=8.5, color=INK2)
        ax.axhline(0, color=INK2, lw=0.6)
        ax.grid(axis="x", visible=False)
        ax.set_title(spec.VARIABLE_LABELS.get(v, v), loc="left")
        ax.set_ylabel(units.get(v, "percentage points"))
    names = [g for g in seen if not g.startswith("Total")] + [g for g in seen if g.startswith("Total")]
    fig.legend([seen[g] for g in names], names, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.16))
    if note:
        fig.text(0.01, -0.2, note, fontsize=7.5, color=INK2, ha="left", va="top")
    fig.tight_layout()
    return _save(fig, out, name)


def line_panels(panels, out, name, start=None, ncols=2, title=None, note=None, panel=(4.3, 2.5)):
    """Small multiples of time series. ``panels``: list of (panel title, y label, {label: Series});
    a panel with several series gets its own legend, a single series needs none."""
    fig, axes = _grid(len(panels), ncols, panel=panel)
    for ax, (ptitle, ylabel, series) in zip(axes, panels):
        k = 0
        for label, s in series.items():
            s = s.dropna()
            if start is not None:
                s = s[s.index >= pd.Period(start, "Q")]
            if label in ("Data", "Smoothed series"):
                color = INK                           # the observed or smoothed path is always the dark line
            else:
                color, k = SERIES[k % len(SERIES)], k + 1
            ax.plot(_years(s.index), s.to_numpy(), color=color, lw=1.6, label=label)
        if ax.get_ylim()[0] < 0 < ax.get_ylim()[1]:
            ax.axhline(0, color=INK2, lw=0.5)
        ax.set_title(ptitle, loc="left")
        ax.set_ylabel(ylabel)
        ax.margins(x=0.01)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=8))
        if len(series) > 1:
            ax.legend(loc="best", fontsize=7.5)
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=10, y=1.0)
    if note:
        fig.text(0.01, -0.005, note, fontsize=7.5, color=INK2, ha="left", va="top")
    fig.tight_layout()
    return _save(fig, out, name)


def irf_levels(irfs, shock, panels, out, name, norm=None, title=None, note=None, horizon=None, ncols=4):
    """Responses to one shock with growth rates and inflation cumulated into levels.

    ``panels``: list of (label, variable, cumulate, scale). ``norm`` = (variable, size) rescales the
    shock so that the impact response of that variable equals ``size`` (e.g. a 10 percent rise of the
    energy import price)."""
    w = irfs[irfs.shock == shock].pivot(index="horizon", columns="variable", values="value").sort_index()
    if horizon:
        w = w.iloc[:horizon]
    k = 1.0
    if norm is not None:
        k = norm[1] / float(w[norm[0]].iloc[0])
    panels = [p for p in panels if p[1] in w.columns]
    fig, axes = _grid(len(panels), ncols)
    for ax, (label, v, cum, scale) in zip(axes, panels):
        y = w[v].to_numpy() * k * scale
        ax.axhline(0, color=INK2, lw=0.6)
        ax.plot(w.index, np.cumsum(y) if cum else y, color=SERIES[0])
        ax.set_title(label, loc="left")
        ax.margins(x=0)
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=10, y=1.0)
    fig.text(0.01, -0.005, note or "Deviation from the path without the shock; horizontal axis: quarters.",
             fontsize=7.5, color=INK2, ha="left", va="top")
    fig.tight_layout()
    return _save(fig, out, name)
