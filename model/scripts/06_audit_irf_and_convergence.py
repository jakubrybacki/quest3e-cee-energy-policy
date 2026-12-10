"""Step 6 (Audit & Tests): Run unit tests for MCMC diagnostics and IRF / accounting identity audits.

Usage:
  python scripts/06_audit_irf_and_convergence.py
  python scripts/06_audit_irf_and_convergence.py --stage check
  python scripts/06_audit_irf_and_convergence.py --full-audit
"""
import argparse
import os
import subprocess
import sys
import sysconfig
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_RUNTIME = ROOT / ".runtime/python"
if any((_RUNTIME / "numpy/_core").glob("*" + (sysconfig.get_config_var("EXT_SUFFIX") or ".pyd"))):
    sys.path.insert(0, str(_RUNTIME))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=["mode", "check"], default="mode",
                        help="IRF stage to test in test_irf.py (default: mode)")
    parser.add_argument("--full-audit", action="store_true",
                        help="Also execute tests/irf/run_audit.py and update tests/irf/results/audit.json")
    args = parser.parse_args()

    os.environ["QUEST_IRF_STAGE"] = args.stage
    suite = unittest.TestSuite()
    loader = unittest.defaultTestLoader
    for folder in (ROOT / "tests" / "estimation", ROOT / "tests" / "irf"):
        if folder.exists():
            suite.addTests(loader.discover(str(folder), top_level_dir=str(folder)))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    if args.full_audit:
        audit_script = ROOT / "tests" / "irf" / "run_audit.py"
        subprocess.run([sys.executable, str(audit_script)], check=False)

    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
