# -*- coding: utf-8 -*-
"""Build the 17 observables of QUEST III and the data-dependent calibration.

The transformations follow the authors' script (data creation/ddd.m in the JRC
distribution). Deviations, all deliberate, are listed in ``DEVIATIONS``.
"""
import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

import numpy as np
import pandas as pd

from . import data_sources as ds
from . import paths, spec

CURRENCY = {"US": "USD", "UK": "GBP", "CH": "CHF", "JP": "JPY", "KR": "KRW", "CA": "CAD",
            "NO": "NOK", "AU": "AUD", "SE": "SEK", "DK": "DKK"}

DEVIATIONS = [
    "Population: total population from quarterly national accounts (authors: working-age population).",
    "Trends are fitted on the estimation sample and anchored at its mid-point (authors: anchored at 2000Q2 / end of sample).",
    "GDP is rescaled by a constant so that the mean trade balance is zero, in nominal and real terms alike "
    "(authors: additive shift of nominal GDP only).",
    "The real exchange rate is detrended and demeaned as a whole (authors: nominal rate detrended, level left to index bases).",
    "Relative import and export prices are demeaned on the estimation sample (authors: level left to index bases).",
    "The wage share is detrended (log-linear trend on the estimation sample); the authors left its trend in the data. "
    "In the EU-27 aggregate the trend largely reflects the falling share of self-employment.",
    "Government investment and transfers: quarterly Eurostat data from 2002 (seasonally adjusted here with STL); "
    "earlier quarters interpolate the annual ratio to GDP.",
    "Foreign block: trade-weighted aggregate of the partner countries listed in the configuration; "
    "import and export deflators are national-accounts deflators and include intra-area trade "
    "and energy products.",
]
# added to the list when DataConfig.betae = 0
DEVIATION_BETA = ("Discount factor set so that the steady-state real interest rate equals the mean of the short rate "
                  "minus GDP-deflator inflation on the estimation sample (authors: 0.996).")
# added to the list when DataConfig.rate_constant is on
DEVIATION_RATE = ("The domestic and foreign short rates are shifted by the constants of their measurement equations, "
                  "so that their mean real rate on the estimation sample equals the steady-state real rate of the "
                  "model (authors: no constants).")


@dataclass
class DataConfig:
    geo: str = "EU27_2020"            # Eurostat code of the economy (EU27_2020, EA20, DE, PL ...)
    rate_geo: str = "EA"              # area of the short-term interest rate
    foreign_rate_geo: str = "WEIGHTED"  # "WEIGHTED" (trade-weighted partners) or specific geo (e.g. "EA")
    partners: tuple = ("US", "UK", "CH", "JP", "KR", "CA", "NO")
    weight_years: tuple = (2010, 2019)
    cp_unit: str = "CP_MEUR"          # current-price unit (CP_MEUR for EU27/EA, CP_MNAC for non-EA & SK)
    clv_unit: str = "CLV20_MEUR"      # chain-linked volumes (CLV20_MEUR or CLV20_MNAC)
    gov_unit: str = "MIO_EUR"         # government accounts unit (MIO_EUR or MIO_NAC)
    data_start: str = "1995Q1"        # first quarter of raw data (training sample starts here)
    est_start: str = "1999Q1"         # first quarter that enters the likelihood
    est_end: str = "2019Q4"           # last quarter used for trends, means and estimation
    data_end: str = ""                # "" = last quarter with complete data
    gp0: float = 0.005                # steady-state quarterly inflation (2 percent a year)
    betae: float = 0.996              # discount factor (authors' value); 0 = from the mean real interest rate of the
                                      # estimation sample, so that the steady state matches the average of the data
    rate_constant: bool = False       # shift both short rates by the constants of their measurement equations, so that
                                      # their mean real rate on the estimation sample equals the steady-state real rate
    taue: float = 0.1                 # steady-state price mark-up parameter (authors' value)
    detrend_wage_share: bool = True   # remove the log-linear trend of the wage share
    energy: bool = False              # also build the observables of the energy block
    max_age_days: int = 7             # refresh downloads older than this

    def tag(self):
        """Folder name of the data set: readable part plus a hash of every setting that changes the data."""
        import hashlib
        d = asdict(self)
        d.pop("max_age_days")
        # 0 and 0.0 are the same setting, so the values of float fields are hashed as floats
        for f in fields(self):
            if f.type in (float, "float") and type(d[f.name]) is int:
                d[f.name] = float(d[f.name])
        for name in ("energy", "rate_constant"):
            if not d.get(name):
                d.pop(name, None)             # keeps the folder names of data sets built before these options
        for name, default in (("cp_unit", "CP_MEUR"), ("gov_unit", "MIO_EUR"), ("foreign_rate_geo", "WEIGHTED")):
            if d.get(name) == default:
                d.pop(name, None)             # keeps existing EU-27 folder tags unchanged
        h = hashlib.md5(json.dumps(d, sort_keys=True).encode()).hexdigest()[:6]
        return f"{self.geo}_{self.est_start}_{self.est_end}_{h}"


# ------------------------------------------------------------------ helpers
def _q(s):
    return pd.Period(s, freq="Q")


def _stl_adjust(x, period=4):
    """Seasonal adjustment of a positive series (STL on logs); period 4 = quarterly, 12 = monthly."""
    x = x.dropna()
    try:
        from statsmodels.tsa.seasonal import STL
        res = STL(np.log(x.to_numpy()), period=period, robust=True).fit()
        return pd.Series(np.exp(np.log(x.to_numpy()) - res.seasonal), index=x.index)
    except ImportError:
        log_x = pd.Series(np.log(x.to_numpy()), index=x.index)
        trend = log_x.rolling(period, center=True, min_periods=1).mean()
        detrended = log_x - trend
        if hasattr(x.index, "quarter") and period == 4:
            season_idx = x.index.quarter
        elif hasattr(x.index, "month") and period == 12:
            season_idx = x.index.month
        else:
            season_idx = np.arange(len(x)) % period
        seasonal = detrended.groupby(season_idx).transform("mean")
        seasonal = seasonal - seasonal.mean()
        return pd.Series(np.exp(log_x - seasonal), index=x.index)


def download_energy(cfg):
    """Raw monthly series for the energy block (Eurostat).

    HICP energy and all-items index (prc_hicp_minr, 2015 = 100, not seasonally adjusted);
    extra-EU imports of mineral fuels, SITC section 3 (ext_st_eu27_2020sitc): unit-value
    index and seasonally adjusted trade value in million euro; exports of the same section to
    non-EU countries and inside the EU (net import bill, weight of energy in the export deflator).
    """
    if cfg.geo != "EU27_2020":
        raise NotImplementedError("Energy import data are wired for the EU-27 aggregate only "
                                  "(ext_st_eu27_2020sitc); add the source for " + cfg.geo)
    age = cfg.max_age_days
    hicp = ds.wide("prc_hicp_minr", "coicop18", age, geo=cfg.geo, coicop18=["NRG", "TOTAL"], unit="I15")
    trade = ds.wide("ext_st_eu27_2020sitc", "indic_et", age, geo="EU27_2020", sitc06="SITC3",
                    partner="EXT_EU27_2020", stk_flow="IMP", indic_et=["IVU", "TRD_VAL_SCA"])
    hours = ds.wide("namq_10_a10_e", "unit", age, geo=cfg.geo, na_item="EMP_DC", nace_r2="TOTAL",
                    s_adj="SCA", unit=["THS_HW", "THS_PER"])
    # energy traded inside the EU: the national-accounts import deflator of the aggregate contains it
    intra = ds.series("ext_st_eu27_2020sitc", age, geo="EU27_2020", sitc06="SITC3", partner="EU27_2020",
                      stk_flow="IMP", indic_et="TRD_VAL_SCA")
    # household consumption by purpose (annual, national accounts) and HICP weights (annual, per mille)
    cons = ds.wide("nama_10_co3_p3", "coicop", age, geo=cfg.geo, unit="CP_MEUR", coicop=["TOTAL", "CP045"])
    weights = ds.wide("prc_hicp_inw", "coicop", age, geo=cfg.geo, coicop=["NRG", "CP045"])
    exports = ds.wide("ext_st_eu27_2020sitc", "partner", age, geo="EU27_2020", sitc06="SITC3",
                      partner=["EXT_EU27_2020", "EU27_2020"], stk_flow="EXP", indic_et="TRD_VAL_SCA")
    return dict(hicp=hicp, trade=trade, hours=hours, intra=intra, cons=cons, weights=weights, exports=exports)


def energy_series(cfg, q, P, YN, PC_raw, IMN, est, raw=None, PC=None, LER=None, EXN=None):
    """Quarterly series of the energy block on the index ``q`` (NaN where not available).

    Returns (table, targets). Columns of the table:
    PHIE   quarterly log change in the average of seasonally adjusted monthly HICP energy indices (STL on logs when available)
    PHIH   quarterly inflation of the all-items HICP (seasonally adjusted here)
    PHICN  quarterly inflation of the private consumption deflator (national accounts)
    LPEP   log of HICP energy relative to the GDP deflator; the part of its linear trend that the
           border price does not explain is removed; centred on the estimation sample
    LPEMP  log of the energy import unit value relative to the GDP deflator, centred on the estimation sample
    EIMYN  energy imports from outside the EU as a share of nominal GDP
    LHPW   log of hours worked per employed person minus its log-linear trend (estimation sample)
    ZLH    shortfall of hours per employed person from their trend (log, positive = fewer hours)
    PHICD  quarterly inflation of the consumption deflator used by the model (relative trend removed)
    ``targets`` holds the numbers used to calibrate the energy block. EMYN0 is the gross import bill
    (imports of mineral fuels from non-EU countries over GDP), EMYN0_NET subtracts the exports of
    mineral fuels to non-EU countries; WPME and WPXE are the weights of energy in the import and
    export deflators of the national accounts (trade with non-EU countries and inside the EU over
    ``IMN`` and ``EXN``).
    """
    raw = raw or download_energy(cfg)
    def quarterly(m, how):
        m = m.dropna()
        g = m.groupby(m.index.asfreq("Q"))
        out = g.mean() if how == "mean" else g.sum()
        return out[g.count() == 3].reindex(q)        # complete quarters only
    nrg = quarterly(_stl_adjust(raw["hicp"]["NRG"], 12), "mean").to_numpy()
    tot = quarterly(_stl_adjust(raw["hicp"]["TOTAL"], 12), "mean").to_numpy()
    ivu = quarterly(raw["trade"]["IVU"], "mean").to_numpy()
    val = quarterly(raw["trade"]["TRD_VAL_SCA"], "sum").to_numpy()
    dlog = lambda x: np.r_[np.nan, np.diff(np.log(x))]
    lpemp = np.log(ivu / P)
    ok = est & np.isfinite(lpemp)
    if ok.sum() < 20:
        raise ValueError(f"The energy block needs at least 20 quarters of energy import data inside the "
                         f"estimation sample {cfg.est_start}-{cfg.est_end} (the data start in 2002Q1), got {int(ok.sum())}")
    lpemp = lpemp - np.mean(lpemp[ok])
    # retail energy price: remove the trend not explained by the border price (taxes, levies, networks)
    t = np.arange(len(q), dtype=float)
    tt = t - t[est].mean()
    lpe = np.log(nrg / P)
    okp = ok & np.isfinite(lpe)
    b = _ols(lpe[okp], np.column_stack([np.ones(okp.sum()), tt[okp], lpemp[okp]]))
    lpep = lpe - b[1] * tt
    okl = est & np.isfinite(lpep)
    lpep = lpep - np.mean(lpep[okl])
    # hours per employed person, gap from the log-linear trend
    hw = raw["hours"]
    lh = np.log((hw["THS_HW"] / hw["THS_PER"]).reindex(q).astype(float).to_numpy())
    okh = est & np.isfinite(lh)
    lh = lh - np.polyval(np.polyfit(tt[okh], lh[okh], 1), tt)
    zlh = -lh                    # shortfall of hours per person from trend; close to zero when the window ends
    # share of energy in household consumption, national-accounts concept: electricity, gas and other
    # fuels (COICOP 04.5) scaled up to all energy with the HICP weights (energy / COICOP 04.5), so that
    # motor fuels are included; averages over the years of the estimation sample
    years = sorted({p.year for p in q[est]})
    cons, wts = raw["cons"], raw["weights"]
    cy = [p for p in cons.index if p.year in years]
    wy = [p for p in wts.index if p.year in years]
    sce_na = float((cons.loc[cy, "CP045"] / cons.loc[cy, "TOTAL"]).mean()
                   * wts.loc[wy, "NRG"].mean() / wts.loc[wy, "CP045"].mean())
    val_intra = quarterly(raw["intra"], "sum").to_numpy()
    eimyn = val / YN
    # drift of the relative retail energy price that the border price does not explain:
    # intercept of a regression of its change on the current and four lagged changes of LPEMP
    dlpe = np.r_[np.nan, np.diff(lpe)]
    dlm = np.r_[np.nan, np.diff(lpemp)]
    lags = np.column_stack([np.r_[np.full(k, np.nan), dlm[:len(dlm) - k]] for k in range(5)])
    okd = est & np.isfinite(dlpe) & np.isfinite(lags).all(axis=1)
    bd = _ols(dlpe[okd], np.column_stack([np.ones(okd.sum()), lags[okd]]))
    # world real energy price z = import price over the real exchange rate; AR(2) with one root at 0.95
    rho2, sd_pew = float("nan"), float("nan")
    if LER is not None:
        z = lpemp - LER
        u = z[1:] - 0.95 * z[:-1]                       # u(t) = z(t) - 0.95 z(t-1), t = 1..n-1
        y, x = u[1:], u[:-1]
        okz = (est[2:]) & np.isfinite(y) & np.isfinite(x)
        rho2 = float(np.sum(x[okz] * y[okz]) / np.sum(x[okz] ** 2))
        sd_pew = float(np.sqrt(np.mean((y[okz] - rho2 * x[okz]) ** 2)))
    okw = ok & np.isfinite(val_intra)
    targets = dict(WPME=float(np.nanmean(((val + val_intra) / IMN)[okw])),
                   WPME_extra_only=float(np.nanmean((val / IMN)[ok])),
                   SCE_NA=sce_na, EMYN0=float(np.nanmean(eimyn[ok])),
                   retail_trend_removed=float(b[1]), retail_passthrough_regression=float(b[2]),
                   energy_sample_start=str(q[np.where(ok)[0][0]]),
                   DGPEN=float(bd[0]), retail_passthrough_impact=float(bd[1]),
                   retail_passthrough_five_quarters=float(bd[1:].sum()),
                   RHOPEW2=rho2, SD_PEW=sd_pew)
    xval = np.full(len(q), np.nan)
    if raw.get("exports") is not None:
        xval = quarterly(raw["exports"]["EXT_EU27_2020"], "sum").to_numpy()
        xval_intra = quarterly(raw["exports"]["EU27_2020"], "sum").to_numpy()
        okx = ok & np.isfinite(xval) & np.isfinite(xval_intra)
        targets["EMYN0_NET"] = float(np.mean(((val - xval) / YN)[okx]))
        if EXN is not None:
            targets["WPXE"] = float(np.mean(((xval + xval_intra) / EXN)[okx]))
            targets["WPXE_extra_only"] = float(np.mean((xval / EXN)[okx]))
    out = pd.DataFrame({
        "PHIE": dlog(nrg), "PHIH": dlog(tot), "PHICN": dlog(PC_raw),
        "LPEP": lpep, "LPEMP": lpemp, "EIMYN": eimyn, "LHPW": lh, "ZLH": zlh,
        "PHICD": dlog(PC) if PC is not None else dlog(PC_raw),
        "hicp_energy_index": nrg, "hicp_total_index": tot,
        "energy_import_unit_value": ivu, "energy_import_value_meur": val, "energy_export_value_meur": xval,
    }, index=q)
    out.index.name = "period"
    return out, targets


def _backcast_ratio(q_sa, annual, gdp_q):
    """Quarterly series extended backwards with annual data.

    Where the quarterly series exists it is kept. Before that, the annual ratio to GDP is
    interpolated to quarters (shape-preserving cubic through mid-year points) and applied
    to quarterly GDP.
    """
    from scipy.interpolate import PchipInterpolator
    gdp_a = gdp_q.groupby(gdp_q.index.year).agg(["sum", "count"])
    gdp_a = gdp_a.loc[gdp_a["count"] == 4, "sum"]
    annual = annual.copy()
    annual.index = [p.year for p in annual.index]
    ratio_a = (annual / gdp_a).dropna()
    f = PchipInterpolator(ratio_a.index.to_numpy() + 0.5, ratio_a.to_numpy(), extrapolate=True)
    xq = np.array([p.year + (p.quarter - 0.5) / 4 for p in gdp_q.index])
    interp = pd.Series(f(xq), index=gdp_q.index) * gdp_q
    out = q_sa.reindex(gdp_q.index)
    first = q_sa.first_valid_index()
    out[out.index < first] = interp[interp.index < first]
    return out


def _weighted_dlog(levels, weights):
    """Trade-weighted average log change; weights are renormalised over available partners."""
    d = np.log(levels).diff()
    w = weights.reindex(levels.columns).fillna(0.0)
    avail = d.notna().mul(w, axis=1)
    return d.fillna(0.0).mul(w, axis=1).sum(axis=1) / avail.sum(axis=1).replace(0, np.nan)


def _weighted_level(levels, weights):
    w = weights.reindex(levels.columns).fillna(0.0)
    avail = levels.notna().mul(w, axis=1)
    return levels.fillna(0.0).mul(w, axis=1).sum(axis=1) / avail.sum(axis=1).replace(0, np.nan)


def _ols(y, X):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b


# ------------------------------------------------------------------ download
def download_raw(cfg: DataConfig):
    """Fetch every raw input. Returns a dict of quarterly Series / DataFrames."""
    age = cfg.max_age_days
    items = ["B1GQ", "P31_S14_S15", "P3_S13", "P51G", "P6", "P7", "D1"]
    na = ds.wide("namq_10_gdp", ["unit", "na_item"], age, geo=cfg.geo, s_adj="SCA",
                 unit=[cfg.cp_unit, cfg.clv_unit], na_item=items)
    pe = ds.wide("namq_10_pe", "na_item", age, geo=cfg.geo, s_adj="SCA", unit="THS_PER",
                 na_item=["EMP_DC", "SAL_DC", "POP_NC"])
    govq = ds.wide("gov_10q_ggnfa", "na_item", age, geo=cfg.geo, sector="S13", unit=cfg.gov_unit,
                   s_adj="NSA", na_item=["P51G", "D62PAY"])
    gova = ds.wide("gov_10a_main", "na_item", age, geo=cfg.geo, sector="S13", unit=cfg.gov_unit,
                   na_item=["P51G", "D62PAY"])
    rate = ds.series("irt_st_q", age, geo=cfg.rate_geo, int_rt="IRT_M3")

    partners = list(cfg.partners)
    pgdp = ds.wide("naidq_10_gdp", ["unit", "geo"], age, geo=partners, na_item="B1GQ",
                   unit=["CLV_I10", "CP_MNAC"], s_adj="SCA")
    fx = ds.wide("ert_bil_eur_q", "currency", age, currency=[CURRENCY[p] for p in partners],
                 statinfo="AVG", unit="NAC")
    fx.columns = [{v: k for k, v in CURRENCY.items()}[c] for c in fx.columns]

    # foreign short rates: OECD three-month rates, gaps filled with Eurostat, then BIS policy rates
    r = ds.oecd_short_rates(partners, age)
    try:
        r2 = ds.wide("irt_st_q", "geo", age, geo=[p for p in partners if p in ("US", "JP", "UK")],
                     int_rt="IRT_M3")
    except Exception:
        r2 = pd.DataFrame()
    r3 = ds.bis_policy_rates(partners, age)
    idx = r.index.union(r2.index).union(r3.index)
    rates = r.reindex(idx).reindex(columns=partners)
    for other in (r2, r3):
        if not other.empty:
            rates = rates.fillna(other.reindex(idx).reindex(columns=partners))

    tr = ds.eurostat("ext_lt_maineu", age, geo="EU27_2020", partner=partners, sitc06="TOTAL",
                     indic_et=["MIO_EXP_VAL", "MIO_IMP_VAL"])
    yrs = tr["time"].map(lambda p: p.year)
    tr = tr[(yrs >= cfg.weight_years[0]) & (yrs <= cfg.weight_years[1])]
    weights = tr.groupby("partner")["value"].sum()
    weights = (weights / weights.sum()).reindex(partners)

    return dict(na=na, pe=pe, govq=govq, gova=gova, rate=rate, pgdp=pgdp, fx=fx, rates=rates,
                weights=weights,
                vintage={"namq_10_gdp": na.attrs.get("updated", ""),
                         "gov_10q_ggnfa": govq.attrs.get("updated", ""),
                         "naidq_10_gdp": pgdp.attrs.get("updated", "")})


# ------------------------------------------------------------------ transform
def build(cfg: DataConfig, raw=None):
    """Return (observables, calibration, fixed_shocks, info).

    observables : DataFrame indexed by quarter with the 17 series of ``spec.OBSERVABLES``
    calibration : OrderedDict of calibrated parameters (authors' values, with the
                  data-dependent ones replaced)
    fixed_shocks: standard deviations of the four shocks estimated outside the model
    info        : diagnostics (trend growth rates, weights, sample, levels)
    """
    raw = raw or download_raw(cfg)
    na, pe = raw["na"], raw["pe"]
    start = _q(cfg.data_start)
    cp, clv = na[cfg.cp_unit], na[cfg.clv_unit]

    # last quarter with complete data
    last = min(cp.dropna().index.max(), clv.dropna().index.max(), pe.dropna().index.max(),
               raw["govq"].dropna().index.max(), raw["rate"].dropna().index.max(),
               raw["pgdp"].dropna(how="all").index.max(), raw["rates"].dropna(how="all").index.max())
    if cfg.data_end:
        last = min(last, _q(cfg.data_end))
    q = pd.period_range(start, last, freq="Q")
    n = len(q)
    t = np.arange(n, dtype=float)
    est = np.asarray((q >= _q(cfg.est_start)) & (q <= min(_q(cfg.est_end), last)))
    tt = t - t[est].mean()

    def col(frame, name):
        return frame[name].reindex(q).astype(float).to_numpy()

    YN, CN, GN, INT = col(cp, "B1GQ"), col(cp, "P31_S14_S15"), col(cp, "P3_S13"), col(cp, "P51G")
    EXN, IMN, D1 = col(cp, "P6"), col(cp, "P7"), col(cp, "D1")
    Y, C, G, IT = col(clv, "B1GQ"), col(clv, "P31_S14_S15"), col(clv, "P3_S13"), col(clv, "P51G")
    EX, IM = col(clv, "P6"), col(clv, "P7")
    EMP, SAL, POP = col(pe, "EMP_DC"), col(pe, "SAL_DC"), col(pe, "POP_NC")

    P, PC, PI, PX, PM = YN / Y, CN / C, INT / IT, EXN / EX, IMN / IM
    PC_raw = PC.copy()

    # government investment and transfers: seasonal adjustment + backcast with annual ratios
    gdp_q = pd.Series(YN, index=q)
    IGN = _backcast_ratio(_stl_adjust(raw["govq"]["P51G"]), raw["gova"]["P51G"], gdp_q).to_numpy()
    TRN = _backcast_ratio(_stl_adjust(raw["govq"]["D62PAY"]), raw["gova"]["D62PAY"], gdp_q).to_numpy()

    IN = INT - IGN                       # private investment, nominal
    I, IG = IN / PI, IGN / PI
    W = D1 / SAL                         # compensation per employee
    WR = W / P

    trends = {}

    def detrend(ratio, name):
        """Remove the log-linear trend of ``ratio`` (fitted on the estimation sample)."""
        b = np.polyfit(tt[est], np.log(ratio[est]), 1)[0]
        trends[name] = float(b)
        return np.exp(b * tt)

    PM = PM / detrend(PM / P, "dgpm")
    PX = PX / detrend(PX / P, "dgpx")
    PI = PI / detrend(PI / P, "dgpi")
    PC = PC / detrend(PC / P, "dgpc")
    detrend(IM / Y, "dgim")
    detrend(EX / Y, "dgex")
    C = C / detrend(C / Y, "dgc")
    I = I / detrend(I / Y, "dgi")
    IG = IG / detrend(IG / Y, "dgig")
    G = G / detrend(G / Y, "dgg")
    CNd, INd, IGNd, GNd = C * PC, I * PI, IG * PI, G * PC

    # rescale GDP so that domestic absorption equals GDP on average (zero mean trade balance)
    k = float(np.mean(((CNd + INd + IGNd + GNd) / YN)[est]))
    YN, Y = k * YN, k * Y

    # ---- foreign block
    w = raw["weights"]
    pg = raw["pgdp"]
    yw_real = pg["CLV_I10"].reindex(q)
    pw_defl = (pg["CP_MNAC"] / pg["CLV_I10"]).reindex(q)
    e_bil = (1.0 / raw["fx"]).reindex(q)                 # euro per unit of foreign currency
    if raw.get("fx_eur") is not None:
        fx_eur = raw["fx_eur"].reindex(q).astype(float).ffill().bfill()
        e_bil = e_bil.mul(fx_eur, axis=0)                # domestic currency per unit of foreign currency
    YW = np.exp(np.nancumsum(_weighted_dlog(yw_real, w).to_numpy()))
    PW = np.exp(np.nancumsum(_weighted_dlog(pw_defl, w).to_numpy()))
    E = np.exp(np.nancumsum(_weighted_dlog(e_bil, w).to_numpy()))
    if raw.get("foreign_rate") is not None:
        INOMW = raw["foreign_rate"].reindex(q).astype(float).ffill().bfill().to_numpy() / 400.0
    else:
        INOMW = _weighted_level(raw["rates"].reindex(q), w).to_numpy() / 400.0
    INOM = raw["rate"].reindex(q).to_numpy() / 400.0

    X = np.column_stack([np.ones(n), tt])
    ler = np.log(E * PW / P)
    LER = ler - X @ _ols(ler[est], X[est])               # detrended, zero mean on the estimation sample
    trends["dger"] = float(_ols(ler[est], X[est])[1])
    lywy = np.log(YW / Y)
    LYWY = lywy - X @ _ols(lywy[est], X[est])
    trends["dgyw"] = float(_ols(lywy[est], X[est])[1])

    # ---- per capita, labour, transfers
    bpop = _ols(np.log(POP), np.column_stack([np.ones(n), t]))
    POPT = np.exp(np.column_stack([np.ones(n), t]) @ bpop)        # trend population
    gpop0 = float(bpop[1])
    Ypc = Y / POPT
    L = EMP / POPT
    L = L - np.polyfit(tt[est], L[est], 1)[0] * tt                  # linear detrending, mean preserved
    if cfg.detrend_wage_share:
        # wage share as the model sees it: log(L) - log(Y per capita / real wage)
        lws = np.log(L) - np.log(Ypc / WR)
        b = np.polyfit(tt[est], lws[est], 1)[0]
        trends["dgws"] = float(b)
        W = W * np.exp(-b * tt)
        WR = W / P
    TRW = TRN / (W * L * POPT)
    TRW = TRW / detrend(TRW, "dgtrw")

    # relative trade prices: the level depends on index base years, so centre it on the model's
    # steady state (zero) over the estimation sample
    LPMP = np.log(PM / P) - np.mean(np.log(PM / P)[est])
    LPXP = np.log(PX / P) - np.mean(np.log(PX / P)[est])

    dlog = lambda x: np.r_[np.nan, np.diff(np.log(x))]
    obs = pd.DataFrame({
        "E_LCY": np.log(C / Y),
        "E_LER": LER,
        "E_LGY": np.log(G / Y),
        "E_LIGSN": np.log(IGNd / YN),
        "E_LISN": np.log(INd / YN),
        "E_LL": np.log(L),
        "E_GY": dlog(Ypc),
        "E_LYWR": np.log(Ypc / WR),
        "E_INOM": INOM,
        "E_PHI": dlog(P),
        "E_LPMP": LPMP,
        "E_LPXP": LPXP,
        "E_TRW": TRW,
        "E_INOMW": INOMW,
        "E_PHIW": dlog(PW),
        "E_LYWY": LYWY,
        "E_PHIPI": dlog(P / PI),
    }, index=q)[spec.OBSERVABLES]
    obs.index.name = "period"
    e = est[1:]
    obs = obs.iloc[1:]                                   # first quarter is lost to differencing
    if obs.isna().any().any():
        bad = obs.columns[obs.isna().any()].tolist()
        raise ValueError(f"Missing values in observables {bad}; check data coverage for {cfg.geo}.")
    energy, energy_targets = None, None
    if cfg.energy:
        energy, energy_targets = energy_series(cfg, q, P, YN, PC_raw, IMN, est, raw.get("energy"),
                                               PC=PC, LER=LER, EXN=EXN)
        energy_targets["CSN_ref"] = float(np.mean((CNd / YN)[est]))     # mean nominal consumption share
        energy_targets["DGPC"] = float(trends["dgpc"])                  # trend of the consumption price relative to P

    # ---- calibration that depends on the data
    betae = cfg.betae
    if not betae:
        # steady-state real rate = mean of the short rate minus GDP-deflator inflation on the estimation sample
        r_mean = float(np.mean(INOM[est] - dlog(P)[est]))
        if r_mean <= 0:
            raise ValueError(f"Mean real interest rate on the estimation sample is {r_mean:.5f}; "
                             "a positive steady-state real rate is required (set DataConfig.betae explicitly)")
        betae = round(1.0 / (1.0 + r_mean), 6)
    ex_r = 1.0 / betae - 1.0
    gy0 = float(np.polyfit(t[est], np.log(Ypc[est]), 1)[0])
    # BETAE is the discount factor adjusted for trend growth; the utility of households is bounded on the
    # balanced growth path only if BETAE*(1+GY0) < 1, that is, if the steady-state real rate exceeds trend growth
    if betae * (1.0 + gy0) >= 1.0:
        raise ValueError(f"The steady-state real interest rate ({ex_r:.5f} a quarter) does not exceed trend growth "
                         f"per capita ({gy0:.5f}); the problem of the households then has no solution. Use a lower "
                         "DataConfig.betae, or keep it and align the interest rates with DataConfig.rate_constant.")
    # constants of the measurement equations of the short rates: the observed rates are shifted so that
    # their mean real rate on the estimation sample equals the steady-state real rate 1/BETAE-1
    rate_constants = {}
    if cfg.rate_constant:
        for rate, inflation in (("E_INOM", "E_PHI"), ("E_INOMW", "E_PHIW")):
            c = float(np.mean((obs[rate] - obs[inflation])[e])) - ex_r
            obs[rate] = obs[rate] - c
            rate_constants[rate] = round(c, 8)
    ws = float(np.mean(np.exp(obs["E_LL"] - obs["E_LYWR"])[e]))
    cal = spec.CALIBRATION_EA2009.copy()
    cal.update({
        "BETAE": repr(betae), "TAUE": repr(cfg.taue),
        "ALPHAE": repr(round(ws / (1 - cfg.taue), 6)),
        "GSN": repr(round(float(np.mean((GNd / YN)[est])), 6)),
        "IGSN": repr(round(float(np.mean((IGNd / YN)[est])), 6)),
        "TRSN": repr(round(float(np.mean(TRW[est])), 6)),
        "L0": repr(round(float(np.mean(L[est])), 6)),
        "GPOP0": repr(round(gpop0, 8)), "GY0": repr(round(gy0, 6)), "GP0": repr(cfg.gp0),
        "DGIM": repr(round((trends["dgim"] + trends["dgex"]) / 2, 8)),
        "DGEX": repr(round((trends["dgim"] + trends["dgex"]) / 2, 8)),
        "DGPM": repr(round((trends["dgpm"] + trends["dgpx"]) / 2, 8)),
        "DGPX": repr(round((trends["dgpm"] + trends["dgpx"]) / 2, 8)),
    })

    # foreign VAR(1) in deviations from the steady state, no intercept (as the authors)
    GYW = np.r_[np.nan, np.diff(np.log(YW / POPT)) - trends["dgyw"]][1:]
    z = np.column_stack([obs["E_INOMW"] - (ex_r + cfg.gp0), obs["E_PHIW"] - cfg.gp0, GYW - gy0])
    idx = np.where(e)[0]
    idx = idx[idx >= 1]
    xl, yl = z[idx - 1], z[idx].copy()
    rxy = -0.0001
    yl[:, 2] -= rxy * obs["E_LYWY"].to_numpy()[idx - 1]
    B = _ols(yl, xl).T                                   # rows: equations
    # Verify stability of the full 4x4 foreign VECM ([INOMW, PHIW, GYW, LYWY]);
    # if domestic GP0 differs from foreign mean inflation (e.g. HU/RO vs EA20), demean z before OLS.
    B4 = np.zeros((4, 4))
    B4[:3, :3] = B
    B4[2, 3] = rxy
    B4[3, 2] = 1.0
    B4[3, 3] = 1.0
    if float(np.max(np.abs(np.linalg.eigvals(B4)))) >= 1.0 - 1e-5:
        z_dm = z - np.mean(z[idx], axis=0)
        xl, yl = z_dm[idx - 1], z_dm[idx].copy()
        yl[:, 2] -= rxy * obs["E_LYWY"].to_numpy()[idx - 1]
        B = _ols(yl, xl).T
        B4[:3, :3] = B
        if float(np.max(np.abs(np.linalg.eigvals(B4)))) >= 1.0 - 1e-5:
            B[0, 0] = min(B[0, 0], 0.96)
    res = yl - xl @ B.T
    names = [["RII", "RIP", "RIX"], ["RPI", "RPP", "RPX"], ["RXI", "RXP", "RXX"]]
    for i in range(3):
        for j in range(3):
            cal[names[i][j]] = repr(round(float(B[i, j]), 8))
    cal["RXY"] = repr(rxy)
    rho_max = float(np.max(np.abs(np.linalg.eigvals(B))))

    # AR(4) of the relative price of investment
    ppi = obs["E_PHIPI"].to_numpy()
    idx4 = idx[idx >= 4]
    Xp = np.column_stack([ppi[idx4 - j] for j in range(1, 5)])
    bp = _ols(ppi[idx4], Xp)
    for j in range(4):
        cal[f"RHOPPI{j + 1}"] = repr(round(float(bp[j]), 8))
    sd = lambda r: float(np.sqrt(np.mean(r ** 2)))
    fixed = {"E_EPS_INOMW": round(sd(res[:, 0]), 6), "E_EPS_PW": round(sd(res[:, 1]), 6),
             "E_EPS_YW": round(sd(res[:, 2]), 6),
             "E_EPS_PPI": round(sd(ppi[idx4] - Xp @ bp), 6)}

    levels = pd.DataFrame({"gdp_real": Y, "gdp_deflator": P, "consumption_share": CNd / YN,
                           "gov_consumption_share": GNd / YN, "private_investment_share": INd / YN,
                           "gov_investment_share": IGNd / YN,
                           "trade_balance_share": 1 - (CNd + INd + IGNd + GNd) / YN,
                           "employment_rate": L, "wage_share": np.r_[np.nan, np.exp(obs["E_LL"] - obs["E_LYWR"])],
                           "short_rate_annual_pct": INOM * 400, "foreign_rate_annual_pct": INOMW * 400,
                           "foreign_gdp_index": YW, "foreign_price_index": PW,
                           "nominal_exchange_rate_index": E}, index=q)
    info = dict(config=asdict(cfg), sample=dict(first=str(obs.index[0]), last=str(obs.index[-1]),
                                                nobs_total=len(obs)),
                trends=trends, gdp_rescaling=k, weights={p: float(v) for p, v in w.items()},
                foreign_var_max_eigenvalue=rho_max, wage_share=ws, betae=betae, rate_constants=rate_constants,
                vintage=raw.get("vintage", {}),
                deviations=DEVIATIONS + ([] if cfg.betae else [DEVIATION_BETA])
                + ([DEVIATION_RATE] if cfg.rate_constant else []))
    extra = dict(info=info, levels=levels)
    if energy is not None:
        extra["energy"] = energy.iloc[1:]
        info["energy_targets"] = energy_targets
    return obs, cal, fixed, extra


def estimation_window(obs, cfg: DataConfig, through_end=False):
    """Dynare first_obs / presample / nobs for the configured estimation sample.

    With ``through_end`` the window runs to the last available quarter (used for the
    smoother and the shock decomposition beyond the estimation sample).
    """
    idx = obs.index
    presample = int((idx < _q(cfg.est_start)).sum())
    last = idx[-1] if through_end else min(_q(cfg.est_end), idx[-1])
    nobs = int((idx <= last).sum())
    return dict(first_obs=1, presample=presample, nobs=nobs)


def save(obs, cal, fixed, extra, out_dir):
    """Write the data set and its calibration to ``out_dir`` (CSV + JSON)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    obs.to_csv(out_dir / "observables.csv", float_format="%.12g")
    extra["levels"].to_csv(out_dir / "levels.csv", float_format="%.10g")
    if "energy" in extra:
        extra["energy"].to_csv(out_dir / "energy.csv", float_format="%.12g")
    (out_dir / "calibration.json").write_text(json.dumps(dict(calibration=cal, fixed_shocks=fixed), indent=1))
    (out_dir / "data_info.json").write_text(json.dumps(extra["info"], indent=1))
    return out_dir


def save_workbook(obs, cal, fixed, extra, path):
    """Store a prepared quarterly snapshot, including its provenance."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        tables = {"Observables": obs, "Levels": extra["levels"]}
        if "energy" in extra:
            tables["Energy"] = extra["energy"]
        for name, table in tables.items():
            table = table.copy()
            table.index = table.index.astype(str)
            table.to_excel(writer, sheet_name=name, index_label="period")
        metadata = {"calibration": cal, "fixed_shocks": fixed, "info": extra["info"]}
        rows = [(group, key, json.dumps(value)) for group, values in metadata.items()
                for key, value in values.items()]
        pd.DataFrame(rows, columns=["group", "key", "json"]).to_excel(
            writer, sheet_name="Metadata", index=False)
    return path


def load_workbook(path):
    with pd.ExcelFile(path, engine="openpyxl") as workbook:
        def table(name):
            df = workbook.parse(name, index_col="period")
            df.index = pd.PeriodIndex(df.index, freq="Q")
            return df

        metadata = {}
        for group, key, value in workbook.parse("Metadata", dtype=str).itertuples(index=False):
            metadata.setdefault(group, {})[key] = json.loads(value)
        extra = {"info": metadata["info"], "levels": table("Levels")}
        if "Energy" in workbook.sheet_names:
            extra["energy"] = table("Energy")
        return table("Observables"), metadata["calibration"], metadata["fixed_shocks"], extra


def load(out_dir):
    """Read back a data set written by :func:`save`."""
    from collections import OrderedDict
    out_dir = Path(out_dir)
    if out_dir.suffix.lower() == ".xlsx":
        return load_workbook(out_dir)
    obs = pd.read_csv(out_dir / "observables.csv")
    obs.index = pd.PeriodIndex(obs.pop("period"), freq="Q")
    js = json.loads((out_dir / "calibration.json").read_text(), object_pairs_hook=OrderedDict)
    info = json.loads((out_dir / "data_info.json").read_text())
    levels = pd.read_csv(out_dir / "levels.csv", index_col=0)
    extra = dict(info=info, levels=levels)
    if (out_dir / "energy.csv").exists():
        en = pd.read_csv(out_dir / "energy.csv")
        en.index = pd.PeriodIndex(en.pop("period"), freq="Q")
        extra["energy"] = en
    return obs, js["calibration"], js["fixed_shocks"], extra
