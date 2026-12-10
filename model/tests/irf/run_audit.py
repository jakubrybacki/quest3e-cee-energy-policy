"""Run saved-output tests at starting values and mode; record logs and provenance."""
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import unittest
import test_irf

ROOT = test_irf.ROOT
OUT = Path(__file__).resolve().parent / 'results'


def main():
    OUT.mkdir(exist_ok=True)
    report = {'scope': 'Saved exports only; no new Dynare solution or estimation',
              'tests': {}, 'logs': {}, 'sha256': {}}
    run_dir = ROOT / 'runs_archiwum' / 'wczesniejsze' / 'eu27_energy'
    for stage in ['check', 'mode']:
        test_irf.EXPORT = run_dir / stage / 'export'
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromModule(test_irf))
        (OUT / f'{stage}_tests.txt').write_text(stream.getvalue(), encoding='utf-8')
        report['tests'][stage] = {'run': result.testsRun, 'failures': len(result.failures),
                                  'errors': len(result.errors), 'passed': result.wasSuccessful()}
    for p in sorted((ROOT / 'runs').glob('*/*/quest3_console.log')):
        text = p.read_text(errors='replace')
        lines = text.splitlines()
        report['logs'][p.relative_to(ROOT).as_posix()] = {
            'bk': [ln for ln in lines if 'eigenvalue(s)' in ln or 'rank condition' in ln],
            'warnings': dict(collections.Counter(ln for ln in lines if ln.startswith('warning:') and 'called from' not in ln)),
            'errors': [ln for ln in lines if re.match(r'\s*error:', ln, re.I)],
            'hessian': [ln for ln in lines if 'Hessian eigenvalue' in ln],
        }
    p = run_dir / 'mcmc/export/mcmc_diagnostics.csv'
    with p.open() as stream:
        diagnostics = list(csv.DictReader(stream))
    rhats = {r['name']: float(r['rhat']) for r in diagnostics}
    report['mcmc'] = {'parameters': len(rhats), 'rhat_max': max(rhats.values()),
                      'above_1_1': sum(x > 1.1 for x in rhats.values()),
                      'worst_parameter': max(rhats, key=rhats.get),
                      'convergence_accepted': False if max(rhats.values()) > 1.1 else None,
                      'note': 'Classical exported Rhat; passing this screen alone does not establish convergence.'}
    inputs = list((ROOT / 'runs').glob('*/*/quest3_console.log'))
    inputs += list(run_dir.glob('*/export/*.csv'))
    inputs += list((ROOT / 'quest3/dynare').glob('quest3e*.inc'))
    for p in inputs:
        report['sha256'][p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT / 'audit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k in ['tests','mcmc']}, indent=2))
    return 0 if all(r['passed'] for r in report['tests'].values()) and report['mcmc']['convergence_accepted'] is True else 1


if __name__ == '__main__':
    raise SystemExit(main())
