"""Rank-normalized split-Rhat and bulk/tail ESS using ArviZ Stats."""
import numpy as np
import pandas as pd


def summarize(draws, names, rhat_limit=1.01, ess_min=400):
    import arviz_stats as az
    x = np.asarray(draws, dtype=float)
    if x.ndim != 3 or x.shape[2] != len(names):
        raise ValueError('Expected chain x draw x parameter array')
    if not np.isfinite(x).all() or x.shape[0] < 2 or x.shape[1] < 8:
        raise ValueError('Need finite draws from at least two chains with eight retained draws')
    rows = []
    for i, name in enumerate(names):
        v = x[:, :, i]
        # A stuck chain must never pass through NaN-skipping reductions.
        valid = bool(np.all(np.std(v, axis=1) > 0))
        rh = float(az.rhat(v, method='rank')) if valid else float('nan')
        bulk = float(az.ess(v, method='bulk')) if valid else 0.0
        tail = float(az.ess(v, method='tail', prob=0.05)) if valid else 0.0
        passed = bool(valid and np.isfinite([rh, bulk, tail]).all()
                      and rh < rhat_limit and min(bulk, tail) >= ess_min)
        rows.append(dict(name=name, post_mean_draws=v.mean(), post_std_draws=v.std(ddof=1),
                         rhat=rh, ess_bulk=bulk, ess_tail=tail, passed=passed))
    out = pd.DataFrame(rows).set_index('name')
    complete = bool(np.isfinite(out[['rhat', 'ess_bulk', 'ess_tail']]).all().all())
    summary = dict(chains=x.shape[0], kept_per_chain=x.shape[1],
                   rhat_method='rank-normalized split/folded',
                   rhat_max=float(out.rhat.max()) if complete else None,
                   ess_bulk_min=float(out.ess_bulk.min()), ess_tail_min=float(out.ess_tail.min()),
                   failing_parameters=out.index[~out.passed].tolist(),
                   converged=bool(x.shape[0] >= 4 and out.passed.all()),
                   rhat_limit=rhat_limit, ess_min=ess_min)
    return out, summary


def trace_plot(draws, names, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    # Diagnostic plots only are thinned for rendering; statistics use all draws.
    stride = max(1, draws.shape[1] // 2000)
    fig, axes = plt.subplots(len(names), 1, figsize=(11, 2 * len(names)), squeeze=False)
    for i, name in enumerate(names):
        for c in range(draws.shape[0]):
            axes[i, 0].plot(np.arange(0, draws.shape[1], stride), draws[c, ::stride, i],
                            linewidth=.45, alpha=.7, label=f'chain {c+1}')
        axes[i, 0].set_ylabel(name)
    axes[0, 0].legend(ncol=4)
    axes[-1, 0].set_xlabel('Retained draw (after burn-in)')
    fig.tight_layout()
    fig.savefig(output, dpi=130)
    plt.close(fig)
