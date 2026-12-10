"""Download and prepare inputs for the CEE-5 and UE-27 comparison."""
from dataclasses import asdict, replace

import numpy as np
import pandas as pd

from . import data_build, data_sources as ds, paths

ROOT = paths.PROJECT.parent
DATA_DIR = paths.PROJECT / "data"
ITEMS = ["B1GQ", "P31_S14_S15", "P3_S13", "P51G", "P6", "P7", "D1"]
ECONOMIES = ["EU28", "PL", "CZ", "HU", "SK", "RO"]
CEE_CURRENCY = {"PL": "PLN", "CZ": "CZK", "HU": "HUF", "RO": "RON"}
EU_PARTNER_CURRENCY = {"PL": "PLN", "CZ": "CZK", "HU": "HUF", "RO": "RON", "SE": "SEK", "DK": "DKK"}
EA20_MEMBERS = (
    "AT", "BE", "CY", "DE", "EE", "ES", "FI", "FR", "GR", "HR",
    "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PT", "SI", "SK",
)
FOREIGN_PARTNERS = (
    "EA20", "PL", "CZ", "HU", "RO", "SE", "DK",
    "US", "UK", "CH", "JP", "KR", "CA", "NO",
)


def country_fx_eur(geo, caches):
    """Quarterly domestic currency per 1 EUR (euro-fixed SKK/EUR = 1 from 2009Q1 for SK)."""
    if geo in CEE_CURRENCY:
        return caches["fx_eu"][CEE_CURRENCY[geo]].dropna().sort_index()
    if geo == "SK":
        return caches["sk_fx_eur"].dropna().sort_index()
    return None


def build_foreign_pool(caches):
    """Assemble unified 14-partner foreign tables (pgdp, fx vs EUR, rates).

    Combines Euro Area (EA20), non-EA EU partners (PL, CZ, HU, RO, SE, DK) from
    Eurostat ``namq_10_gdp`` / ``ert_bil_eur_q`` / ``irt_st_q`` with the 7 extra-EU
    partners (US, UK, CH, JP, KR, CA, NO) already in ``raw_eu``.
    """
    raw_eu = caches["raw_eu"]
    pg_extra = raw_eu["pgdp"]
    idx = pg_extra.index.union(caches["ea20_na"].index).union(caches["eu_partners_na"].index)

    clv_cols = {c: pg_extra["CLV_I10"][c].reindex(idx) for c in pg_extra["CLV_I10"].columns}
    cp_cols = {c: pg_extra["CP_MNAC"][c].reindex(idx) for c in pg_extra["CP_MNAC"].columns}

    # EA20 in EUR (constant-price volume + current-price EUR)
    ea20 = caches["ea20_na"]
    clv_cols["EA20"] = ea20["CLV20_MEUR"].reindex(idx)
    cp_cols["EA20"] = ea20["CP_MEUR"].reindex(idx)

    # Non-EA EU partners in local currency (MNAC)
    eu_na = caches["eu_partners_na"]
    for p in EU_PARTNER_CURRENCY:
        clv_cols[p] = eu_na["CLV20_MNAC"][p].reindex(idx)
        cp_cols[p] = eu_na["CP_MNAC"][p].reindex(idx)

    pgdp_all = pd.concat({"CLV_I10": pd.DataFrame(clv_cols), "CP_MNAC": pd.DataFrame(cp_cols)}, axis=1)

    # Bilateral FX: partner currency per 1 EUR (EA20 = 1.0)
    fx_idx = raw_eu["fx"].index.union(caches["fx_eu"].index)
    fx_all = raw_eu["fx"].reindex(fx_idx).copy()
    fx_all["EA20"] = 1.0
    for p, cur in EU_PARTNER_CURRENCY.items():
        fx_all[p] = caches["fx_eu"][cur].reindex(fx_idx)

    # Short rates for all partners (used when Foreign_Rate_Geo == "WEIGHTED")
    r_idx = raw_eu["rates"].index.union(caches["rates_eu"].index)
    rates_all = raw_eu["rates"].reindex(r_idx).copy()
    rates_all["EA20"] = caches["rates_eu"]["EA"].reindex(r_idx)
    for p in EU_PARTNER_CURRENCY:
        if p in caches["rates_eu"].columns:
            rates_all[p] = caches["rates_eu"][p].reindex(r_idx).ffill()

    return pgdp_all, fx_all, rates_all


def load_foreign_weights():
    """Load the Foreign_Weights sheet from Calibrations.xlsx (Partner x Economy)."""
    xl_path = ROOT / "Calibrations.xlsx"
    with pd.ExcelFile(xl_path) as xl:
        if "Foreign_Weights" not in xl.sheet_names:
            return None
        return xl.parse("Foreign_Weights").set_index("Partner")


def pick_s_adj(df, geo, index_col, columns_col, pref=("SCA", "SA", "NSA")):
    sub = df[df["geo"] == geo]
    out = {}
    for item in sub[columns_col].unique():
        item_sub = sub[sub[columns_col] == item]
        for sa in pref:
            s = item_sub[item_sub["s_adj"] == sa]
            if not s.empty and s["value"].notna().sum() > 20:
                out[item] = s.set_index(index_col)["value"].sort_index()
                break
    return pd.DataFrame(out).sort_index()


def load_excel_inputs(xl_path=ROOT / "Calibrations.xlsx"):
    df_cal = pd.read_excel(xl_path, sheet_name="Calibrated_Parameters").set_index("Variable")
    df_est = pd.read_excel(xl_path, sheet_name="Estimated_Parameters").set_index("Variable")
    df_cfg = pd.read_excel(xl_path, sheet_name="Country_Config").set_index("Economy_Col")
    return df_cal, df_est, df_cfg


def build_country_dataset(country, df_cal, df_cfg, caches, df_fw=None):
    """Build quarterly observations for one economy from downloaded series."""
    cc = df_cfg.loc[country]
    geo = str(cc["Eurostat_Geo"])
    rate_geo = str(cc["Rate_Geo"])
    foreign_rate_geo = str(cc["Foreign_Rate_Geo"]) if "Foreign_Rate_Geo" in cc.index and pd.notna(cc["Foreign_Rate_Geo"]) else "WEIGHTED"
    gp0 = float(df_cal.loc["GP0", country])
    betae = float(df_cal.loc["BETAE", country])

    is_eu = (country == "EU28")
    cp_unit = "CP_MEUR" if is_eu else "CP_MNAC"
    clv_unit = "CLV20_MEUR" if is_eu else "CLV20_MNAC"
    gov_unit = "MIO_EUR" if is_eu else "MIO_NAC"

    if df_fw is None:
        df_fw = load_foreign_weights()
    weights_override = None
    partners = data_build.DataConfig().partners
    if not is_eu and df_fw is not None and country in df_fw.columns:
        w_s = pd.to_numeric(df_fw[country], errors="coerce").dropna()
        w_s = w_s[w_s > 0]
        if not w_s.empty:
            weights_override = w_s / w_s.sum()
            partners = tuple(weights_override.index)

    cfg_data = data_build.DataConfig(
        geo=geo,
        rate_geo=rate_geo,
        foreign_rate_geo=foreign_rate_geo,
        partners=partners,
        cp_unit=cp_unit,
        clv_unit=clv_unit,
        gov_unit=gov_unit,
        data_start=str(cc["Data_Start"]),
        est_start=str(cc["Est_Start"]),
        est_end=str(cc["Est_End"]),
        gp0=gp0,
        betae=betae,
        taue=float(df_cal.loc["TAUE", country]),
        rate_constant=bool(cc["Rate_Constant"]),
        energy=True,
        max_age_days=36500,
    )

    if is_eu:
        return data_build.build(cfg_data, raw=caches["raw_eu"])

    # Build country-specific raw dict
    na_sub = caches["na"][(caches["na"]["geo"] == geo) & (caches["na"]["s_adj"] == "SCA")]
    na = na_sub.pivot_table(index="time", columns=["unit", "na_item"], values="value", aggfunc="first").sort_index()
    pe = pick_s_adj(caches["pe"], geo, "time", "na_item", pref=("SCA", "SA", "NSA"))
    govq = pick_s_adj(caches["govq"], geo, "time", "na_item", pref=("NSA", "SCA", "SA"))
    for c_gov in govq.columns:
        s_g = govq[c_gov].copy()
        s_g[s_g <= 0] = np.nan
        govq[c_gov] = s_g.interpolate(method="linear").bfill().ffill()
    gova_sub = caches["gova"][caches["gova"]["geo"] == geo]
    gova = gova_sub.pivot_table(index="time", columns="na_item", values="value", aggfunc="first").sort_index()

    rate_raw = caches["rates_all"][rate_geo].copy().dropna()
    full_q = pd.period_range(cfg_data.data_start, na.index.max(), freq="Q")
    rate = rate_raw.reindex(full_q).astype(float).interpolate(method="linear").bfill().ffill()

    raw_eu = caches["raw_eu"]
    fx_eur = country_fx_eur(geo, caches)
    pgdp_all, fx_all, rates_pool = build_foreign_pool(caches)
    w_use = weights_override if weights_override is not None else raw_eu["weights"]
    foreign_rate = (caches["rates_eu"][foreign_rate_geo]
                    if foreign_rate_geo != "WEIGHTED" and foreign_rate_geo in caches["rates_eu"].columns
                    else None)
    raw = dict(
        na=na, pe=pe, govq=govq, gova=gova, rate=rate,
        pgdp=pgdp_all, fx=fx_all, fx_eur=fx_eur,
        rates=rates_pool, foreign_rate=foreign_rate, weights=w_use,
        vintage=raw_eu["vintage"]
    )

    # Build base 17 observables without energy first
    cfg_base = replace(cfg_data, energy=False)
    obs, cal, fixed, extra = data_build.build(cfg_base, raw=raw)

    # Build country energy table + targets
    q = extra["levels"].index
    est = np.asarray((q >= pd.Period(cfg_data.est_start, freq="Q")) & (q <= pd.Period(cfg_data.est_end, freq="Q")))
    P = extra["levels"]["gdp_deflator"].to_numpy()
    YN = (extra["levels"]["gdp_real"] * extra["levels"]["gdp_deflator"]).to_numpy()
    LER = np.r_[0.0, obs["E_LER"].to_numpy()]

    cp = na[cp_unit]
    PC_raw = (cp["P31_S14_S15"].reindex(q).astype(float) / na[clv_unit]["P31_S14_S15"].reindex(q).astype(float)).to_numpy()
    # Recover detrended PC using trend from info
    t = np.arange(len(q), dtype=float)
    tt = t - t[est].mean()
    PC = PC_raw / np.exp(extra["info"]["trends"]["dgpc"] * tt)

    hicp_sub = caches["hicp"][caches["hicp"]["geo"] == geo].pivot_table(index="time", columns="coicop18", values="value")
    def quarterly(m, how="mean"):
        m = m.dropna()
        g = m.groupby(m.index.asfreq("Q"))
        out = g.mean() if how == "mean" else g.sum()
        return out[g.count() == 3].reindex(q)

    nrg = quarterly(data_build._stl_adjust(hicp_sub["NRG"], 12), "mean").to_numpy()
    ivu = quarterly(caches["trade_eu"]["IVU"], "mean").to_numpy()
    dlog = lambda x: np.r_[np.nan, np.diff(np.log(x))]

    fx_eur_q = fx_eur.reindex(q).astype(float).ffill().bfill().to_numpy() if fx_eur is not None else 1.0
    lpemp = np.log((ivu * fx_eur_q) / P)
    ok = est & np.isfinite(lpemp)
    lpemp = lpemp - np.mean(lpemp[ok])

    hw = pick_s_adj(caches["hours"], geo, "time", "unit", pref=("SCA", "SA", "NSA"))
    for col_u in ("THS_HW", "THS_PER"):
        if col_u not in hw or hw[col_u].notna().sum() < 20:
            s_nsa = caches["hours"][(caches["hours"]["geo"] == geo) & (caches["hours"]["unit"] == col_u) & (caches["hours"]["s_adj"] == "NSA")]
            if not s_nsa.empty:
                hw[col_u] = data_build._stl_adjust(s_nsa.set_index("time")["value"].sort_index(), period=4)
    lh = np.log((hw["THS_HW"] / hw["THS_PER"]).reindex(q).astype(float).to_numpy())
    okh = est & np.isfinite(lh)
    lh = lh - np.polyval(np.polyfit(tt[okh], lh[okh], 1), tt)
    zlh = -lh

    energy_df = pd.DataFrame({
        "PHIE": dlog(nrg),
        "LPEMP": lpemp,
        "PHICD": dlog(PC),
        "ZLH": zlh,
    }, index=q)
    energy_df.index.name = "period"
    extra["energy"] = energy_df.iloc[1:]

    extra["info"]["energy_targets"] = {
        "EMYN0_NET": float(df_cal.loc["EMSN0", country]),
        "SCE_NA": float(df_cal.loc["SCE", country]),
        "WPME": float(df_cal.loc["WEMO", country]),
        "WPXE": float(df_cal.loc["WEXO", country]),
        "DGPEN": float(df_cal.loc["DGPEN", country]),
        "RHOPEW2": float(df_cal.loc["RHOPEW2", country]),
        "SD_PEW": float(df_cal.loc["E_EPS_PEW", country]),
    }
    extra["info"]["config"] = asdict(cfg_data)
    return obs, cal, fixed, extra


def build_caches(rate_geos):
    geos = ["PL", "CZ", "HU", "SK", "RO"]
    na_df = ds.eurostat("namq_10_gdp", geo=geos, s_adj=["SCA", "SA"], unit=["CP_MNAC", "CLV20_MNAC"], na_item=ITEMS)
    pe_df = ds.eurostat("namq_10_pe", geo=geos, s_adj=["SCA", "SA", "NSA"], unit="THS_PER", na_item=["EMP_DC", "SAL_DC", "POP_NC"])
    govq_df = ds.eurostat("gov_10q_ggnfa", geo=geos, sector="S13", unit="MIO_NAC", s_adj=["NSA", "SCA", "SA"], na_item=["P51G", "D62PAY"])
    gova_df = ds.eurostat("gov_10a_main", geo=geos, sector="S13", unit="MIO_NAC", na_item=["P51G", "D62PAY"])
    hicp_df = ds.eurostat("prc_hicp_minr", geo=geos, coicop18=["NRG", "TOTAL"], unit="I15")
    hours_df = ds.eurostat("namq_10_a10_e", geo=geos, na_item="EMP_DC", nace_r2="TOTAL", s_adj=["SCA", "SA", "NSA"], unit=["THS_HW", "THS_PER"])

    # Full 14-partner foreign pool (EA20 + non-EA EU + extra-EU in raw_eu)
    ea20_na = ds.wide("namq_10_gdp", "unit", geo="EA20", s_adj="SCA", na_item="B1GQ", unit=["CP_MEUR", "CLV20_MEUR"])
    eu_partners_na = ds.wide("namq_10_gdp", ["unit", "geo"], geo=list(EU_PARTNER_CURRENCY.keys()),
                             s_adj="SCA", na_item="B1GQ", unit=["CP_MNAC", "CLV20_MNAC"])
    fx_eu = ds.wide("ert_bil_eur_q", "currency", currency=list(EU_PARTNER_CURRENCY.values()), statinfo="AVG", unit="NAC")
    rates_eu = ds.short_rates_with_fallback(["EA"] + list(EU_PARTNER_CURRENCY.keys()))

    sk_na = ds.wide("namq_10_gdp", "unit", geo="SK", s_adj="NSA", na_item="B1GQ", unit=["CP_MNAC", "CP_MEUR"])
    sk_fx_eur = (sk_na["CP_MNAC"] / sk_na["CP_MEUR"]).dropna().sort_index()
    sk_fx_eur[sk_fx_eur.index >= pd.Period("2009Q1", freq="Q")] = 1.0

    rates_all = {geo: rates_eu[geo].dropna() for geo in rate_geos if geo in rates_eu.columns}
    missing_r = [geo for geo in rate_geos if geo not in rates_all]
    if missing_r:
        extra_r = ds.short_rates_with_fallback(missing_r)
        for geo in missing_r:
            rates_all[geo] = extra_r[geo].dropna()
    cfg_eu = data_build.DataConfig()
    raw_eu = data_build.download_raw(cfg_eu)
    trade_eu = ds.wide("ext_st_eu27_2020sitc", "indic_et", geo="EU27_2020", sitc06="SITC3",
                              partner="EXT_EU27_2020", stk_flow="IMP", indic_et=["IVU", "TRD_VAL_SCA"])
    return dict(na=na_df, pe=pe_df, govq=govq_df, gova=gova_df, hicp=hicp_df,
                hours=hours_df, ea20_na=ea20_na, eu_partners_na=eu_partners_na,
                fx_eu=fx_eu, rates_eu=rates_eu, sk_fx_eur=sk_fx_eur,
                rates_all=rates_all, raw_eu=raw_eu, trade_eu=trade_eu)


