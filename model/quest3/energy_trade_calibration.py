"""Annual energy trade shares for the CEE calibration."""

import numpy as np
import pandas as pd

from . import data_sources as ds

ANCHOR_YEARS = pd.period_range("2015", "2019", freq="Y")


def load_energy_trade(geos, gdp):
    """Return annual SITC 3 net imports/GDP and gross goods trade shares."""
    imports, exports = "MIO_IMP_VAL", "MIO_EXP_VAL"
    trade = ds.eurostat(
        "ext_lt_intratrd", 36500, freq="A", geo=geos, partner="WORLD",
        sitc06=["SITC3", "TOTAL"], indic_et=[imports, exports],
        time=ANCHOR_YEARS.astype(str).tolist(),
    )
    trade = trade.pivot(index=["geo", "time"], columns=["sitc06", "indic_et"], values="value")
    trade = trade.reindex(pd.MultiIndex.from_product([geos, ANCHOR_YEARS], names=["geo", "time"]))
    result = {}
    for geo in geos:
        flows = trade.loc[geo]
        nominal_gdp = gdp[geo].reindex(ANCHOR_YEARS)
        energy_imports = flows[("SITC3", imports)]
        energy_exports = flows[("SITC3", exports)]
        total_imports = flows[("TOTAL", imports)]
        total_exports = flows[("TOTAL", exports)]
        if (not np.isfinite(flows.to_numpy()).all()
                or not np.isfinite(nominal_gdp).all()
                or (pd.concat([nominal_gdp, total_imports, total_exports], axis=1) <= 0).any().any()
                or (energy_imports < 0).any() or (energy_imports > total_imports).any()
                or (energy_exports < 0).any() or (energy_exports > total_exports).any()):
            raise ValueError(f"{geo}: incomplete or invalid energy trade/GDP data for 2015–2019")
        result[geo] = pd.DataFrame({
            "net_imports_to_gdp": (energy_imports - energy_exports) / nominal_gdp,
            "energy_share_goods_imports": energy_imports / total_imports,
            "energy_share_goods_exports": energy_exports / total_exports,
        })
    return result
