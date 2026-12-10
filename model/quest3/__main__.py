# -*- coding: utf-8 -*-
"""Command line: ``python -m quest3 <command> [options]`` (run from the project folder).

Commands: install, validate, data, check, mode, smooth, mcmc, report, all.
"""
import argparse
import json

from . import data_build, engine, pipeline, validate


def main():
    p = argparse.ArgumentParser(prog="quest3", description=__doc__)
    p.add_argument("command", choices=["install", "validate", "data", "check", "mode", "smooth",
                                       "mcmc", "report", "all"])
    p.add_argument("--name", default="eu27_baseline", help="run name (folder under runs/)")
    p.add_argument("--model", default="quest3", choices=["quest3", "quest3e"],
                   help="quest3 = original model, quest3e = with the energy block and pandemic shocks")
    p.add_argument("--likelihood-end", default="", help='"" = est-end, "end" = last available quarter')
    p.add_argument("--geo", default="EU27_2020", help="Eurostat code of the economy")
    p.add_argument("--est-start", default="1999Q1")
    p.add_argument("--est-end", default="2019Q4")
    p.add_argument("--start-from", default="authors_mode")
    p.add_argument("--mh-replic", type=int, default=100000)
    p.add_argument("--mh-nblocks", type=int, default=4)
    p.add_argument("--mh-jscale", type=float, default=0.0)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--full-mcmc", action="store_true", help="long chains (pipeline.FULL_MCMC)")
    p.add_argument("--refresh", action="store_true", help="download the data again")
    p.add_argument("--progress", type=int, default=60, help="seconds between status lines")
    a = p.parse_args()

    if a.command == "install":
        print(engine.ensure_dynare())
        return
    if a.command == "validate":
        print(json.dumps(validate.run("evaluate"), indent=1))
        return
    cfg = pipeline.RunConfig(name=a.name, model=a.model, likelihood_end=a.likelihood_end,
                             start_from=a.start_from, mh_replic=a.mh_replic, mh_nblocks=a.mh_nblocks, mh_jscale=a.mh_jscale, progress=a.progress,
                             data=data_build.DataConfig(geo=a.geo, est_start=a.est_start, est_end=a.est_end))
    if a.full_mcmc:
        cfg.mh_replic = pipeline.FULL_MCMC["mh_replic"]
        cfg.mh_nblocks = pipeline.FULL_MCMC["mh_nblocks"]
        cfg.mh_jscale = pipeline.FULL_MCMC["mh_jscale"]
    steps = {"data": lambda: str(pipeline.step_data(cfg, refresh=a.refresh)),
             "check": lambda: pipeline.step_check(cfg), "mode": lambda: pipeline.step_mode(cfg),
             "smooth": lambda: pipeline.step_smooth(cfg), "mcmc": lambda: pipeline.step_mcmc(cfg, resume=a.resume),
             "report": lambda: __import__("quest3.report", fromlist=["build"]).build(cfg),
             "all": lambda: pipeline.run_all(cfg)}
    print(json.dumps(steps[a.command](), indent=1, default=str))


if __name__ == "__main__":
    main()
