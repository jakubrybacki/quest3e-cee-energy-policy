"""Step 3: Two-stage adaptive MCMC at an existing mode (pilot + main chains, posterior IRFs, and report).

python scripts/03_sample_mcmc_adaptive.py --source eu27_energy_tighter_priors_20261007 --name eu27_energy_adaptive_20261018
python scripts/03_sample_mcmc_adaptive.py --source eu27_energy_corr_20261018 --name eu27_energy_corr_mcmc_20261018 \
    --proposal-from eu27_energy_adaptive_20261018_pilot --reference eu27_baseline_rc_20261018 --parallel

1. proposal of the pilot = covariance of the retained draws of the source run (or of --proposal-from),
   pooled over its chains
2. pilot: new chains from the source mode with that proposal; its retained draws give the
   proposal of the main run
3. main: new chains, --main draws each, the first --drop share discarded; while the criterion
   (rank-normalized split R-hat < 1.01, bulk and tail ESS >= 400) fails, --step draws per chain
   are added, up to --max
4. posterior statistics and IRFs on the final chains, then the report

With the inverse Hessian as proposal the slowest parameters of the earlier runs needed millions of
draws (integrated autocorrelation time up to 41,000). With a proposal close to the posterior
covariance an optimally scaled random walk in 70 dimensions has an autocorrelation time of about
70 / 0.3 = 233 (Roberts, Gelman and Gilks 1997), so ESS 400 over 4 chains needs about 30,000 draws
per chain after a 20% burn-in. The number of draws follows from the measured mixing.

With --parallel every chain runs in its own Dynare process (pipeline.step_mcmc_parallel) and tunes its
own scale; the chains are merged into one sampler before the diagnostics and the posterior statistics.
"""
import argparse
import json
import os
import shutil
import sys
import sysconfig
import traceback
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_RUNTIME = ROOT / ".runtime/python"
if any((_RUNTIME / "numpy/_core").glob("*" + (sysconfig.get_config_var("EXT_SUFFIX") or ".pyd"))):
    sys.path.insert(0, str(_RUNTIME))

import numpy as np
import scipy.io as sio

from quest3 import data_build, paths, pipeline, report


def _names(run):
    """Names of the estimated parameters in the mode file of a run (without Dynare 7's "stderr " prefix)."""
    mode = sio.loadmat(paths.RUNS / run / "mode" / "mode.mat", squeeze_me=True)
    return [str(x).strip().removeprefix("stderr ") for x in np.atleast_1d(mode["parameter_names"])]


def pooled_draws(run, drop=0.5):
    """Retained draws of all chains of a run, stacked (draws x parameters), and the parameter names."""
    mdir = paths.RUNS / run / "mcmc" / "metropolis"
    chains = {}
    for f in sorted(mdir.glob("quest3_mh*_blck*.mat"), key=lambda q: int(q.stem.split("_mh")[1].split("_blck")[0])):
        chains.setdefault(int(f.stem.split("_blck")[1]), []).append(np.atleast_2d(sio.loadmat(f)["x2"]))
    if not chains:
        raise FileNotFoundError(f"No stored draws in {mdir}")
    draws = [np.vstack(v) for _, v in sorted(chains.items())]
    n = min(len(d) for d in draws)
    kept = np.vstack([d[int(drop * n):n] for d in draws])
    return kept, _names(run)


def new_run(cfg, source, with_smooth):
    """Run folder that reuses the mode (and smoother) of ``source``; never overwrites a run."""
    dest = pipeline.run_root(cfg)
    dest.mkdir(parents=True, exist_ok=False)
    shutil.copytree(paths.RUNS / source / "mode", dest / "mode")
    if with_smooth:
        shutil.copytree(paths.RUNS / source / "smooth", dest / "smooth")
    (dest / "run_config.json").write_text(cfg.to_json())
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", default="eu27_energy_tighter_priors_20261007",
                        help="run whose mode (and smoother) the chains start from")
    parser.add_argument("--proposal-from", help="run whose draws give the proposal of the pilot (default: --source); "
                                                "'hessian' = the inverse Hessian at the mode, for a first run without draws")
    parser.add_argument("--name", default="eu27_energy_adaptive_20261018")
    parser.add_argument("--reference", default="eu27_baseline", help="QUEST III run compared in figure F34")
    parser.add_argument("--pilot", type=int, default=10000)
    parser.add_argument("--main", type=int, default=30000)
    parser.add_argument("--step", type=int, default=10000)
    parser.add_argument("--max", type=int, default=60000)
    parser.add_argument("--drop", type=float, default=0.2)
    parser.add_argument("--jscale", type=float, default=0.0, help="0 = tune the scale to 25%% acceptance")
    parser.add_argument("--tune-pilot", type=int, default=30000, help="draws of the scale tuning before the pilot")
    parser.add_argument("--tune-main", type=int, default=10000, help="draws of the scale tuning before the main run")
    parser.add_argument("--tune-guess", type=float, default=0.28, help="starting value of the scale tuning of the pilot")
    parser.add_argument("--parallel", action="store_true", help="run every chain in its own Dynare process")
    parser.add_argument("--no-report", action="store_true")
    args = parser.parse_args()

    raw = json.loads((paths.RUNS / args.source / "run_config.json").read_text())
    raw["data"] = data_build.DataConfig(**raw["data"])
    src = pipeline.RunConfig(**raw)
    # the scale of a random walk with the posterior covariance is near 2.38 / sqrt(d) (d = 70)
    cfg = replace(src, name=args.name, start_from=args.reference, mh_replic=args.max, mh_drop=args.drop,
                  mh_jscale=args.jscale, mh_tune_guess=args.tune_guess, mh_tune_maxiter=args.tune_main,
                  seed=src.seed + 12)
    pilot = replace(cfg, name=args.name + "_pilot", mh_replic=args.pilot, mh_drop=0.5,
                    mh_tune_maxiter=args.tune_pilot, seed=src.seed + 11)
    dest = new_run(cfg, args.source, with_smooth=True)
    new_run(pilot, args.source, with_smooth=False)
    proposal_from = args.proposal_from or args.source
    state = {"state": "running", "pid": os.getpid(), "source": args.source, "pilot": pilot.name,
             "proposal_from": proposal_from, "parallel": args.parallel,
             "plan": dict(pilot=args.pilot, main=args.main, step=args.step, max=args.max, drop=args.drop)}
    sample = pipeline.step_mcmc_parallel if args.parallel else (
        lambda c, **kw: pipeline.step_mcmc(c, bayesian_irf=False, **kw))

    def save(**items):
        state.update(items)
        (dest / "progress.json").write_text(json.dumps(state, indent=2, default=str))
        print(json.dumps(items, default=str), flush=True)

    def brief(out):
        c = out.get("chains") or {}
        return {k: c.get(k) for k in ("draws_per_chain", "rhat_max", "ess_bulk_min", "ess_tail_min", "converged")} | {
            "failing": len(c.get("failing_parameters", [])), "seconds": out.get("seconds"),
            "acceptance": (out.get("log") or {}).get("acceptance_ratio_by_chain"),
            "jscale": (out.get("log") or {}).get("mh_jscale") or (out.get("log") or {}).get("mh_jscale_by_chain")}

    try:
        if proposal_from == "hessian":
            cov = None
            save(stage="pilot", proposal_from="inverse Hessian at the mode")
        else:
            draws, names = pooled_draws(proposal_from)
            if names != _names(args.source) or len(names) != draws.shape[1]:
                raise ValueError(f"{proposal_from}: parameters differ from the mode of {args.source}")
            cov = np.cov(draws, rowvar=False)
            save(stage="pilot", proposal_from=f"{proposal_from}: {draws.shape[0]} pooled draws")
        out = sample(pilot, mh_replic=args.pilot, proposal_cov=cov)
        if out["return_code"] != 0:
            raise RuntimeError(f"Pilot failed: {out}")
        save(pilot_result=brief(out))
        log = out.get("log") or {}
        scales = [s for s in log.get("mh_jscale_by_chain") or [] if s]
        tuned = log.get("mh_jscale") or (float(np.median(scales)) if scales else 0)
        if tuned and not args.jscale:
            cfg = replace(cfg, mh_tune_guess=tuned)      # main run tunes from the pilot's scale

        draws, _ = pooled_draws(pilot.name)
        save(stage="main", proposal_from=f"{pilot.name}: {draws.shape[0]} pooled draws")
        out = sample(cfg, mh_replic=args.main, proposal_cov=np.cov(draws, rowvar=False))
        if out["return_code"] != 0:
            raise RuntimeError(f"Main run failed: {out}")
        pieces = [brief(out)]
        save(main_result=pieces)
        have = pieces[-1]["draws_per_chain"] or 0
        while not pieces[-1]["converged"] and args.step > 0 and have < args.max:
            out = sample(cfg, resume=True, mh_replic=min(args.step, args.max - have))
            if out["return_code"] != 0:
                raise RuntimeError(f"Extension failed: {out}")
            pieces.append(brief(out))
            have = pieces[-1]["draws_per_chain"] or have
            save(main_result=pieces)

        save(stage="posterior statistics")
        out = pipeline.step_mcmc(cfg, resume=True, mh_replic=0, bayesian_irf=True)
        if out["return_code"] != 0:
            raise RuntimeError(f"Posterior statistics failed: {out}")
        final = brief(out)
        if not args.no_report:
            save(stage="report", final=final)
            report.build(cfg)
        save(state="done" if final["converged"] else "not_converged", stage="finished", final=final,
             failing_parameters=(out.get("chains") or {}).get("failing_parameters"))
    except Exception:
        save(state="failed", traceback=traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
