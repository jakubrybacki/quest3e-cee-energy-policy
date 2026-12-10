# -*- coding: utf-8 -*-
"""Download quarterly country data and export matching Excel and MATLAB files."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "model" / ".runtime" / "python"))
sys.path.insert(0, str(ROOT / "model"))

import numpy as np
from scipy.io import savemat

from quest3 import data_build, spec
from quest3.country_data import DATA_DIR, ECONOMIES, build_caches, build_country_dataset, load_excel_inputs, load_foreign_weights


def export_dataset(dataset, destination):
    obs, cal, fixed, extra = dataset
    data_build.save_workbook(obs, cal, fixed, extra, destination)
    series = {name: obs[name].to_numpy(dtype=float) for name in obs}
    if "energy" in extra:
        energy = extra["energy"].reindex(obs.index)
        for name, (table, column) in spec.model_spec("quest3e")["observable_map"].items():
            series[name] = (obs if table == "base" else energy)[column].to_numpy(dtype=float)
    series["period"] = np.asarray(obs.index.astype(str), dtype="U8")
    savemat(destination.with_suffix(".mat"), series, oned_as="column", do_compression=True)
    print(f"Saved {destination.name} and {destination.with_suffix('.mat').name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--countries", nargs="+", choices=ECONOMIES, default=ECONOMIES)
    args = parser.parse_args()

    df_cal, _, df_cfg = load_excel_inputs()
    df_fw = load_foreign_weights()
    rate_geos = df_cfg.loc[[country for country in args.countries if country != "EU28"], "Rate_Geo"]
    caches = build_caches(rate_geos.unique())
    for country in args.countries:
        name = "EU27" if country == "EU28" else country
        dataset = build_country_dataset(country, df_cal, df_cfg, caches, df_fw=df_fw)
        export_dataset(dataset, DATA_DIR / f"{name}.xlsx")


if __name__ == "__main__":
    main()
