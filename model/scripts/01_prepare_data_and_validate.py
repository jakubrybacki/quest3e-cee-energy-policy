"""Step 1: Build (or verify) the dataset of observables and optionally run model validation checks.

Usage examples:
  python scripts/01_prepare_data_and_validate.py
  python scripts/01_prepare_data_and_validate.py --rate-constant
  python scripts/01_prepare_data_and_validate.py --validate --nesting-base eu27_baseline
  python scripts/01_prepare_data_and_validate.py --refresh
"""
import argparse
import json
from pathlib import Path
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_RUNTIME = ROOT / ".runtime/python"
if any((_RUNTIME / "numpy/_core").glob("*" + (sysconfig.get_config_var("EXT_SUFFIX") or ".pyd"))):
    sys.path.insert(0, str(_RUNTIME))

from quest3 import data_build, engine, paths, pipeline, spec, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--geo", default="EU27_2020", help="Eurostat code of the economy (default: EU27_2020)")
    parser.add_argument("--est-start", default="1999Q1", help="First quarter of the estimation sample")
    parser.add_argument("--est-end", default="2019Q4", help="Last quarter for trends and baseline estimation")
    parser.add_argument("--rate-constant", action="store_true",
                        help="Shift domestic and foreign short rates by measurement equation constants")
    parser.add_argument("--betae", type=float, default=0.996, help="Discount factor (default: 0.996)")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw series from Eurostat API and rebuild")
    parser.add_argument("--validate", action="store_true",
                        help="Run Dynare replication check against Ratto et al. (2009) and nesting check")
    parser.add_argument("--nesting-base", default="eu27_baseline",
                        help="Baseline run used for the zero-energy nesting check when --validate is set")
    args = parser.parse_args()

    data_cfg = data_build.DataConfig(
        geo=args.geo,
        est_start=args.est_start,
        est_end=args.est_end,
        betae=args.betae,
        rate_constant=args.rate_constant,
    )
    cfg = pipeline.RunConfig(name="data_prep", model="quest3e", data=data_cfg)

    out_dir = pipeline.step_data(cfg, refresh=args.refresh)
    obs, cal, fixed, extra = pipeline._load_data(cfg)
    summary = {
        "stage": "01_prepare_data_and_validate",
        "dataset_dir": str(out_dir),
        "sample_range": f"{obs.index[0]} - {obs.index[-1]}",
        "shape": list(obs.shape),
        "rate_constant": args.rate_constant,
    }

    if args.validate:
        engine.ensure_dynare()
        rep = validate.run("evaluate")
        summary["replication_ea2009"] = {
            "log_posterior": rep["log_posterior"],
            "log_posterior_authors": rep["log_posterior_authors"],
            "mode_all_match": rep["mode_all_match"],
            "n_parameters": len(spec.PRIORS),
            "seconds": rep["seconds"],
        }
        if not rep["mode_all_match"]:
            raise RuntimeError(f"Replication of Ratto et al. (2009) failed: {rep}")

        start_mode = paths.RUNS / args.nesting_base / "mode" / "export" / "estimates.csv"
        if start_mode.exists():
            nest = validate.nesting(args.nesting_base)
            summary["nesting_check"] = {
                "base_run": args.nesting_base,
                "log_posterior_energy": nest.get("log_posterior_energy"),
                "log_posterior_base": nest.get("log_posterior_base"),
                "irf_max_abs_diff": nest.get("irf_max_abs_diff"),
                "passed": nest.get("passed"),
            }
            if not nest.get("passed"):
                raise RuntimeError(f"Nesting check failed: {nest}")

    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
