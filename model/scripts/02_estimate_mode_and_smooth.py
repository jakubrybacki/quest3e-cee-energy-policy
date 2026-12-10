"""Step 2: Estimate the posterior mode and compute the Kalman smoother & shock decomposition.

Re-estimates an existing specification under a new run name, without overwriting its results:

python scripts/02_estimate_mode_and_smooth.py --name eu27_energy_reestimate_20261006
python scripts/02_estimate_mode_and_smooth.py --base eu27_baseline --name eu27_baseline_rc_20261018 --rate-constant \
    --starts authors_mode --no-mcmc
python scripts/02_estimate_mode_and_smooth.py --base eu27_energy_tighter_priors_20261007 --name eu27_energy_corr_20261018 \
    --rate-constant --starts eu27_energy_tighter_priors_20261007 eu27_baseline --parallel --no-mcmc

The specification (model, data, calibration, priors, likelihood sample) is that of the published mode
of --base; --betae, --rate-constant and --priors-file change it. The mode is searched from every starting point in
--starts and the best one with a positive definite Hessian is kept. With --no-mcmc the script stops
after the smoother, and scripts/03_sample_mcmc_adaptive.py samples the posterior at that mode.
"""
import argparse
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import shutil
import sys
import sysconfig
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# the bundled packages are compiled for one Python version; use them only with that version
_RUNTIME = ROOT / '.runtime/python'
if any((_RUNTIME / 'numpy/_core').glob('*' + (sysconfig.get_config_var('EXT_SUFFIX') or '.pyd'))):
    sys.path.insert(0, str(_RUNTIME))

from quest3 import data_build, engine, paths, pipeline, report


def search(candidate):
    """Mode search from one starting point (module level, so that it can run in its own process)."""
    result = pipeline.step_mode(candidate)
    values = result.get('log', {}).get('final_minus_log_posterior', [])
    return {'name': candidate.name, 'start_from': candidate.start_from, 'result': result,
            'objective': values[-1] if values else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--name', default='eu27_energy_reestimate_20261006')
    parser.add_argument('--base', default='eu27_energy', help='run whose published mode gives the specification')
    parser.add_argument('--betae', type=float, help='discount factor; 0 = from the mean real interest rate of the sample')
    parser.add_argument('--rate-constant', action='store_true',
                        help='shift both short rates by the constants of their measurement equations')
    parser.add_argument('--draws', type=int, default=100000)
    parser.add_argument('--priors-file', type=Path, help='JSON mapping parameter names to [mean, standard deviation]')
    parser.add_argument('--starts', nargs='+', default=['eu27_energy', 'eu27_baseline'],
                        help='starting points of the mode search: run names, authors_mode or prior_mean')
    parser.add_argument('--parallel', action='store_true', help='search the modes from all starts at the same time')
    parser.add_argument('--no-mcmc', action='store_true', help='stop after the smoother')
    args = parser.parse_args()
    raw = json.loads((ROOT / 'runs' / args.base / 'mode/run_config.json').read_text())
    raw['data'] = data_build.DataConfig(**raw['data'])
    if args.betae is not None:
        raw['data'] = replace(raw['data'], betae=args.betae)
    if args.rate_constant:
        raw['data'] = replace(raw['data'], rate_constant=True)
    cfg = replace(pipeline.RunConfig(**raw), name=args.name,
                  mh_nblocks=4, mh_replic=args.draws, mh_jscale=0,
                  mode_tolfun=1e-5, newrat_tolfun=1e-4, newrat_maxiter=150, progress=30)
    if args.priors_file:
        cfg = replace(cfg, priors=json.loads(args.priors_file.read_text(encoding='utf-8')))
    cfg = replace(cfg, start_from=args.starts[0])
    pipeline._ms(cfg)  # validate overrides before creating a run
    dest = pipeline.run_root(cfg)
    dest.mkdir(parents=True, exist_ok=False)  # fail rather than overwrite a run
    (dest / 'run_config.json').write_text(cfg.to_json())
    state = {'state': 'starting', 'pid': os.getpid(), 'run': cfg.name, 'base': args.base,
             'backend': os.environ.get('QUEST_BACKEND', 'matlab' if os.name == 'nt' else 'octave'),
             'work': str(paths.WORK / cfg.name)}
    def save(**items):
        state.update(items)
        (dest / 'progress.json').write_text(json.dumps(state, indent=2, default=str))
        print(json.dumps(items, default=str), flush=True)
    try:
        engine.ensure_dynare()
        import arviz_stats  # fail before expensive work if diagnostics are unavailable
        data_dir = pipeline.dataset_dir(cfg)
        if not data_dir.exists():
            raise FileNotFoundError(f'Existing dataset required: {data_dir}')
        inputs = [data_dir] + list((ROOT / 'quest3').glob('*.py')) + list((ROOT / 'quest3/dynare').glob('*'))
        (dest / 'input_sha256.json').write_text(json.dumps({str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs if p.is_file()}, indent=2))
        save(state='running', stage='check')
        check = pipeline.step_check(cfg)
        if not check['ok']:
            raise RuntimeError(f'Initial solution failed: {check}')
        # Different economic starting points; never combine draws across modes.
        starts = [replace(cfg, name=cfg.name + f'_start{i+1}', start_from=start) for i, start in enumerate(args.starts)]
        for candidate in starts:
            if pipeline.run_root(candidate).exists():
                raise FileExistsError(pipeline.run_root(candidate))

        save(stage='mode', candidates=[c.name for c in starts], parallel=args.parallel)
        if args.parallel:
            # one process per start: the numerical libraries are not used from several threads at once
            with ProcessPoolExecutor(len(starts)) as pool:
                candidates = list(pool.map(search, starts))
        else:
            candidates = []
            for candidate in starts:
                candidates.append(search(candidate))
                save(mode_candidates=candidates)
        save(mode_candidates=candidates)
        good = [c for c in candidates if c['result']['return_code'] == 0 and c['objective'] is not None and c['result']['hessian_positive_definite']]
        if not good:
            raise RuntimeError('No successful mode with a positive definite Hessian')
        best = min(good, key=lambda c: c['objective'])
        shutil.copytree(paths.RUNS / best['name'] / 'mode', dest / 'mode')
        # Scientific specification is identical; retain candidate provenance separately.
        (dest / 'mode/run_config.json').write_text(cfg.to_json())
        save(stage='smooth', selected_mode=best['name'])
        result = pipeline.step_smooth(cfg)
        if result['return_code'] != 0:
            raise RuntimeError(f'Smoother failed: {result}')
        if args.no_mcmc:
            save(state='done', stage='smoother finished; sample with scripts/03_sample_mcmc_adaptive.py')
            return
        save(stage='mcmc')
        result = pipeline.step_mcmc_chunks(cfg, chunk=20000)
        if result['return_code'] != 0:
            raise RuntimeError(f'MCMC failed: {result}')
        save(stage='report', diagnostics=result.get('chains'))
        report.build(cfg)
        save(state='done' if pipeline.step_done(cfg, 'mcmc') else 'not_converged', stage='finished')
    except Exception:
        save(state='failed', traceback=traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
