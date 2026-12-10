"""Step 5 (Helper): Resume a saved standard MCMC run from its published mode, preserving optimisation results.

Usage:
  python scripts/05_resume_mcmc.py --name <run_name>
"""
import argparse
import json
import os
from pathlib import Path
import sys
import sysconfig
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_RUNTIME = ROOT / '.runtime/python'
if any((_RUNTIME / 'numpy/_core').glob('*' + (sysconfig.get_config_var('EXT_SUFFIX') or '.pyd'))):
    sys.path.insert(0, str(_RUNTIME))

from quest3 import pipeline, data_build, report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--name', required=True)
    args = parser.parse_args()
    root = ROOT / 'runs' / args.name
    raw = json.loads((root / 'run_config.json').read_text())
    raw['data'] = data_build.DataConfig(**raw['data'])
    cfg = pipeline.RunConfig(**raw)
    if cfg.name != args.name:
        raise ValueError('Run name differs from saved configuration')
    pipeline._published_mode(cfg)
    state = json.loads((root / 'progress.json').read_text())
    def save(**items):
        state.update(items)
        (root / 'progress.json').write_text(json.dumps(state, indent=2, default=str))
        print(json.dumps(items, default=str), flush=True)
    if state.get('traceback'):
        state.setdefault('previous_failures', []).append(state.pop('traceback'))
    try:
        save(state='running', stage='mcmc', pid=os.getpid())
        result = pipeline.step_mcmc_chunks(cfg, chunk=20000)
        if result['return_code'] != 0:
            raise RuntimeError(str(result))
        save(stage='report', diagnostics=result.get('chains'))
        report.build(cfg)
        save(state='done' if pipeline.step_done(cfg, 'mcmc') else 'not_converged', stage='finished')
    except Exception:
        save(state='failed', traceback=traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
