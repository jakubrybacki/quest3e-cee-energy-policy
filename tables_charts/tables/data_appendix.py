"""Tables for Appendix A, using the inputs of the published country runs."""
import json
import re
from pathlib import Path

import pandas as pd

from config import COUNTRIES, COL_HEADERS


# Source names are expanded below the data table in the manuscript.
OBS = {
    "E_LCY": ("Consumption share", "National Accounts", "Log ratio of real household and NPISH consumption to GDP; share trend removed."),
    "E_LER": ("Real exchange rate", "Foreign, National Accounts", "Log effective nominal exchange rate times the foreign deflator divided by the domestic GDP deflator, linearly detrended."),
    "E_LGY": ("Government consumption", "National Accounts", "Log real government consumption relative to real GDP, adjusted for the share trend."),
    "E_LIGSN": ("Public investment", "Fiscal, National Accounts", "Log detrended government gross fixed capital formation at current prices divided by nominal GDP."),
    "E_LISN": ("Private investment", "Fiscal, National Accounts", "Log detrended nominal private investment divided by nominal GDP. Private investment is total less government investment."),
    "E_LL": ("Employment", "Labor", "Employment divided by trend population; remove the linear slope from the ratio, then take logs."),
    "E_GY": ("Real GDP growth", "National Accounts, Labor", "Quarterly log change in real GDP divided by trend population."),
    "E_LYWR": ("Output relative to wages", "National Accounts, Labor", "Log real GDP per trend capita relative to the GDP-deflated wage per employee. Wage-share trend adjustment where enabled."),
    "E_INOM": ("Domestic short rate", "Rates", "Annual rate divided by 400, less the measurement offset. Omitted for Slovakia."),
    "E_PHI": ("GDP inflation", "National Accounts", "Quarterly log change in nominal GDP divided by chain-linked real GDP."),
    "O_LPMP": ("Relative import price", "National Accounts", "Log import deflator relative to the GDP deflator, detrended and centered. Includes energy imports."),
    "O_LPXP": ("Relative export price", "National Accounts", "Log export deflator relative to the GDP deflator, detrended and centered. Includes energy exports."),
    "E_TRW": ("Transfers", "Fiscal, National Accounts, Labor", "Cash social benefits divided by the wage bill, with the log-linear trend removed from the ratio."),
    "E_INOMW": ("Foreign short rate", "Rates, Foreign", "Euro-area three-month rate for the CEE-5; partner-weighted rates for the EU benchmark. Divide by 400 and adjust for the measurement constant."),
    "E_PHIW": ("Foreign inflation", "Foreign", "Quarterly log change in the trade-weighted partner GDP deflator."),
    "E_LYWY": ("Relative foreign output", "Foreign, National Accounts", "Log trade-weighted foreign real GDP relative to domestic real GDP, linearly detrended."),
    "E_PHIPI": ("Relative investment inflation", "National Accounts", "Quarterly log change in the GDP deflator divided by the trend-adjusted investment deflator."),
    "O_PHIEN": ("Retail energy inflation", "HICP", "Seasonally adjust the monthly energy index, average three months per quarter and take the quarterly log change."),
    "E_LPEMP": ("Border energy price", "Trade, Foreign, National Accounts", "Quarterly EU fuel import unit value in domestic currency, relative to the GDP deflator. Log ratio centered on the reference period."),
    "E_PHIC": ("Consumption inflation", "National Accounts", "Quarterly log change in the private consumption deflator after removing its trend relative to the GDP deflator."),
    "E_ZLH": ("Hours shortfall", "Hours", "Negative deviation of log hours per employed person from its fitted linear trend. Observed only in 2020Q1--2021Q4."),
}


# Printed notation, in thematic order. The CSV retains the original model keys.
OBS_SYMBOLS = r"""\log(C/Y)|q|\log(G/Y)|\log(I_N^G/Y_N)|\log(I_N/Y_N)|\log L|g_Y|\log(Y_{pc}/w^r)|i|\pi|p^M|p^X|TR/W|i^F|\pi^F|\log(Y^F/Y)|\pi^{Y/I}|\pi^{EN}|p^b|\pi^C|z^{LH}""".split("|")

CALIBRATION = r"""
BETAE|\beta|Discount factor
THETAE|\theta|Substitution across labor varieties
TAUE|\tau|Goods price markup parameter
GP0|\bar{\pi}|Steady-state inflation
RHOPEW1|\rho_1|World energy price, first root
RHOPEW2|\rho_2|World energy price, second root
SD E_EPS_PEW|\sigma_w|World energy price innovation
SIGEN|\sigma_{EN}|Energy substitution elasticity
SCE|s_C^E|Household energy weight
SEP|s_E^P|Firm energy weight
SFPEN|s_{f,EN}|Forward-looking tariff weight
EMSN0|\mathrm{EMSN}_0|Net energy imports / GDP
WEMO|\omega_M^E|Energy weight in imports
WEXO|\omega_X^E|Energy weight in exports
DGPEN|\delta_{\pi,EN}|Energy inflation drift
ALPHAE|\alpha_L|Labor elasticity of value added
ALPHAGE|\alpha_G|Public capital exponent is 1 minus this value
ALPHAX|\alpha_X|Output weight in export demand
EXSCALE|\kappa_X|Export demand scale
DELTAE|\delta|Private capital depreciation
DELTAGE|\delta^G|Public capital depreciation
A1E|a_1|Linear utilization cost
UCAP0|\bar{u}|Capacity utilization
OMEGE|\omega|Leisure weight in utility
L0|\bar L|Employment
LOL|\bar L^{OH}|Overhead labor share
ZETE|\zeta|Money demand interest elasticity
GSN|\overline{G}|Government consumption / GDP
IGSN|\overline{I^G/Y}|Public investment / GDP
ISN|\overline{I/Y}|Private investment / GDP
TRSN|\overline{TR/Y}|Transfers / GDP
BGTAR|\overline{B/Y}|Target debt / quarterly GDP
BGADJ1|10^{6}\phi_B|Tax response to debt gap (scaled)
BGADJ2|\phi_{\Delta B}|Tax response to debt change
SSC|ssc|Social security contribution rate
TP|t_p|Corporate profit tax rate
TVAT|t_v|Consumption tax (VAT) rate
TW0|t_{w,0}|Steady-state labor income tax rate
TW1|t_{w,1}|Labor income tax schedule coefficient
E_EX_R|\bar r|Domestic real interest rate
E_EX_RW|\bar r^F|Foreign real interest rate
E_EX_INOMW|\bar i^F|Foreign nominal interest rate
INFLAGE|\rho_{\pi^*}|Inflation target persistence
GPW0|\bar\pi^F|Foreign inflation trend
GY0|\bar g_Y|Real output growth trend
GYW0|\bar g_Y^F|Foreign output growth trend
GTFP0|\bar g_A|Productivity growth trend
GPOP0|\bar g_N|Population growth trend
GPCPI0|\bar g^{Y/I}_P|Relative investment price drift
DGEX|d_{X/Y}|Trend in export volume ratio
DGIM|d_{M/Y}|Trend in import volume ratio
DGPM|d_{P_M/P}|Relative import price trend
DGPX|d_{P_X/P}|Relative export price trend
LYWY0|\overline{\log(Y^F/Y)}|Relative foreign output
RHOEXE|\rho_X|Export demand persistence
RHOLOL|\rho_{OH}|Overhead labor persistence
RXY|\rho_{Y^F,Y}|Foreign output correction
RHOPPI1|\rho^{Y/I}_1|Relative price persistence, lag 1
RHOPPI2|\rho^{Y/I}_2|Relative price persistence, lag 2
RHOPPI3|\rho^{Y/I}_3|Relative price persistence, lag 3
RHOPPI4|\rho^{Y/I}_4|Relative price persistence, lag 4
SD E_EPS_FS|\sigma_{FS}|Forced saving outside pandemic
SD E_EPS_LH|\sigma_{LH}|Labor hoarding outside pandemic
2020--21 SD E_EPS_FS|\sigma_{FS}^{pand}|Forced saving during pandemic
2020--21 SD E_EPS_LH|\sigma_{LH}^{pand}|Labor hoarding during pandemic
SD E_EPS_INOMW|\sigma_{i^F}|Foreign interest rate shock
SD E_EPS_PW|\sigma_{\pi^F}|Foreign inflation shock
SD E_EPS_YW|\sigma_{Y^F}|Foreign output shock
SD E_EPS_M|\sigma_i|Domestic monetary shock (if fixed)
SD E_EPS_TRLC|\sigma_{TR,LC}|Targeted transfer shock in estimation
Offset E_INOM|c_i|Domestic rate measurement offset
Offset E_INOMW|c_{i^F}|Foreign rate measurement offset
""".strip().splitlines()

FOREIGN_VAR = {"I": "i^F", "P": r"\pi^F", "X": "g_Y^F"}
for row_key, row_symbol in FOREIGN_VAR.items():
    for col_key, col_symbol in FOREIGN_VAR.items():
        CALIBRATION.append(
            f"R{row_key}{col_key}|" + rf"\rho_{{{row_symbol},{col_symbol}}}|Foreign VAR coefficient"
        )


# Notation follows Table 1 for parameters reported in both tables.
PRIOR_PANELS = {
    "Energy and consumer prices": r"""
ALPHAEN|\alpha^{EN}|Border commodity cost share
GAMPEN|\gamma_{PEN}|Retail energy price adjustment cost
RHOETAEN|\rho_{\eta,EN}|Retail energy wedge persistence
RHOPC|\rho_{PC}|Consumer-price wedge persistence""",
    "Households, production and nominal rigidities": r"""
SLC|s_{LC}|Liquidity-constrained household share
HABE|h|Consumption habit
HABLE|h_L|Leisure habit
SIGC|\sigma_C|Inverse intertemporal elasticity
KAPPAE|\kappa|Labor supply curvature
A2E|\gamma_{u,2}|Quadratic utilization cost
GAMIE|\gamma_I|Adjustment cost of investment relative to capital
GAMI2E|\gamma_{\Delta I}|Investment growth adjustment cost
GAMLE|\gamma_L|Labor adjustment cost
GAMPE|\gamma_P|Domestic price adjustment cost
GAMWE|\gamma_W|Wage adjustment cost
SFPE|s_f^P|Forward-looking price share
SFWE|s_f^W|Forward-looking wage share
WRLAG|\theta_W|Real wage persistence""",
    "Trade and risk premia": r"""
SE|s_H|Home bias in non-energy absorption
SIGEXE|\sigma_X|Export price elasticity
SIGIME|\sigma_M|Import price elasticity
GAMPME|\gamma_{PM}|Import price adjustment cost
GAMPXE|\gamma_{PX}|Export price adjustment cost
SFPME|s_f^{PM}|Forward-looking import price share
SFPXE|s_f^{PX}|Forward-looking export price share
RHOPCPM|\rho_{PC,PM}|Import demand lag
RHOPWPX|\rho_{PW,PX}|Export demand lag
RPREME|\phi_{NFA}|External premium response to net foreign assets
RPREMK|rp_K|Equity risk premium""",
    "Fiscal and monetary policy rules": r"""
G1E|\tau_{\Delta Y}^{G}|Public consumption response to output gap change
GSLAG|\tau_{lag}^{G}|Public consumption smoothing
GVECM|\tau_{adj}^{G}|Public consumption error correction
IG1E|\tau_{\Delta Y}^{IG}|Public investment response to output gap change
IGSLAG|\tau_{lag}^{IG}|Public investment smoothing
IGVECM|\tau_{adj}^{IG}|Public investment error correction
TR1E|\tau_{L}^{TR}|Transfer response to employment gap
ILAGE|\rho_i|Interest-rate smoothing
TINFE|\tau_\pi|Policy rate response to inflation
TYE1|\tau_Y|Policy rate response to output gap
TYE2|\tau_{\Delta Y}|Policy rate response to output gap change""",
    "Shock persistence and trend smoothing": r"""
RHOCE|\rho_C|Consumption preferences
RHOETA|\rho_\eta|Domestic price markup
RHOETAM|\rho_{\eta,M}|Import price markup
RHOETAX|\rho_{\eta,X}|Export price markup
RHOGE|\rho_G|Government consumption
RHOIG|\rho_{IG}|Government investment
RHOTR|\rho_{TR}|Transfers
RHOLE|\rho_L|Labor supply
RHORPE|\rho_{rp,E}|Exchange-rate risk premium
RHORPK|\rho_{rp,K}|Investment risk premium
RHOL0|\rho_{\bar L}|Trend employment smoothing
RHOUCAP0|\rho_{\bar u}|Trend utilization smoothing""",
    "Innovation standard deviations": r"""
stderr E_EPS_ETAEN|\sigma_{\eta,EN}|Retail energy wedge
stderr E_EPS_PC|\sigma_{PC}|Consumer-price wedge
stderr E_EPS_C|\sigma_{\varepsilon^C}|Consumption preferences
stderr E_EPS_ETA|\sigma_\eta|Domestic price markup
stderr E_EPS_ETAM|\sigma_{\eta,M}|Import price markup
stderr E_EPS_ETAX|\sigma_{\eta,X}|Export price markup
stderr E_EPS_EX|\sigma_{\varepsilon^X}|Trade
stderr E_EPS_G|\sigma_G|Government consumption
stderr E_EPS_IG|\sigma_{IG}|Government investment
stderr E_EPS_L|\sigma_L|Labor supply
stderr E_EPS_LOL|\sigma_{OH}|Overhead labor
stderr E_EPS_M|\sigma_i|Monetary policy
stderr E_EPS_RPREME|\sigma_{rp,E}|Exchange-rate risk premium
stderr E_EPS_RPREMK|\sigma_{rp,K}|Investment risk premium
stderr E_EPS_TR|\sigma_{TR}|Transfers
stderr E_EPS_W|\sigma_W|Labor costs
stderr E_EPS_Y|\sigma_A|Technology
stderr E_EPS_PPI|\sigma_{P_I}|Investment-specific technology""",
}


def prior_number(value):
    if value in {"inf", "-inf"}:
        return r"$\infty$" if value == "inf" else r"$-\infty$"
    return f"{float(value):.4f}"



def tex(s):
    if isinstance(s, str) and s.startswith("$") and s.endswith("$"):
        return s
    return str(s).replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")


def write_table(dest, stem, title, spec, headings, rows, sections=None):
    header = " & ".join(headings) + r" \\\midrule"
    lines = [r"{\small\setlength{\tabcolsep}{3pt}\begin{longtable}{" + spec + "}",
             r"\caption{" + title + r"}\label{tab:" + stem + r"}\\\toprule",
             header, r"\endfirsthead", r"\toprule", header, r"\endhead",
             r"\bottomrule\endfoot"]
    for i, row in enumerate(rows):
        if sections and i in sections:
            lines.append(r"\addlinespace\multicolumn{" + str(len(headings)) +
                         r"}{l}{\textit{" + sections[i] + r"}} \\*")
        lines.append(" & ".join(map(tex, row)) + r" \\")
    lines.append(r"\end{longtable}}")
    (dest / (stem + ".tex")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    pd.DataFrame(rows, columns=headings).to_csv(dest / (stem + ".csv"), index=False)


def build_data_appendix(outputs_dir: Path, dest_dir: Path):
    dest_dir.mkdir(parents=True, exist_ok=True)
    calibrations, priors = {}, {}
    for country in COUNTRIES:
        root = outputs_dir / country
        model = (root / "mode/quest3.mod").read_text(encoding="utf-8")
        observed = re.search(r"^varobs ([^;]+);", model, re.M)[1].split()
        expected = [k for k in OBS if country != "SK" or k != "E_INOM"]
        if observed != expected:
            raise ValueError(f"Measurement dictionary does not match {country}")
        cfg = json.loads((root / "run_config.json").read_text(encoding="utf-8"))
        cal = pd.read_csv(root / "tables/calibration.csv", index_col=0)["value"].to_dict()
        block = re.search(r"^estimated_params;\s*(.*?)^end;", model, re.M | re.S)[1]
        values = {}
        for line in block.splitlines():
            if not line.strip() or line.strip().startswith("//"):
                continue
            name, _, dist, mean, sd, lo, hi = [s.strip() for s in line.rstrip(";").split(",")]
            values[name] = (dist.removesuffix("_PDF").title(), mean, sd, lo, hi)
        for name, sd in re.findall(r"^var (\w+);\s*stderr ([\d.eE+-]+);", model, re.M):
            if "stderr " + name not in values:
                cal["SD " + name] = float(sd)
        for name, val in cfg["pandemic_values"].items():
            cal["2020--21 SD " + name] = val
        for name, val in cfg["rate_constants"].items():
            cal["Offset " + name] = val
        calibrations[country], priors[country] = cal, values

    rows = [(f"${symbol}$", label, source, transform)
            for symbol, (label, source, transform) in zip(OBS_SYMBOLS, OBS.values(), strict=True)]
    write_table(dest_dir, "observables", "Quarterly observables and their measurement",
                r"@{}lp{2.8cm}>{\raggedright\arraybackslash}p{2.7cm}>{\raggedright\arraybackslash}p{7.3cm}@{}",
                ["Symbol", "Series", "Source", "Measurement"], rows)
    pd.DataFrame([(k, *v) for k, v in OBS.items()], columns=["Code", "Series", "Source", "Construction"]).to_csv(
        dest_dir / "observables.csv", index=False)

    keys = set().union(*(x.keys() for x in calibrations.values()))
    expected = {k for k in keys if not k.endswith("FLAG") and k != "DDYN"}
    entries = [line.split("|") for line in CALIBRATION]
    if "SIGEXE" in expected:
        entries.append(("SIGEXE", r"\sigma_X", "Export price elasticity"))
    if "RHOPWPX" in expected:
        entries.append(("RHOPWPX", r"\rho^{PWPX}", "Export demand lag"))
    if "SD E_EPS_W" in expected:
        entries.append(("SD E_EPS_W", r"\sigma_W", "Labor cost shock"))
    if "A2E" in expected:
        entries.append(("A2E", r"\gamma_{u,2}", "Quadratic utilization cost"))
    if {k for k, _, _ in entries} != expected:
        raise ValueError("Calibration labels do not match the non-flag inputs")
    rows, raw = [], []
    for k, symbol, label in entries:
        values = [calibrations[c].get(k) for c in COUNTRIES]
        scale = 1e6 if k == "BGADJ1" else 1
        rows.append((f"${symbol}$", label, *[
            f"{v * scale:.4f}" if v is not None else "---" for v in values]))
        raw.append((k, *values))
    section_starts = {"BETAE": "Preferences, markups and trend inflation", "RHOPEW1": "Energy prices and expenditure",
                      "ALPHAE": "Production and labor", "GSN": "Fiscal policy and expenditure shares",
                      "E_EX_R": "Interest rates, trends and persistence", "SD E_EPS_FS": "Shock scales and rate offsets",
                      "RII": "Foreign autoregression"}
    headings = [COL_HEADERS[c] for c in COUNTRIES]
    write_table(dest_dir, "fixed_inputs", "Calibrated parameters and measurement constants",
                r"@{}l>{\raggedright\arraybackslash}p{3.9cm}rrrrrr@{}",
                ["Symbol", "Interpretation", *headings], rows, sections={
                    i: title for i, (k, _, _) in enumerate(entries)
                    if (title := section_starts.get(k))})
    pd.DataFrame(raw, columns=["Model input", *headings]).to_csv(dest_dir / "fixed_inputs.csv", index=False)

    rows = []
    names = sorted(set().union(*(x.keys() for x in priors.values())))
    for k in names:
        shared = {}
        for c in COUNTRIES:
            if k in priors[c]:
                shared.setdefault(priors[c][k], []).append(COL_HEADERS[c])
        for (dist, mean, sd, lo, hi), economies in shared.items():
            rows.append((k, "All" if len(economies) == len(COUNTRIES) else ", ".join(economies),
                         dist, mean, sd, lo, hi))
    # Keep the replication CSV in model-key order and at the original precision.
    raw_priors = pd.DataFrame(rows, columns=["Parameter", "Economies", "Family", "Mean", "SD", "Lower", "Upper"])
    by_key = raw_priors.groupby("Parameter", sort=False)
    printed, sections, seen = [], {}, set()
    for panel, definitions in PRIOR_PANELS.items():
        sections[len(printed)] = panel
        for line in definitions.strip().splitlines():
            key, symbol, description = line.split("|")
            if key in seen:
                raise ValueError(f"Duplicate prior label: {key}")
            seen.add(key)
            for row in by_key.get_group(key).itertuples(index=False):
                printed.append((f"${symbol}$", description, row.Economies, row.Family,
                                *map(prior_number, (row.Mean, row.SD, row.Lower, row.Upper))))
    if seen != set(names):
        raise ValueError(f"Missing prior labels: {set(names) - seen}")
    write_table(dest_dir, "effective_priors", "Prior distributions by parameter and economy",
                r"@{}l>{\raggedright\arraybackslash}p{3.9cm}>{\raggedright\arraybackslash}p{2cm}lrrrr@{}",
                ["Symbol", "Interpretation", "Economies", "Family", "Mean", "SD", "Lower", "Upper"],
                printed, sections)
    raw_priors.to_csv(dest_dir / "effective_priors.csv", index=False)

