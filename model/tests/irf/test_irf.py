"""Read-only audit of saved QUEST3e first-order IRFs; Python standard library only.

Run from any directory: python -m unittest discover -s tests/irf -v
QUEST_IRF_STAGE=check selects starting values instead of the posterior mode.
"""
import csv
import math
import os
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
STAGE = os.environ.get('QUEST_IRF_STAGE', 'mode')
EXPORT = ROOT / 'runs_archiwum' / 'wczesniejsze' / 'eu27_energy' / STAGE / 'export'


def rows(name):
    with (EXPORT / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


class IRFTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = rows('irfs.csv')
        cls.irf = {}
        for row in cls.raw:
            key = (row['shock'], row['variable'])
            h = int(row['horizon'])
            if h in cls.irf.setdefault(key, {}):
                raise ValueError(f'Duplicate IRF observation: {key}, {h}')
            cls.irf[key][h] = float(row['value'])
        cls.par = {r['parameter']: float(r['value']) for r in rows('parameters.csv')}
        cls.ss = {r['variable']: float(r['value']) for r in rows('steady_state.csv')}

    def x(self, shock, variable, h):
        return 0.0 if h <= 0 else self.irf[shock, variable][h]

    def test_finite_and_complete(self):
        self.assertTrue(self.raw, 'Empty export')
        for key, values in self.irf.items():
            with self.subTest(pair=key):
                self.assertEqual(set(values), set(range(1, 41)))
                self.assertTrue(all(math.isfinite(x) for x in values.values()))
        for name, value in {**self.par, **self.ss}.items():
            with self.subTest(name=name):
                self.assertTrue(math.isfinite(value))
        # Dynare may omit exactly zero responses. Require the economic-test series
        # explicitly; never silently substitute zero for missing exported series.
        for shock, variable, _, _ in SIGN_CASES:
            self.assertIn((shock, variable), self.irf)

    def test_accounting_residual(self):
        self.assertLess(abs(self.ss['E_ACCRES']), 1e-10)
        found = [xs for (s, v), xs in self.irf.items() if v == 'E_ACCRES']
        self.assertTrue(found, 'Missing accounting residual IRFs')
        for xs in found:
            self.assertLess(max(map(abs, xs.values())), 1e-10)

    def test_linear_identities(self):
        # Exact first-order identities, tested over every exported shock.
        shocks = sorted({s for s, _ in self.irf})
        worst = {}
        for s in shocks:
            for h in range(1, 41):
                x = lambda v, lag=0: self.x(s, v, h + lag)
                equations = {
                    'energy_import_price': x('E_LPEMP')-x('E_LER')-x('E_ZPEW'),
                    'energy_inflation': x('E_PHIEN')-x('E_PHI')-x('E_LPEP')+x('E_LPEP', -1),
                    'consumer_inflation': x('E_PHIC')-x('E_PHI')-x('E_LPCP')+x('E_LPCP', -1),
                    'employment_growth': x('E_GL')-x('E_LL')+x('E_LL', -1),
                    'consumption_growth': x('E_GC')-x('E_GY')+x('E_PHIC')-x('E_PHI')-x('E_LCSN')+x('E_LCSN', -1),
                    'resource_constraint': x('E_PROFE')-sum(math.exp(self.ss[v])*x(v) for v in ['E_LCSN','E_LISN','E_LIGSN','E_LGSN'])-x('E_TBYN'),
                }
                if h < 40:
                    equations['real_interest_rate'] = x('E_R')-x('E_INOM')+x('E_PHI', 1)
                for name, residual in equations.items():
                    if name not in worst or abs(residual) > worst[name][0]:
                        worst[name] = (abs(residual), s, h)
        for name, (residual, s, h) in worst.items():
            with self.subTest(equation=name, shock=s, horizon=h):
                self.assertLess(residual, 1e-9)

    def test_energy_price_process(self):
        s = 'E_EPS_PEW'
        a, b = self.par['RHOPEW1'], self.par['RHOPEW2']
        self.assertLess(abs(a), 1)
        self.assertLess(abs(b), 1)
        sigma = self.par['stderr_' + s]
        self.assertGreater(sigma, 0)
        for h in range(1, 41):
            residual = self.x(s, 'E_ZPEW', h) - (a+b)*self.x(s, 'E_ZPEW', h-1) + a*b*self.x(s, 'E_ZPEW', h-2)
            self.assertAlmostEqual(residual, sigma if h == 1 else 0, delta=1e-9)


# Conditional economic expectations, not universal mathematical restrictions.
# (shock, variable, number of quarters summed, expected sign).
# Growth sums approximate log-level responses; rates are NOT annualised here.
SIGN_CASES = [
    ('E_EPS_PEW', 'E_LPEMP', 1, 1),
    ('E_EPS_PEW', 'E_LPEP', 1, 1),
    ('E_EPS_PEW', 'E_PHIC', 4, 1),
    ('E_EPS_PEW', 'E_GY', 8, -1),
    ('E_EPS_PEW', 'E_TBYN', 1, -1),
    ('E_EPS_PEW', 'E_EMSN', 1, 1),
    ('E_EPS_PEW', 'E_PROFE', 1, -1),
    ('E_EPS_M', 'E_INOM', 1, 1),
    ('E_EPS_M', 'E_GY', 4, -1),
    ('E_EPS_M', 'E_PHIC', 4, -1),
    ('E_EPS_M', 'E_GI', 4, -1),
    ('E_EPS_G', 'E_GG', 1, 1),
    ('E_EPS_G', 'E_GY', 4, 1),
    ('E_EPS_Y', 'E_GY', 4, 1),
    ('E_EPS_Y', 'E_PHIC', 4, -1),
    ('E_EPS_ETA', 'E_GY', 4, -1),
    ('E_EPS_ETA', 'E_PHIC', 4, 1),
    ('E_EPS_RPREMK', 'E_GI', 4, -1),
]


def sign_test(shock, variable, quarters, sign):
    def test(self):
        value = sum(self.x(shock, variable, h) for h in range(1, quarters+1))
        self.assertGreater(sign*value, 1e-10,
                           f'{shock}: sum({variable},1:{quarters})={value}; expected sign {sign}')
    return test


for _s, _v, _h, _sign in SIGN_CASES:
    setattr(IRFTests, f'test_sign_{_s}_{_v}_{_h}q', sign_test(_s, _v, _h, _sign))


if __name__ == '__main__':
    unittest.main(verbosity=2)
