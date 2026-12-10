# -*- coding: utf-8 -*-
"""Compute candidate calibrations from data for review before editing Calibrations.xlsx."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "model" / ".runtime" / "python"))
sys.path.insert(0, str(ROOT / "model"))

from quest3 import country_data, data_build, data_sources as ds, spec
from quest3.energy_trade_calibration import ANCHOR_YEARS, load_energy_trade

GEOS = ["PL", "CZ", "HU", "SK", "RO"]
ITEMS = ["B1GQ", "P31_S14_S15", "P3_S13", "P51G", "P6", "P7", "D1"]
CEE_CURRENCY = country_data.CEE_CURRENCY
EU_PARTNER_CURRENCY = country_data.EU_PARTNER_CURRENCY
FOREIGN_PARTNERS = country_data.FOREIGN_PARTNERS

# Literature & institutional parameters for CEE-5
CEE_LIT = {
    "PL": dict(rate_geo="PL", gp0=0.00625, betae=0.988, taue=0.11, thetae=1.65, deltae=0.025, bgtar=2.0, tvat=0.20, tp=0.19, tw0=0.15, ssc=0.20, wemo_lit=0.110, wexo_lit=0.035),
    "CZ": dict(rate_geo="CZ", gp0=0.00500, betae=0.991, taue=0.11, thetae=1.65, deltae=0.025, bgtar=1.6, tvat=0.21, tp=0.20, tw0=0.16, ssc=0.26, wemo_lit=0.095, wexo_lit=0.025),
    "HU": dict(rate_geo="HU", gp0=0.00750, betae=0.989, taue=0.12, thetae=1.60, deltae=0.0275, bgtar=2.6, tvat=0.26, tp=0.11, tw0=0.16, ssc=0.22, wemo_lit=0.115, wexo_lit=0.030),
    "SK": dict(rate_geo="EA", gp0=0.00500, betae=0.988, taue=0.11, thetae=1.60, deltae=0.025, bgtar=2.2, tvat=0.19, tp=0.21, tw0=0.15, ssc=0.25, wemo_lit=0.120, wexo_lit=0.035),
    "RO": dict(rate_geo="RO", gp0=0.00625, betae=0.985, taue=0.13, thetae=1.70, deltae=0.030, bgtar=1.8, tvat=0.18, tp=0.16, tw0=0.14, ssc=0.21, wemo_lit=0.085, wexo_lit=0.040),
}


def compute_comext_weights():
    """2010-2019 bilateral goods trade weights (exports + imports) from Eurostat Comext ds-045409."""
    ea20 = list(country_data.EA20_MEMBERS)
    non_ea_eu = list(EU_PARTNER_CURRENCY.keys())
    extra_eu = ["US", "GB", "CH", "JP", "KR", "CA", "NO"]
    df = ds.eurostat_comext(
        "ds-045409", 36500,
        reporter=GEOS,
        partner=ea20 + non_ea_eu + extra_eu,
        product="TOTAL",
        flow=["1", "2"],
        indicators="VALUE_IN_EUROS",
        freq="A",
        time=[str(y) for y in range(2010, 2020)],
    )
    df = df[df["reporter"] != df["partner"]].copy()
    ea20_set = set(ea20)
    df["pool"] = df["partner"].map(lambda p: "EA20" if p in ea20_set else ("UK" if p == "GB" else p))
    agg = df.groupby(["reporter", "pool"])["value"].sum().unstack(fill_value=0.0)
    agg = agg.reindex(columns=list(FOREIGN_PARTNERS), fill_value=0.0)
    return agg.div(agg.sum(axis=1), axis=0).T[GEOS]


def load_batch_caches():
    na_df = ds.eurostat("namq_10_gdp", 36500, geo=GEOS, s_adj=["SCA", "SA"], unit=["CP_MNAC", "CLV20_MNAC"], na_item=ITEMS)
    pe_df = ds.eurostat("namq_10_pe", 36500, geo=GEOS, s_adj=["SCA", "SA", "NSA"], unit="THS_PER", na_item=["EMP_DC", "SAL_DC", "POP_NC"])
    govq_df = ds.eurostat("gov_10q_ggnfa", 36500, geo=GEOS, sector="S13", unit="MIO_NAC", s_adj=["NSA", "SCA", "SA"], na_item=["P51G", "D62PAY"])
    gova_df = ds.eurostat("gov_10a_main", 36500, geo=GEOS, sector="S13", unit="MIO_NAC", na_item=["P51G", "D62PAY"])
    cons_df = ds.eurostat("nama_10_co3_p3", 36500, geo=GEOS, unit="CP_MEUR", coicop=["TOTAL", "CP045"])
    wts_df = ds.eurostat("prc_hicp_inw", 36500, geo=GEOS, coicop=["NRG", "CP045"])
    hicp_df = ds.eurostat("prc_hicp_minr", 36500, geo=GEOS, coicop18=["NRG", "TOTAL"], unit="I15")
    hours_df = ds.eurostat("namq_10_a10_e", 36500, geo=GEOS, na_item="EMP_DC", nace_r2="TOTAL", s_adj=["SCA", "SA", "NSA"], unit=["THS_HW", "THS_PER"])

    # Full 14-partner foreign pool (EA20 + non-EA EU + extra-EU in raw_eu)
    ea20_na = ds.wide("namq_10_gdp", "unit", 36500, geo="EA20", s_adj="SCA", na_item="B1GQ", unit=["CP_MEUR", "CLV20_MEUR"])
    eu_partners_na = ds.wide("namq_10_gdp", ["unit", "geo"], 36500, geo=list(EU_PARTNER_CURRENCY.keys()),
                             s_adj="SCA", na_item="B1GQ", unit=["CP_MNAC", "CLV20_MNAC"])
    fx_eu = ds.wide("ert_bil_eur_q", "currency", 36500, currency=list(EU_PARTNER_CURRENCY.values()), statinfo="AVG", unit="NAC")
    rates_eu = ds.short_rates_with_fallback(["EA"] + list(EU_PARTNER_CURRENCY.keys()), 36500)

    sk_na = ds.wide("namq_10_gdp", "unit", 36500, geo="SK", s_adj="NSA", na_item="B1GQ", unit=["CP_MNAC", "CP_MEUR"])
    sk_fx_eur = (sk_na["CP_MNAC"] / sk_na["CP_MEUR"]).dropna().sort_index()
    sk_fx_eur[sk_fx_eur.index >= pd.Period("2009Q1", freq="Q")] = 1.0

    rates_all = {geo: rates_eu[geo].dropna() for geo in ("PL", "CZ", "HU", "RO", "EA")}

    # Load EU27 raw foreign block inputs (from existing cache)
    cfg_eu = data_build.DataConfig(max_age_days=36500)
    raw_eu = data_build.download_raw(cfg_eu)
    # Also load EU27 energy trade IVU for border energy price proxy
    trade_eu = ds.wide("ext_st_eu27_2020sitc", "indic_et", 36500, geo="EU27_2020", sitc06="SITC3",
                       partner="EXT_EU27_2020", stk_flow="IMP", indic_et=["IVU", "TRD_VAL_SCA"])
    comext_weights = compute_comext_weights()
    sut_years = ANCHOR_YEARS.astype(str).tolist()
    sut_df = ds.eurostat("naio_10_cp16", 36500, geo=GEOS, stk_flow="TOTAL", unit="MIO_EUR",
                         prd_ava=["CPA_B", "CPA_B05", "CPA_B06", "CPA_C19", "CPA_D"],
                         ind_use=["TOTAL", "C19", "D", "P3_S14"], time=sut_years)
    gdp_a = ds.wide("nama_10_gdp", "geo", 36500, geo=GEOS, unit="CP_MEUR", na_item="B1GQ", time=sut_years)

    return dict(
        na=na_df, pe=pe_df, govq=govq_df, gova=gova_df,
        cons=cons_df, wts=wts_df, hicp=hicp_df, hours=hours_df,
        ea20_na=ea20_na, eu_partners_na=eu_partners_na,
        fx_eu=fx_eu, rates_eu=rates_eu, sk_fx_eur=sk_fx_eur,
        rates_all=rates_all, raw_eu=raw_eu, trade_eu=trade_eu,
        comext_weights=comext_weights, sut=sut_df, gdp_a=gdp_a,
        energy_trade=load_energy_trade(GEOS, gdp_a),
    )


def pick_s_adj(df, geo, index_col, columns_col, pref=("SCA", "SA", "NSA")):
    sub = df[df["geo"] == geo]
    # For each column item, pick the preferred s_adj that has data
    out = {}
    for item in sub[columns_col].unique():
        item_sub = sub[sub[columns_col] == item]
        for sa in pref:
            s = item_sub[item_sub["s_adj"] == sa]
            if not s.empty and s["value"].notna().sum() > 20:
                out[item] = s.set_index(index_col)["value"].sort_index()
                break
    return pd.DataFrame(out).sort_index()


def compute_all():
    caches = load_batch_caches()
    results = {}

    for geo in GEOS:
        lit = CEE_LIT[geo]
        na_sub = caches["na"][(caches["na"]["geo"] == geo) & (caches["na"]["s_adj"] == "SCA")]
        na = na_sub.pivot_table(index="time", columns=["unit", "na_item"], values="value", aggfunc="first").sort_index()

        pe = pick_s_adj(caches["pe"], geo, "time", "na_item", pref=("SCA", "SA", "NSA"))
        govq = pick_s_adj(caches["govq"], geo, "time", "na_item", pref=("NSA", "SCA", "SA"))
        # Clean any zero or negative seasonal observations in govq before log STL adjustment
        for c_gov in govq.columns:
            s_g = govq[c_gov].copy()
            s_g[s_g <= 0] = np.nan
            govq[c_gov] = s_g.interpolate(method="linear").bfill().ffill()
        gova_sub = caches["gova"][caches["gova"]["geo"] == geo]
        gova = gova_sub.pivot_table(index="time", columns="na_item", values="value", aggfunc="first").sort_index()

        rate_raw = caches["rates_all"][lit["rate_geo"]].copy().dropna()
        full_q = pd.period_range("1995Q1", "2026Q4", freq="Q")
        rate = rate_raw.reindex(full_q).astype(float).interpolate(method="linear").bfill().ffill()

        # Also check hours worked where THS_HW and THS_PER might have different s_adj
        hw = pick_s_adj(caches["hours"], geo, "time", "unit", pref=("SCA", "SA", "NSA"))
        for col_u in ("THS_HW", "THS_PER"):
            if col_u not in hw or hw[col_u].notna().sum() < 20:
                s_nsa = caches["hours"][(caches["hours"]["geo"] == geo) & (caches["hours"]["unit"] == col_u) & (caches["hours"]["s_adj"] == "NSA")]
                if not s_nsa.empty:
                    hw[col_u] = data_build._stl_adjust(s_nsa.set_index("time")["value"].sort_index(), period=4)

        raw_eu = caches["raw_eu"]
        pgdp_all, fx_all, rates_pool = country_data.build_foreign_pool(caches)
        fx_eur = (caches["fx_eu"][CEE_CURRENCY[geo]].dropna().sort_index()
                  if geo in CEE_CURRENCY else caches["sk_fx_eur"].dropna().sort_index())
        w_full = caches["comext_weights"][geo]
        w_active = w_full[w_full > 0]
        w_active = w_active / w_active.sum()
        raw = dict(
            na=na, pe=pe, govq=govq, gova=gova, rate=rate,
            pgdp=pgdp_all, fx=fx_all, fx_eur=fx_eur,
            rates=rates_pool, foreign_rate=caches["rates_eu"]["EA"], weights=w_active,
            vintage=raw_eu["vintage"]
        )

        # Check earliest quarter where all national accounts & population items exist
        cp, clv = na["CP_MNAC"], na["CLV20_MNAC"]
        first_valid = max(
            cp.dropna().index.min(),
            clv.dropna().index.min(),
            pe.dropna().index.min(),
        )
        if geo == "SK":
            # Euro area member from 2009Q1 (2007Q1-2008Q4 presample; trends & likelihood from 2009Q1)
            data_start = "2007Q1"
            est_start = "2009Q1"
        elif geo == "RO":
            # BNR inflation targeting & RON redenomination from 2005 (2003Q1-2004Q4 presample)
            data_start = "2003Q1"
            est_start = "2005Q1"
        else:
            data_start = str(max(pd.Period("1995Q1", freq="Q"), first_valid))
            est_start = str(max(pd.Period("1999Q1", freq="Q"), first_valid + 1))

        cfg = data_build.DataConfig(
            geo=geo,
            rate_geo=lit["rate_geo"],
            foreign_rate_geo="EA",
            partners=tuple(w_active.index),
            cp_unit="CP_MNAC",
            clv_unit="CLV20_MNAC",
            gov_unit="MIO_NAC",
            data_start=data_start,
            est_start=est_start,
            est_end="2019Q4",
            gp0=lit["gp0"],
            betae=lit["betae"],
            taue=lit["taue"],
            rate_constant=True,
            energy=False,
            max_age_days=36500,
        )

        obs, cal, fixed, extra = data_build.build(cfg, raw=raw)

        # Now compute country-specific energy block parameters (SCE, DGPEN, RHOPEW2, SD_PEW, E_EPS_LH)
        q = extra["levels"].index
        est = np.asarray((q >= pd.Period(cfg.est_start, freq="Q")) & (q <= pd.Period(cfg.est_end, freq="Q")))
        P = extra["levels"]["gdp_deflator"].to_numpy()
        LER = np.r_[0.0, obs["E_LER"].to_numpy()]

        # Household energy share SCE from nama_10_co3_p3 and prc_hicp_inw
        cons_sub = caches["cons"][caches["cons"]["geo"] == geo].pivot_table(index="time", columns="coicop", values="value")
        wts_sub = caches["wts"][caches["wts"]["geo"] == geo].pivot_table(index="time", columns="coicop", values="value")
        years = sorted({p.year for p in q[est]})
        cy = [p for p in cons_sub.index if p.year in years and cons_sub.loc[p].notna().all()]
        wy = [p for p in wts_sub.index if p.year in years and wts_sub.loc[p].notna().all()]
        sce_na = float((cons_sub.loc[cy, "CP045"] / cons_sub.loc[cy, "TOTAL"]).mean()
                       * (wts_sub.loc[wy, "NRG"] / wts_sub.loc[wy, "CP045"]).mean())

        # HICP energy & border price IVU
        hicp_sub = caches["hicp"][caches["hicp"]["geo"] == geo].pivot_table(index="time", columns="coicop18", values="value")
        def quarterly(m, how="mean"):
            m = m.dropna()
            g = m.groupby(m.index.asfreq("Q"))
            out = g.mean() if how == "mean" else g.sum()
            return out[g.count() == 3].reindex(q)

        nrg = quarterly(data_build._stl_adjust(hicp_sub["NRG"], 12), "mean").to_numpy()
        ivu = quarterly(caches["trade_eu"]["IVU"], "mean").to_numpy()
        fx_eur_q = fx_eur.reindex(q).astype(float).ffill().bfill().to_numpy()
        lpemp = np.log((ivu * fx_eur_q) / P)
        ok = est & np.isfinite(lpemp)
        lpemp = lpemp - np.mean(lpemp[ok])

        t = np.arange(len(q), dtype=float)
        tt = t - t[est].mean()
        lpe = np.log(nrg / P)
        dlpe = np.r_[np.nan, np.diff(lpe)]
        dlm = np.r_[np.nan, np.diff(lpemp)]
        lags = np.column_stack([np.r_[np.full(k, np.nan), dlm[:len(dlm) - k]] for k in range(5)])
        okd = est & np.isfinite(dlpe) & np.isfinite(lags).all(axis=1)
        bd = data_build._ols(dlpe[okd], np.column_stack([np.ones(okd.sum()), lags[okd]]))
        dgpen = float(bd[0])

        z = lpemp - LER
        u = z[1:] - 0.95 * z[:-1]
        y_u, x_u = u[1:], u[:-1]
        okz = (est[2:]) & np.isfinite(y_u) & np.isfinite(x_u)
        rhopew2 = float(np.sum(x_u[okz] * y_u[okz]) / np.sum(x_u[okz] ** 2))
        sd_pew = float(np.sqrt(np.mean((y_u[okz] - rhopew2 * x_u[okz]) ** 2)))

        # Hours worked wedge ZLH in pandemic window 2020Q1-2021Q4
        lh = np.log((hw["THS_HW"] / hw["THS_PER"]).reindex(q).astype(float).to_numpy())
        okh = est & np.isfinite(lh)
        lh = lh - np.polyval(np.polyfit(tt[okh], lh[okh], 1), tt)
        zlh = pd.Series(-lh, index=q)
        zlh_pan = zlh[(zlh.index >= pd.Period("2020Q1", "Q")) & (zlh.index <= pd.Period("2021Q4", "Q"))].dropna()
        sd_lh = float(np.sqrt(np.mean(zlh_pan.to_numpy() ** 2))) if len(zlh_pan) else 0.05

        # Firms' net energy intermediate consumption from Eurostat SUT (naio_10_cp16, 2015-2019)
        p_sut = caches["sut"][caches["sut"]["geo"] == geo].pivot_table(
            index="time", columns=["ind_use", "prd_ava"], values="value"
        )
        g_gdp = caches["gdp_a"][geo].reindex(p_sut.index)
        def _sc(u, pr):
            return p_sut[(u, pr)] if (u, pr) in p_sut.columns else pd.Series(0.0, index=p_sut.index)
        b056 = _sc("TOTAL", "CPA_B05") + _sc("TOTAL", "CPA_B06")
        if b056.sum() == 0:
            b056 = _sc("TOTAL", "CPA_B")
        b_en = _sc("C19", "CPA_B05") + _sc("C19", "CPA_B06") + _sc("D", "CPA_B05") + _sc("D", "CPA_B06")
        if b_en.sum() == 0:
            b_en = _sc("C19", "CPA_B") + _sc("D", "CPA_B")
        c19_net = _sc("TOTAL", "CPA_C19") - (_sc("C19", "CPA_C19") + _sc("D", "CPA_C19"))
        d_net = _sc("TOTAL", "CPA_D") - (_sc("C19", "CPA_D") + _sc("D", "CPA_D"))
        firm_share = (((b056 - b_en) + c19_net + d_net) / g_gdp).reindex(ANCHOR_YEARS)
        consumption = extra["levels"]["consumption_share"]
        consumption = consumption.groupby(consumption.index.asfreq("Y")).mean().reindex(ANCHOR_YEARS)
        household = cons_sub.reindex(ANCHOR_YEARS)
        hicp_weights = wts_sub.reindex(ANCHOR_YEARS)
        household_share = (household["CP045"] / household["TOTAL"]
                           * hicp_weights["NRG"] / hicp_weights["CP045"] * consumption)
        trade_shares = caches["energy_trade"][geo]
        emsn0 = float(trade_shares["net_imports_to_gdp"].mean())
        anchor = pd.DataFrame({
            "households": household_share, "firms": firm_share,
            "net_imports": trade_shares["net_imports_to_gdp"],
        }).dropna()
        if anchor.empty or not np.isfinite(anchor.to_numpy()).all() or (anchor[["households", "firms"]] <= 0).any().any():
            raise ValueError(f"{geo}: invalid energy expenditure in the common 2015–2019 sample")
        epsn0_sut = float(anchor["firms"].mean())
        alphaen_sut = float(anchor["net_imports"].mean() / (anchor["households"].mean() + epsn0_sut))
        if not 0 < alphaen_sut < 1:
            raise ValueError(f"{geo}: invalid imported energy share {alphaen_sut}")

        results[geo] = dict(
            data_start=data_start,
            est_start=est_start,
            cal=cal,
            fixed=fixed,
            rate_constants=extra["info"]["rate_constants"],
            foreign_weights={p: round(float(w_full.get(p, 0.0)), 6) for p in FOREIGN_PARTNERS},
            sce=round(sce_na, 6),
            epsn0_sut=round(epsn0_sut, 6),
            alphaen_sut=round(alphaen_sut, 4),
            dgpen=round(dgpen, 6),
            rhopew2=round(rhopew2, 6),
            sd_pew=round(sd_pew, 6),
            sd_lh=round(sd_lh, 4),
            emsn0=round(emsn0, 6),
            energy_anchor_years=anchor.index.year.tolist(),
            energy_anchor_net_imports_to_gdp=round(float(anchor["net_imports"].mean()), 6),
            household_energy_to_gdp_anchor=round(float(anchor["households"].mean()), 6),
            energy_import_goods_share=round(float(trade_shares["energy_share_goods_imports"].mean()), 6),
            energy_export_goods_share=round(float(trade_shares["energy_share_goods_exports"].mean()), 6),
            wemo=lit["wemo_lit"],
            wexo=lit["wexo_lit"],
        )
        print(f"[{geo}] sample={data_start}..2019Q4 | ALPHAE={cal['ALPHAE']} GSN={cal['GSN']} IGSN={cal['IGSN']} TRSN={cal['TRSN']} L0={cal['L0']} GY0={cal['GY0']} GPOP0={cal['GPOP0']} SCE={sce_na:.4f} DGPEN={dgpen:.6f} SD_LH={sd_lh:.4f}")

    out_file = ROOT / "cee_computed_calibrations.json"
    out_file.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved {out_file}")


if __name__ == "__main__":
    compute_all()
