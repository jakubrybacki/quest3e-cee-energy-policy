# -*- coding: utf-8 -*-
"""Download raw series (Eurostat dissemination API) with an on-disk cache.

Only the Eurostat API is used: it serves the EU and euro-area national accounts,
government accounts, labour input and interest rates, and (through the
"international data cooperation" tables) the same items for the main trading
partners. No API key is needed.
"""
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import paths

EUROSTAT_API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
EUROSTAT_COMEXT_API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
_SESSION = None


def _session():
    global _SESSION
    if _SESSION is None:
        import requests
        _SESSION = requests.Session()
        _SESSION.headers["User-Agent"] = "quest3-pipeline/0.1 (research)"
    return _SESSION


def _parse_period(p):
    """'2020-Q3' -> Period('2020Q3'); '2020' -> Period('2020', 'Y'); '2020-03' -> monthly."""
    p = str(p)
    if "-Q" in p:
        return pd.Period(p.replace("-", ""), freq="Q")
    if "Q" in p:
        return pd.Period(p, freq="Q")
    if len(p) == 4:
        return pd.Period(p, freq="Y")
    return pd.Period(p, freq="M")


def _jsonstat_to_frame(js):
    """Flatten a JSON-stat 2.0 response into a tidy DataFrame (one row per observation)."""
    ids, sizes = js["id"], js["size"]
    cats = []
    for d in ids:
        idx = js["dimension"][d]["category"]["index"]
        cats.append([k for k, _ in sorted(idx.items(), key=lambda kv: kv[1])])
    values = js.get("value", {})
    if isinstance(values, list):
        values = {str(i): v for i, v in enumerate(values) if v is not None}
    if not values:
        return pd.DataFrame(columns=ids + ["value"])
    flat = np.fromiter((int(k) for k in values.keys()), dtype=np.int64, count=len(values))
    vals = np.fromiter((np.nan if v is None else float(v) for v in values.values()),
                       dtype=float, count=len(values))
    cols = {}
    rem = flat.copy()
    for d, size, cat in zip(reversed(ids), reversed(sizes), reversed(cats)):
        cols[d] = np.asarray(cat, dtype=object)[rem % size]
        rem //= size
    df = pd.DataFrame({d: cols[d] for d in ids})
    df["value"] = vals
    return df


def eurostat(dataset, max_age_days=7, retries=3, **filters):
    """Fetch a filtered Eurostat data set as a tidy DataFrame.

    ``filters`` are dimension=value or dimension=[values], e.g.
    ``eurostat("namq_10_gdp", geo="EU27_2020", na_item=["B1GQ", "P6"], unit="CP_MEUR", s_adj="SCA")``.
    Responses are cached in the temporary data cache for ``max_age_days``.
    """
    params = []
    for k, v in sorted(filters.items()):
        for item in (v if isinstance(v, (list, tuple)) else [v]):
            params.append((k, item))
    key = hashlib.md5(json.dumps([dataset, params]).encode()).hexdigest()[:12]
    cache = paths.WORK / "downloads" / f"{dataset}_{key}.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    js = None
    if cache.exists() and (time.time() - cache.stat().st_mtime) < max_age_days * 86400:
        js = json.loads(cache.read_text())
    if js is None:
        import requests

        last = None
        for attempt in range(retries):
            try:
                r = _session().get(EUROSTAT_API + dataset, params=params + [("format", "JSON"), ("lang", "EN")],
                                   timeout=60)
                if r.status_code == 200:
                    js = r.json()
                    cache.write_text(json.dumps(js))
                    break
                last = f"HTTP {r.status_code}: {r.text[:300]}"
                if r.status_code in (400, 404):
                    break
            except requests.RequestException as e:      # network hiccup: retry
                last = repr(e)
            time.sleep(2 * (attempt + 1))
        if js is None:
            if cache.exists():                           # stale cache beats no data
                js = json.loads(cache.read_text())
            else:
                raise RuntimeError(f"Eurostat request failed for {dataset} {dict(filters)}: {last}")
    df = _jsonstat_to_frame(js)
    if "time" in df:
        df["time"] = df["time"].map(_parse_period)
    df.attrs["updated"] = js.get("updated", "")
    df.attrs["label"] = js.get("label", "")
    df.attrs["dataset"] = dataset
    return df


def eurostat_comext(dataset, max_age_days=7, retries=3, **filters):
    """Fetch a filtered Eurostat Comext data set (e.g. ds-045409) as a tidy DataFrame."""
    params = []
    for k, v in sorted(filters.items()):
        for item in (v if isinstance(v, (list, tuple)) else [v]):
            params.append((k, item))
    key = hashlib.md5(json.dumps(["comext", dataset, params]).encode()).hexdigest()[:12]
    cache = paths.WORK / "downloads" / f"comext_{dataset}_{key}.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    js = None
    if cache.exists() and (time.time() - cache.stat().st_mtime) < max_age_days * 86400:
        js = json.loads(cache.read_text())
    if js is None:
        import requests
        last = None
        for attempt in range(retries):
            try:
                r = _session().get(EUROSTAT_COMEXT_API + dataset, params=params + [("format", "JSON"), ("lang", "EN")],
                                   timeout=60)
                if r.status_code == 200:
                    js = r.json()
                    cache.write_text(json.dumps(js))
                    break
                last = f"HTTP {r.status_code}: {r.text[:300]}"
                if r.status_code in (400, 404):
                    break
            except requests.RequestException as e:
                last = repr(e)
            time.sleep(2 * (attempt + 1))
        if js is None:
            if cache.exists():
                js = json.loads(cache.read_text())
            else:
                raise RuntimeError(f"Eurostat Comext request failed for {dataset} {dict(filters)}: {last}")
    df = _jsonstat_to_frame(js)
    df.attrs["updated"] = js.get("updated", "")
    df.attrs["label"] = js.get("label", "")
    df.attrs["dataset"] = dataset
    return df


def series(dataset, max_age_days=7, **filters):
    """Like :func:`eurostat` but for a selection that identifies a single series; returns it
    as a Series indexed by period."""
    df = eurostat(dataset, max_age_days=max_age_days, **filters)
    if df.empty:
        raise KeyError(f"No observations: {dataset} {filters}")
    dims = [c for c in df.columns if c not in ("time", "value")]
    varying = [c for c in dims if df[c].nunique() > 1]
    if varying:
        raise ValueError(f"Selection is not a single series in {dataset}: {varying} vary")
    s = df.set_index("time")["value"].sort_index()
    s.name = dataset
    return s


def wide(dataset, columns, max_age_days=7, **filters):
    """Eurostat selection pivoted to a period x ``columns`` table (``columns`` is a dimension
    name or a list of names); all other dimensions must be fixed by the filters."""
    df = eurostat(dataset, max_age_days=max_age_days, **filters)
    if df.empty:
        raise KeyError(f"No observations: {dataset} {filters}")
    cols = [columns] if isinstance(columns, str) else list(columns)
    other = [c for c in df.columns if c not in cols + ["time", "value"] and df[c].nunique() > 1]
    if other:
        raise ValueError(f"Dimensions {other} are not fixed in {dataset}")
    out = df.pivot_table(index="time", columns=cols, values="value", aggfunc="first").sort_index()
    out.attrs.update(df.attrs)
    return out


def fetch_csv(url, cache_name, max_age_days=7, retries=3, timeout=90):
    """Download a CSV (OECD / BIS SDMX endpoints) with the same caching rules as Eurostat."""
    import io

    import requests
    cache = paths.WORK / "downloads" / cache_name
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists() and (time.time() - cache.stat().st_mtime) < max_age_days * 86400:
        return pd.read_csv(cache)
    last = None
    for attempt in range(retries):
        try:
            r = _session().get(url, timeout=timeout)
            if r.status_code == 200 and len(r.text) > 100:
                df = pd.read_csv(io.StringIO(r.text))
                df.to_csv(cache, index=False)
                return df
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = repr(e)
        time.sleep(3 * (attempt + 1))
    if cache.exists():
        return pd.read_csv(cache)
    raise RuntimeError(f"Download failed ({last}): {url}")


OECD_AREA = {"US": "USA", "UK": "GBR", "CH": "CHE", "JP": "JPN", "KR": "KOR", "CA": "CAN",
             "NO": "NOR", "AU": "AUS", "SE": "SWE", "DK": "DNK",
             "PL": "POL", "CZ": "CZE", "HU": "HUN", "RO": "ROU"}
BIS_AREA = {"US": "US", "UK": "GB", "CH": "CH", "JP": "JP", "KR": "KR", "CA": "CA", "NO": "NO",
            "AU": "AU", "SE": "SE", "DK": "DK",
            "PL": "PL", "CZ": "CZ", "HU": "HU", "RO": "RO", "EA": "XM"}


def oecd_short_rates(partners, max_age_days=7):
    """Three-month interbank rates (percent per annum, quarterly) from the OECD, by partner."""
    areas = "+".join(OECD_AREA[p] for p in partners)
    url = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_FINMARK,4.0/"
           f"{areas}.Q.IR3TIB.PA.....?startPeriod=1990-Q1&format=csvfile")
    df = fetch_csv(url, "oecd_ir3tib_" + "_".join(partners) + ".csv", max_age_days)
    inv = {v: k for k, v in OECD_AREA.items()}
    df["geo"] = df["REF_AREA"].map(inv)
    df["time"] = df["TIME_PERIOD"].map(_parse_period)
    return df.pivot_table(index="time", columns="geo", values="OBS_VALUE", aggfunc="first").sort_index()


def bis_policy_rates(partners, max_age_days=7):
    """Central bank policy rates (percent per annum), quarterly averages of monthly BIS data."""
    areas = "+".join(BIS_AREA[p] for p in partners)
    url = (f"https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/M.{areas}"
           "?startPeriod=1990-01&format=csv")
    df = fetch_csv(url, "bis_cbpol_" + "_".join(partners) + ".csv", max_age_days)
    inv = {v: k for k, v in BIS_AREA.items()}
    df = df[["REF_AREA", "TIME_PERIOD", "OBS_VALUE"]].copy()
    df["geo"] = df["REF_AREA"].map(inv)
    df["time"] = pd.PeriodIndex(df["TIME_PERIOD"].astype(str), freq="M").asfreq("Q")
    df["OBS_VALUE"] = pd.to_numeric(df["OBS_VALUE"], errors="coerce")
    return df.pivot_table(index="time", columns="geo", values="OBS_VALUE", aggfunc="mean").sort_index()


def short_rates_with_fallback(geos, max_age_days=7):
    """Quarterly 3-month short rates by geo: Eurostat irt_st_q, gaps filled with OECD IR3TIB, then BIS policy rates.

    Eurostat ``irt_st_q`` stops at 2015Q1 for PL, CZ, HU and RO; filling with OECD 3M interbank
    rates and BIS central bank policy rates keeps 2015Q2-2026 accurate without flat-filling.
    """
    geos = list(dict.fromkeys(geos))
    try:
        r_eu = wide("irt_st_q", "geo", max_age_days, geo=geos, int_rt="IRT_M3")
    except Exception:
        r_eu = pd.DataFrame()
    oecd_geos = [g for g in geos if g in OECD_AREA]
    try:
        r_oecd = oecd_short_rates(oecd_geos, max_age_days) if oecd_geos else pd.DataFrame()
    except Exception:
        r_oecd = pd.DataFrame()
    bis_geos = [g for g in geos if g in BIS_AREA]
    try:
        r_bis = bis_policy_rates(bis_geos, max_age_days) if bis_geos else pd.DataFrame()
    except Exception:
        r_bis = pd.DataFrame()
    idx = pd.PeriodIndex([], freq="Q")
    for frame in (r_eu, r_oecd, r_bis):
        if not frame.empty:
            idx = idx.union(frame.index)
    out = pd.DataFrame(index=idx, columns=geos, dtype=float)
    for frame in (r_eu, r_oecd, r_bis):
        if not frame.empty:
            out = out.fillna(frame.reindex(idx).reindex(columns=geos))
    return out.sort_index()


def dimension_values(dataset, dim, **filters):
    """Codes available in one dimension for a given filter (used to probe coverage)."""
    df = eurostat(dataset, **filters)
    return sorted(df[dim].unique())
