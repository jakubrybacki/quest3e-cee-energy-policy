"""Build the Section 4.3 shock decomposition and quarterly event comparison."""
from pathlib import Path

import numpy as np
import pandas as pd


ECONOMIES = {"EU28": "EU-27", "PL": "Poland", "CZ": "Czechia", "HU": "Hungary",
             "SK": "Slovakia", "RO": "Romania"}
YEARS = range(2020, 2026)
SHOCKS = {"E_EPS_PEW": "World", "E_EPS_ETAEN": "Wedge"}
OUTCOMES = {"E_PHIC": "Consumption deflator inflation", "E_GY": "Real GDP growth"}
EVENTS = {
    ("CZ", "2021Q4"): "VAT waived on electricity and gas in November and December.",
    ("CZ", "2022Q1"): "VAT waiver expired on 1 January.",
    ("CZ", "2022Q4"): "Savings tariff introduced and renewable-energy charge waived in October.",
    ("CZ", "2023Q1"): "Savings tariff expired and commodity price ceilings took effect in January.",
    ("HU", "2022Q1"): "HUF 480/liter fuel price cap (from Nov. 2021; statutory from Jan. 1) held motor-fuel HICP flat.",
    ("HU", "2022Q3"): "Higher administered utility rate above the consumption threshold from August.",
    ("PL", "2022Q2"): "Embargo on Russian coal took effect on 16 April; solid-fuel HICP (COICOP 04.5.4) surged in April--June.",
    ("PL", "2023Q1"): r"VAT returned to 23\% in January as the electricity price freeze took effect.",
    ("RO", "2022Q2"): "Consumption-band electricity ceilings took effect on 1 April.",
}


def country_split(folder, country):
    raw = pd.read_csv(folder / "smooth/export/shock_decomposition.csv")
    frames = []
    for variable in OUTCOMES:
        periods = pd.read_csv(folder / f"tables/decomposition_{variable}.csv")["period"]
        selected = raw.loc[(raw.variable == variable) & raw.component.isin(SHOCKS)]
        q = selected.pivot(index="t", columns="component", values="value").rename(columns=SHOCKS)
        np.testing.assert_array_equal(q.index, np.arange(1, len(periods) + 1))
        q.index = pd.PeriodIndex(periods, freq="Q")
        q = q.loc["2020Q1":"2025Q4", ["World", "Wedge"]]
        if q.isna().any().any() or not q.index.equals(pd.period_range("2020Q1", "2025Q4", freq="Q")):
            raise ValueError(f"Incomplete shock decomposition for {country} {variable}")
        annual = 100 * q.groupby(q.index.year).sum()
        annual.index.name = "year"
        reference = pd.read_csv(folder / f"tables/annual_contributions_{variable}.csv", index_col="year")
        np.testing.assert_allclose(annual.sum(axis=1), reference.loc[annual.index, "Energy"], atol=1e-8, rtol=0)
        frames.append(annual.reset_index().assign(economy=country, variable=variable))
    return pd.concat(frames)


def country_events(folder, country):
    series = pd.read_csv(folder / "tables/smoothed_shocks.csv", index_col="period")["E_EPS_ETAEN"]
    sigma = pd.read_csv(folder / "tables/estimates.csv", index_col="name").at["E_EPS_ETAEN", "mode"]
    z = series.loc["2021Q1":"2023Q4"] / sigma
    if not z.index.equals(pd.period_range("2021Q1", "2023Q4", freq="Q").astype(str)) or not np.isfinite(z).all() or sigma <= 0:
        raise ValueError(f"Invalid crisis-period innovations for {country}")
    peak = z.abs().idxmax()
    rows = []
    for quarter, value in z.items():
        event = EVENTS.get((country, quarter))
        if event or quarter == peak:
            rows.append(dict(economy=country, quarter=quarter, innovation=value*sigma, sigma=sigma,
                             standardized=value, peak=(quarter == peak), event=event or ""))
    return rows


def build_energy_split(outputs_dir: Path, dest_dir: Path):
    dest_dir.mkdir(parents=True, exist_ok=True)
    data = pd.concat([country_split(outputs_dir / c, c) for c in ECONOMIES], ignore_index=True)
    data.to_csv(dest_dir / "energy_split.csv", index=False)
    lines = [r"\begin{table}[htbp]\centering\begin{threeparttable}",
             r"\caption{World energy prices and the domestic retail wedge: annual contributions}",
             r"\label{tab:energy_split}\footnotesize",
             r"\setlength{\tabcolsep}{3pt}\begin{tabular}{llrrrrrr}\toprule",
             "Economy & Shock & " + " & ".join(map(str, YEARS)) + r" \\\midrule"]
    for variable, label in OUTCOMES.items():
        lines.append(r"\multicolumn{8}{l}{\emph{" + label + r"}} \\")
        for country, name in ECONOMIES.items():
            rows = data[(data.economy == country) & (data.variable == variable)].sort_values("year")
            for component, shock in [("World", "World energy price"), ("Wedge", "Domestic retail wedge")]:
                cells = [f"${v:+.2f}$" for v in rows[component]]
                economy = name if component == "World" else ""
                lines.append(" & ".join([economy, shock, *cells]) + r" \\")
            if country != "RO":
                lines.append(r"\addlinespace[2pt]")
        lines.append(r"\midrule" if variable == "E_PHIC" else r"\bottomrule")
    lines += [r"\end{tabular}\begin{tablenotes}[flushleft]\footnotesize",
              r"\item Contributions are in percentage points of Q4-on-Q4 change. The two unrounded components sum to the energy contribution in Table~\ref{tab:cee_energy_contributions}.",
              r"\end{tablenotes}\end{threeparttable}\end{table}"]
    (dest_dir / "energy_split.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    events = pd.DataFrame([r for c in ECONOMIES for r in country_events(outputs_dir / c, c)])
    events.to_csv(dest_dir / "retail_wedge_events.csv", index=False)
    lines = [r"\begin{table}[htbp]\centering\begin{threeparttable}",
             r"\caption{Retail pricing innovations and the timing of household energy measures}",
             r"\label{tab:wedge_events}\small\begin{tabularx}{\linewidth}{llrX}\toprule",
             r"Economy & Quarter & Innovation ($\sigma$) & Policy timing \\ \midrule"]
    for r in events.itertuples():
        value = f"{r.standardized:+.2f}"
        cell = r"$\mathbf{" + value + "}$" if r.peak else "$" + value + "$"
        event = r.event or ("Aggregate benchmark." if r.economy == "EU28" else "No specific measure identified for this quarter.")
        lines.append(f"{ECONOMIES[r.economy]} & {r.quarter} & {cell} & {event}" + r" \\")
    lines += [r"\bottomrule\end{tabularx}\begin{tablenotes}[flushleft]\footnotesize",
              r"\item Bold marks the largest absolute innovation in each economy during 2021--2023. Additional rows mark selected policy changes. Innovations are divided by the country-specific shock standard deviation at the posterior mode. Policy dates and sources are given in Appendix~\ref{app:calibration}.",
              r"\end{tablenotes}\end{threeparttable}\end{table}"]
    (dest_dir / "retail_wedge_events.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
