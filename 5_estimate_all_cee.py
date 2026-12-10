# -*- coding: utf-8 -*-
"""Run the portable country estimation bundle created by step 4."""
import argparse
import json
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DEFAULT_BUNDLE = ROOT / "Estimation_Setup" / "cee_estimation.zip"


def publish_country(staged, output_dir, backup_dir):
    dest = output_dir / staged.name
    backup = backup_dir / staged.name
    for relative in ("run_config.json", "mode/run_config.json"):
        config = staged / relative
        payload = json.loads(config.read_text(encoding="utf-8"))
        payload["dataset_file"] = str(dest / Path(payload["dataset_file"]).name)
        config.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    if dest.exists():
        dest.rename(backup)
    try:
        staged.rename(dest)
    except OSError:
        if backup.exists():
            backup.rename(dest)
        raise


def run_bundle(args):
    if not args.bundle.is_file():
        raise FileNotFoundError(f"{args.bundle} is missing. Run 4_generate_mod_inputs.py first.")
    output_dir = args.output_dir.resolve()
    os.environ.setdefault("QUEST_BACKEND", "matlab")
    os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "matplotlib"))

    with tempfile.TemporaryDirectory(prefix="quest-cee-") as temp:
        bundle_root = Path(temp)
        with ZipFile(args.bundle) as archive:
            archive.extractall(bundle_root)
        sys.path.insert(0, temp)
        from quest3 import data_build, paths, pipeline
        from quest3.cee_estimation import build_summary_table, run_country
        from quest3.country_data import ECONOMIES

        paths.RUNS = output_dir
        paths.WORK = bundle_root / "work"
        paths.DATA = bundle_root / "data"
        paths.SOURCES = bundle_root / "sources"
        manifest = json.loads((bundle_root / "manifest.json").read_text(encoding="utf-8"))
        if manifest["version"] != 1:
            raise ValueError("Unsupported estimation bundle version. Regenerate it with step 4.")
        countries = args.countries or list(manifest["countries"])
        unknown = set(countries) - set(manifest["countries"])
        if unknown:
            raise ValueError(f"Countries unavailable in the bundle: {sorted(unknown)}")

        configs = []
        for country in countries:
            entry = manifest["countries"][country]
            payload = json.loads((bundle_root / entry["config"]).read_text(encoding="utf-8"))
            payload["data"] = data_build.DataConfig(**payload["data"])
            payload["dataset_file"] = str(bundle_root / payload["dataset_file"])
            configs.append((pipeline.RunConfig(**payload), entry["sha256"], bundle_root / entry["prepared"]))

        if args.validate_only:
            for cfg, _, prepared in configs:
                for file in ("check/quest3.mod", "mode/quest3.mod", "mode/data.csv"):
                    if not (prepared / file).is_file():
                        raise FileNotFoundError(prepared / file)
                obs, cal, _, _ = pipeline._load_data(cfg)
                print(f"{cfg.name}: {len(obs)} periods, {len(obs.columns)} observables, {len(cal)} calibrated parameters")
            return

        output_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".cee-run-", dir=output_dir) as temp_results:
            stage = Path(temp_results)
            paths.RUNS = stage / "results"
            if args.jobs == 1:
                for cfg, bundle_id, prepared in configs:
                    run_country(cfg, bundle_id, prepared)
            else:
                with ThreadPoolExecutor(max_workers=args.jobs) as executor:
                    futures = []
                    for cfg, bundle_id, prepared in configs:
                        if futures:
                            time.sleep(6)
                        futures.append(executor.submit(run_country, cfg, bundle_id, prepared))
                    for future in futures:
                        future.result()
            backups = stage / "previous"
            backups.mkdir()
            for cfg, _, _ in configs:
                publish_country(paths.RUNS / cfg.name, output_dir, backups)
        build_summary_table(output_dir, dict.fromkeys((*ECONOMIES, *manifest["countries"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    local_bundle = ROOT / DEFAULT_BUNDLE.name
    parser.add_argument("--bundle", type=Path,
                        default=local_bundle if local_bundle.is_file() else DEFAULT_BUNDLE)
    parser.add_argument("--countries", nargs="+")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    parser.add_argument("--validate-only", action="store_true", help="Validate inputs without starting Dynare.")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be at least 1")
    run_bundle(args)


if __name__ == "__main__":
    main()
