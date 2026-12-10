"""Step 4: Robustness analysis of historical shock decompositions across posterior parameter vectors.

python scripts/04_robustness_decomposition.py --run eu27_energy_corr_mcmc_20261018

The decompositions of the chapter are computed at the posterior mode. This script repeats them at
other points of the posterior distribution sampled by the MCMC: the posterior mean, the draws at the
two ends of each ridge (pairs of parameters that the data identify only jointly; a draw is taken at
the 10th and the 90th percentile of the first principal component of the standardised pair) and the
last draw of every chain. For every parameter vector it runs the Kalman smoother and the shock
decomposition, groups the contributions as the report does and stores, in runs/<run>/tables:

  robustness_decomposition.csv  annual contributions of every group to consumer price inflation,
                                GDP deflator inflation and the growth of GDP per capita, by vector
  robustness_vectors.csv        the parameter vectors
  robustness_summary.csv        mode value, min, max, and max absolute deviation across vectors
"""
import argparse
import json
import shutil
import sys
import sysconfig
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_RUNTIME = ROOT / ".runtime/python"
if any((_RUNTIME / "numpy/_core").glob("*" + (sysconfig.get_config_var("EXT_SUFFIX") or ".pyd"))):
    sys.path.insert(0, str(_RUNTIME))

import numpy as np
import pandas as pd
import scipy.io as sio

from quest3 import data_build, paths, pipeline, report, results

VARIABLES = ("E_PHIC", "E_PHI", "E_GY")
RIDGES = ("GAMPXE:E_EPS_ETAX", "HABE:SIGC", "WRLAG:GAMWE")


def _config(run):
    raw = json.loads((paths.RUNS / run / "run_config.json").read_text())
    raw["data"] = data_build.DataConfig(**raw["data"])
    return pipeline.RunConfig(**raw)


def _names(mode_mat):
    m = sio.loadmat(mode_mat, squeeze_me=True)
    return [str(x).strip().removeprefix("stderr ") for x in np.atleast_1d(m["parameter_names"])], m


def vectors(run, ridges=RIDGES, quantiles=(0.1, 0.9)):
    """Points of the posterior at which the decompositions are recomputed: label -> vector."""
    cfg = _config(run)
    names, m = _names(paths.RUNS / run / "mode" / "mode.mat")
    chains = pipeline._draws_by_chain(paths.RUNS / run / "mcmc" / "metropolis")
    n = min(len(c) for c in chains)
    kept = [c[int(cfg.mh_drop * n):n] for c in chains]
    pooled = np.vstack(kept)
    out = {"mode": m["xparam1"].astype(float).ravel(), "posterior mean": pooled.mean(axis=0)}
    for pair in ridges:
        a, b = pair.split(":")
        z = pooled[:, [names.index(a), names.index(b)]]
        z = (z - z.mean(axis=0)) / z.std(axis=0)
        w = np.linalg.eigh(np.cov(z, rowvar=False))[1][:, -1]     # direction of the ridge
        score = z @ w
        for q in quantiles:
            i = int(np.argmin(np.abs(score - np.quantile(score, q))))
            out[f"ridge {a}/{b}, {int(round(100 * q))}th percentile"] = pooled[i]
    for k, c in enumerate(kept, start=1):
        out[f"chain {k}, last draw"] = c[-1]
    return names, out


def _smooth(run, name, xparam):
    """Smoother and shock decomposition at one parameter vector, in a run folder of its own."""
    cfg = replace(_config(run), name=name, progress=0)
    dest = paths.RUNS / name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(paths.RUNS / run / "mode", dest / "mode")
    (dest / "run_config.json").write_text(cfg.to_json())
    mode_mat = dest / "mode" / "mode.mat"
    m = sio.loadmat(mode_mat)
    m = {k: v for k, v in m.items() if not k.startswith("__")}
    m["xparam1"] = np.asarray(xparam, dtype=float).reshape(-1, 1)
    sio.savemat(mode_mat, m)
    out = pipeline.step_smooth(cfg)
    return name, out["return_code"]


def annual_contributions(run_dir, cfg, obs_index):
    """Annual contributions of the groups of shocks (percentage points), as in the report."""
    table = pd.read_csv(Path(run_dir) / "smooth" / "export" / "shock_decomposition.csv")
    groups = pipeline._ms(cfg)["shock_groups"]
    rows = []
    for v in VARIABLES:
        how, scale = report._unit(v)[:2]
        parts, total = results.group_decomposition(table, v, obs_index, groups)
        pa, ta = results.annual(parts, total, how)
        pa = (pa * scale).assign(Total=ta * scale)
        rows.append(pa.reset_index().melt(id_vars="year", var_name="group").assign(variable=v))
    return pd.concat(rows, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", default="eu27_energy_corr_mcmc_20261018", help="run with a mode and MCMC draws")
    parser.add_argument("--workers", type=int, default=4, help="Dynare processes at the same time")
    parser.add_argument("--years", type=int, nargs="+", default=[2021, 2022, 2023])
    parser.add_argument("--only", nargs="*", help="labels of the vectors to compute (default: all)")
    parser.add_argument("--keep", action="store_true", help="keep the run folder of every vector")
    args = parser.parse_args()

    cfg = _config(args.run)
    names, vecs = vectors(args.run)
    if args.only:
        vecs = {k: v for k, v in vecs.items() if k in args.only}
    labels = list(vecs)
    folders = {lab: f"{args.run}_rob{i:02d}" for i, lab in enumerate(labels)}
    with ProcessPoolExecutor(args.workers) as pool:
        done = list(pool.map(_smooth, [args.run] * len(labels), [folders[l] for l in labels],
                             [vecs[l] for l in labels]))
    failed = [n for n, rc in done if rc != 0]
    if failed:
        raise RuntimeError(f"Smoother failed for {failed}")

    obs, _, _, _ = pipeline._load_data(cfg)
    frames = [annual_contributions(paths.RUNS / folders[lab], cfg, obs.index).assign(vector=lab) for lab in labels]
    tab = pd.concat(frames, ignore_index=True)
    tab = tab[tab.year.isin(args.years)]
    out = paths.RUNS / args.run / "tables"
    out.mkdir(exist_ok=True)
    tab.to_csv(out / "robustness_decomposition.csv", index=False)
    pd.DataFrame(vecs, index=names).to_csv(out / "robustness_vectors.csv")

    # summary: contribution at the mode and its range over the other vectors
    wide = tab.pivot_table(index=["variable", "group", "year"], columns="vector", values="value")
    others = [c for c in wide.columns if c != "mode"]
    summary = pd.DataFrame({"mode": wide["mode"], "min": wide[others].min(axis=1), "max": wide[others].max(axis=1)})
    summary["max_abs_deviation"] = wide[others].sub(wide["mode"], axis=0).abs().max(axis=1)
    summary.round(3).to_csv(out / "robustness_summary.csv")
    with pd.option_context("display.width", 200, "display.max_rows", 200):
        print(summary.round(2).to_string())
    if not args.keep:
        for name in folders.values():
            shutil.rmtree(paths.RUNS / name, ignore_errors=True)
            shutil.rmtree(paths.WORK / name, ignore_errors=True)


if __name__ == "__main__":
    main()
