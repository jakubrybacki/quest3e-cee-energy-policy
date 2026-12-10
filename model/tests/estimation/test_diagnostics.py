import unittest
import numpy as np
from quest3.diagnostics import summarize


class DiagnosticsTests(unittest.TestCase):
    def test_independent_chains_pass(self):
        x = np.random.default_rng(5).normal(size=(4, 2000, 2))
        self.assertTrue(summarize(x, ['a', 'b'])[1]['converged'])

    def test_separated_chains_fail(self):
        x = np.random.default_rng(5).normal(size=(4, 2000, 1))
        x[0] += 8
        self.assertFalse(summarize(x, ['a'])[1]['converged'])

    def test_stuck_chains_fail(self):
        x = np.ones((4, 100, 1))
        self.assertFalse(summarize(x, ['a'])[1]['converged'])

    def test_nonfinite_rejected(self):
        x = np.ones((4, 100, 1)); x[0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            summarize(x, ['a'])

    def test_two_chains_not_accepted(self):
        x = np.random.default_rng(5).normal(size=(2, 2000, 1))
        self.assertFalse(summarize(x, ['a'])[1]['converged'])


class IntegrationGuards(unittest.TestCase):
    def test_dynare_rank_messages(self):
        from quest3.engine import rank_condition_verified
        self.assertTrue(rank_condition_verified('The rank condition is verified.'))
        self.assertTrue(rank_condition_verified('The order and rank conditions are verified.'))
        self.assertFalse(rank_condition_verified('The rank condition is not verified.'))

    def test_config_rejects_path_traversal(self):
        from quest3.pipeline import RunConfig
        with self.assertRaises(ValueError):
            RunConfig(name='../old_run')

    def test_generated_model_rechecks_final_parameters(self):
        from quest3.modfile import build_mod
        from quest3 import spec
        text = build_mod(title='test', calibration=spec.CALIBRATION_EA2009,
                         init_estimated=spec.INIT_ESTIMATED, fixed_shocks=spec.FIXED_SHOCKS_EA2009,
                         estimation_calls=[dict(mode_compute=0)], stoch_simul=dict(order=1, irf=40), seed=42)
        self.assertIn('set_dynare_seed(42);', text)
        self.assertGreater(text.rfind('check;'), text.index('estimation('))
        self.assertIn("fullfile(pwd, 'export')", text)


class Dynare7Names(unittest.TestCase):
    def test_shock_prefix_in_proposal(self):
        import tempfile
        from pathlib import Path
        from scipy.io import savemat, loadmat
        from quest3.pipeline import _proposal_mode_file
        with tempfile.TemporaryDirectory() as temp:
            src, dst = Path(temp)/'source.mat', Path(temp)/'proposal.mat'
            savemat(src, dict(hh=np.diag([-1., 2.]), xparam1=np.array([.1, .5]),
                             parameter_names=np.array(['stderr E_EPS_C', 'HABE'], dtype=object)))
            priors = [('E_EPS_C', 'stderr', 'GAMMA_PDF', .1, .03), ('HABE', 'parameter', 'BETA_PDF', .5, .1)]
            self.assertEqual(_proposal_mode_file(src, dst, priors), 1)
            self.assertGreater(np.linalg.eigvalsh(loadmat(dst)['hh']).min(), 0)
            self.assertIn('stderr E_EPS_C', str(loadmat(dst)['parameter_names']))
