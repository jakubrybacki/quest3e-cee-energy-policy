# -*- coding: utf-8 -*-
"""Install and run Dynare (on GNU Octave) and read its console log."""
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

DYNARE_CANDIDATES = ["/usr/lib/dynare/matlab", "/usr/share/dynare/matlab",
                     "/usr/local/lib/dynare/matlab", "/opt/dynare/matlab"]
if os.name == "nt":
    DYNARE_CANDIDATES = [str(p) for p in sorted(Path("C:/dynare").glob("*/matlab"), reverse=True)] + DYNARE_CANDIDATES
APT_PACKAGES = "dynare octave octave-statistics octave-optim octave-io octave-control"


def dynare_matlab_path():
    env = os.environ.get("DYNARE_MATLAB_PATH")
    for p in ([env] if env else []) + DYNARE_CANDIDATES:
        if p and Path(p, "dynare.m").exists():
            return p
    return None


def dynare_version():
    """(major, minor) of the Dynare in use, read from its folder name (C:/dynare/6.3/matlab), or None."""
    p = dynare_matlab_path()
    m = re.fullmatch(r"(\d+)\.(\d+)(?:\.\d+)?", Path(p).parent.name) if p else None
    return (int(m.group(1)), int(m.group(2))) if m else None


def ensure_dynare(verbose=True):
    """Install Octave and Dynare with apt when they are missing (Colab / Debian / Ubuntu)."""
    if (shutil.which("octave") or shutil.which("matlab")) and dynare_matlab_path():
        return dynare_matlab_path()
    if os.name == "nt":
        raise RuntimeError("Install MATLAB or Octave and set DYNARE_MATLAB_PATH to the folder containing dynare.m")
    if verbose:
        print("Installing Octave and Dynare (about one minute) ...", flush=True)
    t0 = time.time()
    cmd = ("export DEBIAN_FRONTEND=noninteractive; apt-get update -qq && "
           f"apt-get install -y -qq --no-install-recommends {APT_PACKAGES}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if not (shutil.which("octave") and dynare_matlab_path()):
        raise RuntimeError("Dynare installation failed:\n" + (r.stdout + r.stderr)[-2000:])
    if verbose:
        print(f"Installed in {time.time() - t0:.0f} s: {dynare_matlab_path()}", flush=True)
    return dynare_matlab_path()


def progress_line(log_path):
    """One-line summary of where a running Dynare job is (optimiser iteration or last log line)."""
    try:
        text = Path(log_path).read_text(errors="replace")
    except OSError:
        return "starting"
    mh = re.findall(r"Metropolis-Hastings \((\d+)/(\d+)\) Current acceptance ratio ([\d.]+)\s+(\d+)% done", text)
    if mh:
        i, n, acc, done = mh[-1]
        return f"MCMC: chain {i} of {n}, {done}% done, acceptance ratio {acc}"
    sweeps = re.findall(r"FVAL\s+([-\d.]+)", text)
    if sweeps:
        return f"mode search (newrat): sweep {len(sweeps)}, log posterior {-float(sweeps[-1]):.2f}"
    its = re.findall(r"f at the beginning of new iteration,\s*([-\d.]+)", text)
    if its:
        return f"mode search (csminwel): iteration {len(its)}, log posterior {-float(its[-1]):.2f}"
    lines = [ln.strip() for ln in text.replace("\b", "").splitlines() if ln.strip()]
    return lines[-1][:110] if lines else ""


def _backend_command(code):
    """Command line that runs MATLAB or Octave statements without a window (QUEST_BACKEND selects)."""
    backend = os.environ.get("QUEST_BACKEND", "matlab" if os.name == "nt" else "octave")
    executable = shutil.which(backend)
    if backend not in ("matlab", "octave") or executable is None:
        raise RuntimeError(f"Unavailable QUEST_BACKEND: {backend}")
    # QUEST_MATLAB_NOJVM=1 starts MATLAB without Java, which Dynare does not need (about 150 MB less per process)
    nojvm = ["-nojvm"] if os.environ.get("QUEST_MATLAB_NOJVM") == "1" else []
    return ([executable, *nojvm, "-batch", code] if backend == "matlab" else
            [executable, "--no-gui", "--no-window-system", "--quiet", "--eval", code])


def run_matlab(run_dir, code, log_name="matlab_console.log"):
    """Run MATLAB or Octave statements in ``run_dir``; the output goes to ``log_name``. Returns the return code."""
    with open(Path(run_dir) / log_name, "w") as f:
        return subprocess.run(_backend_command(code), cwd=run_dir, stdout=f, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0).returncode


def run_dynare(run_dir, modname, flags="console nograph nointeractive", timeout=None,
               pre="", post="", progress=0):
    """Run ``dynare modname`` in ``run_dir``; the console output goes to <modname>_console.log.

    Returns (return code, seconds). ``pre`` / ``post`` are Octave statements executed
    before and after the Dynare call. With ``progress`` > 0 a status line is printed
    every ``progress`` seconds.
    """
    dp = ensure_dynare(verbose=False)
    run_dir = Path(run_dir)
    dp = Path(dp).as_posix().replace("'", "''")
    code = f"addpath('{dp}'); {pre} dynare {modname} {flags}; {post}"
    command = _backend_command(code)
    log = run_dir / f"{modname}_console.log"
    t0 = time.time()
    # MATLAB instances started at the same moment can collide on a file of their start-up
    # ("Fatal Startup Error ... CreateFile failed"); such a start is repeated after a pause
    for attempt in range(4):
        last = time.time()
        with open(log, "w") as f:
            proc = subprocess.Popen(command, cwd=run_dir, stdout=f, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            while True:
                try:
                    rc = proc.wait(timeout=5)
                    break
                except subprocess.TimeoutExpired:
                    now = time.time()
                    if timeout and now - t0 > timeout:
                        proc.kill()
                        raise
                    if progress and now - last >= progress:
                        try:
                            print(f"[{(now - t0) / 60:5.1f} min] {progress_line(log)}", flush=True)
                        except OSError:
                            pass                  # a lost console must not kill a running chain
                        last = now
        if rc == 0 or "Fatal Startup Error" not in log.read_text(errors="replace")[:2000]:
            break
        time.sleep(15 * (attempt + 1))
    return rc, time.time() - t0


_FLOAT = r"([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"


def parse_log(text):
    """Pick the key numbers out of a Dynare console log."""
    out = {}
    m = re.findall(r"Initial value of the log posterior \(or likelihood\):\s*" + _FLOAT, text)
    if m:
        out["initial_log_posterior"] = [float(x) for x in m]
    m = re.findall(r"Final value of minus the log posterior \(or likelihood\):\s*" + _FLOAT, text)
    if m:
        out["final_minus_log_posterior"] = [float(x) for x in m]
    m = re.findall(r"Log data density \[Laplace approximation\] is\s*" + _FLOAT, text)
    if m:
        out["laplace"] = [float(x) for x in m]
    m = re.findall(r"Log data density is\s*" + _FLOAT, text)
    if m:
        out["modified_harmonic_mean"] = [float(x) for x in m]
    m = re.findall(r"mh_jscale has been set equal to\s*" + _FLOAT, text)
    if m:
        out["mh_jscale"] = float(m[-1])      # scale found by Dynare's tuning
    acc = {}
    for chain, ratio in re.findall(r"Metropolis-Hastings \((\d+)/\d+\) Current acceptance ratio ([\d.]+)", text):
        acc[chain] = float(ratio)          # the last value printed for each chain
    if acc:
        out["acceptance_ratio_by_chain"] = acc
    errs = [ln for ln in text.splitlines() if re.match(r"\s*error:", ln, flags=re.I)]
    if errs:
        out["errors"] = errs[:10]
    return out


def tail(path, n=40):
    path = Path(path)
    if not path.exists():
        return "(no log yet)"
    lines = path.read_text(errors="replace").splitlines()
    return "\n".join(lines[-n:])


def rank_condition_verified(log):
    return bool(re.search(r"(?:order and )?rank conditions? (?:is|are) verified", log, flags=re.I))
