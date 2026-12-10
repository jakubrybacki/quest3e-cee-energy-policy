# -*- coding: utf-8 -*-
"""Rebuild Calibrations.xlsx for the QUEST III / QUEST3e model with EU28 and CEE-5 (PL, CZ, HU, SK, RO) calibrations and literature citations."""
import json
import math
import sys
from collections import OrderedDict
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "model"))

from quest3 import data_build, spec, spec_energy
DATA_FILE = ROOT / "model" / "data" / "EU27.xlsx"
MODE_RUN = ROOT / "model" / "runs" / "eu27_energy_corr_20261018" / "mode" / "export"
BASE_RUN = ROOT / "model" / "runs" / "eu27_baseline_rc_20261018" / "mode" / "export"

_, calibration, fixed_shocks, extra = data_build.load(DATA_FILE)
cal_data = dict(calibration=calibration, fixed_shocks=fixed_shocks)
info_data = extra["info"]
cee_computed = json.loads((ROOT / "cee_computed_calibrations.json").read_text(encoding="utf-8"))

params_mode = pd.read_csv(MODE_RUN / "parameters.csv").set_index("parameter")["value"].to_dict()
est_mode_df = pd.read_csv(MODE_RUN / "estimates.csv")
mode_val = est_mode_df[est_mode_df["statistic"] == "posterior_mode"].set_index("name")["value"].to_dict()
mode_std = est_mode_df[est_mode_df["statistic"] == "posterior_std_at_mode"].set_index("name")["value"].to_dict()

est_base_df = pd.read_csv(BASE_RUN / "estimates.csv")
base_mode_val = est_base_df[est_base_df["statistic"] == "posterior_mode"].set_index("name")["value"].to_dict()

tighter_priors = json.loads((ROOT / "model" / "configs" / "energy_tighter_priors.json").read_text(encoding="utf-8"))

GEOS = ["PL", "CZ", "HU", "SK", "RO"]

# Literature & institutional calibrated parameters for CEE-5
CEE_CALIBRATED_LIT = {
    "PL": dict(BETAE=0.988, DELTAE=0.025, BGTAR=2.00, TVAT=0.20, TP=0.19, TW0=0.15, SSC=0.20, TAUE=0.11, THETAE=1.65, GP0=0.00625),
    "CZ": dict(BETAE=0.991, DELTAE=0.025, BGTAR=1.60, TVAT=0.21, TP=0.20, TW0=0.16, SSC=0.26, TAUE=0.11, THETAE=1.65, GP0=0.00500),
    "HU": dict(BETAE=0.989, DELTAE=0.0275, BGTAR=2.60, TVAT=0.26, TP=0.11, TW0=0.16, SSC=0.22, TAUE=0.12, THETAE=1.60, GP0=0.00750),
    "SK": dict(BETAE=0.988, DELTAE=0.025, BGTAR=2.20, TVAT=0.19, TP=0.21, TW0=0.15, SSC=0.25, TAUE=0.11, THETAE=1.60, GP0=0.00500),
    "RO": dict(BETAE=0.985, DELTAE=0.030, BGTAR=1.80, TVAT=0.18, TP=0.16, TW0=0.14, SSC=0.21, TAUE=0.13, THETAE=1.70, GP0=0.00625),
}

# Literature behavioral / friction parameters for CEE-5 (Sheet 2 overrides over EU28 mode)
CEE_ESTIMATED_LIT = {
    "PL": dict(SLC=0.40, SE=0.62, HABE=0.70, SIGEXE=1.80, SIGIME=1.50, RPREME=0.015, RPREMK=0.025, ALPHAEN=0.30, TINFE=2.20, ILAGE=0.85),
    "CZ": dict(SLC=0.35, SE=0.50, HABE=0.68, SIGEXE=2.00, SIGIME=1.40, RPREME=0.010, RPREMK=0.022, ALPHAEN=0.30, TINFE=2.20, ILAGE=0.85),
    "HU": dict(SLC=0.45, SE=0.48, HABE=0.72, SIGEXE=2.00, SIGIME=1.40, RPREME=0.025, RPREMK=0.030, ALPHAEN=0.28, TINFE=2.00, ILAGE=0.85),
    "SK": dict(SLC=0.40, SE=0.42, HABE=0.70, SIGEXE=2.10, SIGIME=1.30, RPREME=0.005, RPREMK=0.022, ALPHAEN=0.32, TINFE=2.00, ILAGE=0.90),
    "RO": dict(SLC=0.50, SE=0.65, HABE=0.75, SIGEXE=1.60, SIGIME=1.50, RPREME=0.025, RPREMK=0.032, ALPHAEN=0.28, TINFE=2.00, ILAGE=0.82),
}


def compute_steady_state_derived(cal_dict, est_dict):
    """Replicate quest3e_steadystate.inc to compute exact steady-state pinned parameters for a country."""
    betae = float(cal_dict["BETAE"])
    deltae = float(cal_dict["DELTAE"])
    deltage = float(cal_dict["DELTAGE"])
    alphae = float(cal_dict["ALPHAE"])
    alphage = float(cal_dict["ALPHAGE"])
    alphax = float(cal_dict["ALPHAX"])
    taue = float(cal_dict["TAUE"])
    tp = float(cal_dict["TP"])
    tvat = float(cal_dict["TVAT"])
    tw0 = float(cal_dict["TW0"])
    ssc = float(cal_dict["SSC"])
    thetae = float(cal_dict["THETAE"])
    bgtar = float(cal_dict["BGTAR"])
    gsn = float(cal_dict["GSN"])
    igsn = float(cal_dict["IGSN"])
    trsn = float(cal_dict["TRSN"])
    l0 = float(cal_dict["L0"])
    gy0 = float(cal_dict["GY0"])
    gp0 = float(cal_dict["GP0"])
    gpop0 = float(cal_dict["GPOP0"])
    gpcpi0 = float(cal_dict["GPCPI0"])
    ucap0 = float(cal_dict["UCAP0"])
    emsn0 = float(cal_dict["EMSN0"])
    sce = float(cal_dict["SCE"])
    sigen = float(cal_dict["SIGEN"])

    rpremk = float(est_dict["RPREMK"])
    rpreme = float(est_dict["RPREME"])
    alphaen = float(est_dict["ALPHAEN"])
    se = float(est_dict["SE"])
    sigime = float(est_dict["SIGIME"])
    sigexe = float(est_dict["SIGEXE"])
    slc = float(est_dict["SLC"])
    habe = float(est_dict["HABE"])
    hable = float(est_dict["HABLE"])
    sigc = float(est_dict["SIGC"])
    kappae = float(est_dict["KAPPAE"])

    ex_r = 1.0 / betae - 1.0
    ex_inomw = ex_r + gp0
    ex_rw = ex_inomw - gp0
    gtfp0 = (alphae + alphage - 1.0) / alphae * gy0 - (2.0 - alphae - alphage) / alphae * gpcpi0

    deltake = deltae + gpop0
    ik = deltake + gy0 + gpcpi0
    ykn = (ex_r + rpremk + deltae) / (1.0 - tp) / (1.0 - taue) / (1.0 - alphae)
    isn = ik / ykn
    a1e = (1.0 - taue) * (1.0 - alphae) * ykn / ucap0

    tbyn = 0.0
    csn = 1.0 - (igsn + gsn + isn + tbyn)
    ensn0 = emsn0 / alphaen
    ecsn0 = sce * csn
    epsn0 = ensn0 - ecsn0
    sep = epsn0 / (1.0 + epsn0)

    imyn = (1.0 - se) * (1.0 - tbyn - ecsn0)
    exbase = 1.0 - se
    exyn = tbyn + imyn + emsn0
    exscale = exyn / exbase

    ywr = 1.0 / ((1.0 - taue) * alphae / l0)
    ws = l0 / ywr
    taxyn = (ex_inomw - gp0 - gy0 - gpop0) * bgtar + igsn + gsn + trsn * ws - (tw0 + ssc) * ws - tp * (1.0 - ws) - tvat * csn
    clcsn = ((1.0 - tw0 - ssc) * ws + trsn * ws - taxyn) / (1.0 + tvat)
    cnlcsn = (csn - clcsn * slc) / (1.0 - slc)

    ucterm = ((1.0 - slc) * (cnlcsn * (1.0 - habe)) ** (-sigc) + slc * clcsn ** (-sigc)) / (
        (1.0 - slc) * (cnlcsn * (1.0 - habe)) ** (1.0 - sigc) + slc * clcsn ** (1.0 - sigc)
    )
    aaux = (thetae - 1.0) / thetae * (1.0 - tw0 - ssc) / (1.0 + tvat) * ws * ucterm / l0
    omege = aaux / (kappae * (l0 * (1.0 - hable)) ** (kappae - 1.0) + aaux * (l0 * (1.0 - hable)) ** kappae)

    return dict(
        E_EX_R=round(ex_r, 6),
        E_EX_INOMW=round(ex_inomw, 6),
        E_EX_RW=round(ex_rw, 6),
        GTFP0=round(gtfp0, 6),
        ISN=round(isn, 6),
        A1E=round(a1e, 6),
        OMEGE=round(omege, 6),
        SEP=round(sep, 6),
        EXSCALE=round(exscale, 6),
        BGADJ1=round(0.001 * float(cal_dict["BGADJ2"]), 8),
        GPW0=round(gp0, 6),
        GYW0=round(gy0, 6),
    )


# Descriptions, Sources, and Detailed Literature Comments for all calibrated parameters
CALIBRATED_META = OrderedDict([
    # 1. Structural & Steady-State Parameters (Core QUEST III)
    ("ALPHAX", ("Structural & Steady-State", "Weight of domestic/foreign output in export demand",
                "Ratto, Roeger & in 't Veld (2009, Economic Modelling, Table 1)",
                "Standard QUEST III export demand scale exponent (0.5 across Euro Area, EU-27 and CEE country blocks).")),
    ("BETAE", ("Structural & Steady-State", "Household discount factor (quarterly, growth-adjusted)",
               "Ratto et al. (2009); Varga & in 't Veld (2011, Economic Papers 387); Brzoza-Brzezina & Kolasa (2013)",
               "EA/EU28 = 0.996 (1.6% p.a. real rate). Lower in CEE-5 (PL 0.988, CZ 0.991, HU 0.989, SK 0.988, RO 0.985) to reflect higher steady-state real rates and satisfy r > g (BETAE*(1+GY0) < 1) for catching-up economies.")),
    ("ALPHAE", ("Structural & Steady-State", "Labour share parameter in production function",
                "Eurostat namq_10_gdp & namq_10_pe via data_build.py; Varga & in 't Veld (2011)",
                "Computed from national accounts sample mean (1999Q1-2019Q4) as wage_share / (1 - TAUE). Lower in CEE-5 (0.494-0.560 vs 0.638 in EU28) due to higher capital income share and self-employment structure in CEE.")),
    ("ALPHAGE", ("Structural & Steady-State", "Output elasticity of public capital (1 - ALPHAGE = 0.1)",
                 "Ratto, Roeger & in 't Veld (2009, Table 1); Varga & in 't Veld (2009, 2011)",
                 "Standard QUEST III public infrastructure productivity parameter: public capital elasticity of output is 1 - ALPHAGE = 0.10.")),
    ("BGADJ2", ("Structural & Steady-State", "Fiscal rule: lump-sum tax response to public debt gap",
                "Ratto, Roeger & in 't Veld (2009, Table 1)",
                "Standard QUEST III fiscal closure rule parameter ensuring long-run public debt sustainability.")),
    ("BGADJ1", ("Structural & Steady-State", "Fiscal rule: lump-sum tax response to public debt change (0.001*BGADJ2)",
                "Ratto, Roeger & in 't Veld (2009, Table 1)",
                "Derived as 0.001 * BGADJ2 = 4e-06 across all specifications.")),
    ("BGTAR", ("Structural & Steady-State", "Target public debt to quarterly GDP ratio (4 x annual debt/GDP target)",
               "Ratto et al. (2009); Varga & in 't Veld (2011); Roeger, Varga & in 't Veld (2014, Economic Papers 541)",
               "EA/EU28 = 2.4 (60% annual GDP). Country-specific fiscal anchors for CEE-5: PL 2.0 (50% GDP), CZ 1.6 (40% GDP), HU 2.6 (65% GDP), SK 2.2 (55% GDP), RO 1.8 (45% GDP).")),
    ("DELTAE", ("Structural & Steady-State", "Depreciation rate of private capital (quarterly)",
                "Ratto et al. (2009); Varga & in 't Veld (2011); Copaciu, Nalban & Bulete (2015, BNR R.E.M. 2.0)",
                "0.025 (10% p.a.) for EA, EU28, PL, CZ, SK; slightly higher for HU (0.0275 = 11% p.a.) and RO (0.030 = 12% p.a.) reflecting higher equipment/machinery share in aggregate capital stock.")),
    ("DELTAGE", ("Structural & Steady-State", "Depreciation rate of public capital (quarterly)",
                 "Ratto, Roeger & in 't Veld (2009, Table 1); Varga & in 't Veld (2011)",
                 "0.0125 quarterly (5% p.a.) for public infrastructure across all economies.")),
    ("DGIM", ("Structural & Steady-State", "Trend growth drift of import-to-GDP volume ratio",
              "Eurostat namq_10_gdp (P7/B1GQ) via data_build.py (1999Q1-2019Q4)",
              "Computed from quarterly national accounts as average log-linear trend of real imports and exports over GDP. Higher in CEE-5 (0.0070-0.0167 vs 0.0061 in EU28) due to rapid GVC trade integration.")),
    ("DGEX", ("Structural & Steady-State", "Trend growth drift of export-to-GDP volume ratio",
              "Eurostat namq_10_gdp (P6/B1GQ) via data_build.py (1999Q1-2019Q4)",
              "Set equal to DGIM (balanced real trade integration trend on the estimation sample 1999Q1-2019Q4).")),
    ("DGPM", ("Structural & Steady-State", "Trend drift of relative import price deflator",
              "Eurostat namq_10_gdp via data_build.py (1999Q1-2019Q4)",
              "Computed from quarterly national accounts as average log-linear trend of relative import and export deflators over the GDP deflator.")),
    ("DGPX", ("Structural & Steady-State", "Trend drift of relative export price deflator",
              "Eurostat namq_10_gdp via data_build.py (1999Q1-2019Q4)",
              "Set equal to DGPM (balanced terms-of-trade trend drift on the estimation sample 1999Q1-2019Q4).")),
    ("INFLAGE", ("Structural & Steady-State", "Persistence of inflation target / perceived inflation",
                 "Ratto, Roeger & in 't Veld (2009, Table 1)",
                 "Calibrated at 0.98 in QUEST III across all specifications.")),
    ("LOL", ("Structural & Steady-State", "Steady-state overhead labour share",
             "Ratto, Roeger & in 't Veld (2009, Table 1)",
             "Calibrated at 0 in steady state (overhead labour enters via dynamic shock E_EPS_LOL).")),
    ("RHOEXE", ("Structural & Steady-State", "AR(1) persistence of export demand / trade shock",
                "Ratto, Roeger & in 't Veld (2009, Table 1)",
                "Calibrated at 0.975 in QUEST III.")),
    ("RHOLOL", ("Structural & Steady-State", "AR(1) persistence of overhead labour shock",
                "Ratto, Roeger & in 't Veld (2009, Table 1)",
                "Calibrated at 0.99 in QUEST III.")),
    ("SSC", ("Structural & Steady-State", "Employers' social security contribution rate",
             "EC DG TAXUD 'Taxation Trends in the EU' & Roeger, Varga & in 't Veld (2014, Economic Papers 541)",
             "Calibrated to effective employer SSC burdens: high in CZ (0.26) and SK (0.25), moderate in HU (0.22), RO (0.21), PL (0.20) and EU28 (0.20).")),
    ("TAUE", ("Structural & Steady-State", "Steady-state final goods price mark-up parameter",
              "Roeger, Varga & in 't Veld (2008, Economic Papers 351; 2014, Economic Papers 541)",
              "EA/EU28 = 0.10. Slightly higher in CEE-5 (PL 0.11, CZ 0.11, SK 0.11, HU 0.12, RO 0.13) based on DG ECFIN product market regulation (PMR) and sectoral mark-up estimates.")),
    ("THETAE", ("Structural & Steady-State", "Elasticity of substitution between labour varieties (wage mark-up)",
                "Ratto et al. (2009); Varga & in 't Veld (2011); D'Auria et al. (2009, Economic Papers 391)",
                "EA/EU28 = 1.60. Slightly higher in PL (1.65), CZ (1.65) and RO (1.70) reflecting lower collective bargaining coverage and lower union wage mark-ups.")),
    ("TP", ("Structural & Steady-State", "Corporate profit tax rate (CIT / effective corporate tax rate)",
            "EC DG TAXUD 'Taxation Trends in the EU'; Varga & in 't Veld (2011); Barrios et al. (2020, EUROMOD-QUEST)",
            "EA/EU28 = 0.20. Reflects national CIT regimes in CEE-5: PL 0.19, CZ 0.20, HU 0.11 (9% statutory CIT + local business tax), SK 0.21, RO 0.16.")),
    ("TRSN", ("Structural & Steady-State", "Steady-state ratio of government transfers to wage bill",
              "Eurostat gov_10q_ggnfa & gov_10a_main (D62PAY) via data_build.py (1999Q1-2019Q4)",
              "Computed from Eurostat national accounts sample mean of social transfers over total compensation of employees (EU28 0.283, PL 0.300, CZ 0.259, HU 0.282, SK 0.300, RO 0.193).")),
    ("TVAT", ("Structural & Steady-State", "Consumption (VAT / implicit consumption) tax rate",
              "EC DG TAXUD 'Taxation Trends in the EU' (Implicit Tax Rate on Consumption); Varga & in 't Veld (2011)",
              "EA/EU28 = 0.20. Country-specific effective consumption tax rates: PL 0.20, CZ 0.21, HU 0.26 (27% statutory VAT, highest ITR in EU), SK 0.19, RO 0.18.")),
    ("TW0", ("Structural & Steady-State", "Steady-state labour income tax rate (PIT component of tax wedge)",
             "EC DG TAXUD 'Taxation Trends in the EU' (ITR on Labour) & Barrios et al. (2020, JRC EUROMOD-QUEST)",
             "EA/EU28 = 0.20. Lower direct PIT share in CEE-5 (PL 0.15, CZ 0.16, HU 0.16, SK 0.15, RO 0.14) where labour taxation relies more heavily on social security contributions (SSC).")),
    ("TW1", ("Structural & Steady-State", "Cyclical elasticity of labour income tax to output gap",
             "Ratto, Roeger & in 't Veld (2009, Table 1)",
             "Standard QUEST III progressivity / automatic stabilizer parameter for labour income tax (0.8).")),
    ("ZETE", ("Structural & Steady-State", "Interest elasticity of money demand",
              "Ratto, Roeger & in 't Veld (2009, Table 1)",
              "Calibrated at 0.4 in QUEST III (affects only recursive money demand variable E_MRY).")),
    ("A1E", ("Structural & Steady-State", "Capacity utilisation cost, linear term (pinned down in steady state)",
             "Ratto et al. (2009); quest3e_steadystate.inc",
             "Endogenously pinned down in steady state as (1-TAUE)*(1-ALPHAE)*YKN/UCAP0 so that steady-state capacity utilisation equals UCAP0 = 1.")),
    ("OMEGE", ("Structural & Steady-State", "Leisure weight in utility (pinned down in steady state to match L0)",
               "Ratto et al. (2009); quest3e_steadystate.inc",
               "Endogenously pinned down in steady state from household FOC so that steady-state employment matches L0.")),
    ("GSN", ("Structural & Steady-State", "Steady-state government consumption to GDP share",
             "Eurostat namq_10_gdp (P3_S13 / B1GQ) via data_build.py (1999Q1-2019Q4)",
             "Sample mean of nominal government final consumption expenditure to rescaled GDP on 1999Q1-2019Q4 (EU28 0.221, PL 0.197, CZ 0.226, HU 0.235, SK 0.216, RO 0.228).")),
    ("IGSN", ("Structural & Steady-State", "Steady-state government investment to GDP share",
              "Eurostat gov_10q_ggnfa & gov_10a_main (P51G / B1GQ) via data_build.py (1999Q1-2019Q4)",
              "Sample mean of general government GFCF to GDP on 1999Q1-2019Q4. Higher in CEE economies (CZ 0.046, HU 0.041, SK 0.035, PL 0.034 vs EA_2009 0.025) due to EU Cohesion Policy public investment.")),
    ("ISN", ("Structural & Steady-State", "Steady-state private investment to GDP share (pinned down in steady state)",
             "Ratto et al. (2009); quest3e_steadystate.inc",
             "Endogenously pinned down in steady state as IK / YKN from capital accumulation and Tobin's Q equations.")),
    ("GPCPI0", ("Structural & Steady-State", "Steady-state relative investment goods price growth",
                "Ratto et al. (2009); data_build.py",
                "Set to 0 because relative investment price deflator PI/P is detrended on the estimation sample in data_build.py.")),
    ("GP0", ("Structural & Steady-State", "Steady-state quarterly GDP deflator inflation",
             "Central bank official inflation targets (ECB, NBP, CNB, MNB, BNR)",
             "Quarterly inflation target (annual target / 4): EA/EU28/CZ/SK = 0.005 (2.0% p.a.), PL/RO = 0.00625 (2.5% p.a.), HU = 0.0075 (3.0% p.a.).")),
    ("GPW0", ("Structural & Steady-State", "Steady-state quarterly foreign inflation (= GP0)",
              "Ratto, Roeger & in 't Veld (2009); spec.py",
              "Set equal to domestic steady-state inflation GP0 in the balanced growth path.")),
    ("GPOP0", ("Structural & Steady-State", "Trend quarterly population growth rate",
               "Eurostat namq_10_pe (POP_NC) via data_build.py (1995Q1-2026Q1)",
               "OLS log-linear trend of total population POP_NC. Captures demographic decline in HU (-0.00070/q), RO (-0.00165/q) and PL (-0.00020/q) vs slight growth in EU28 (+0.00051/q) and CZ (+0.00046/q).")),
    ("GY0", ("Structural & Steady-State", "Trend quarterly real GDP per capita growth rate",
             "Eurostat namq_10_gdp (B1GQ CLV20_MEUR / POPT) via data_build.py (1999Q1-2019Q4)",
             "OLS log-linear trend of real GDP per capita on 1999Q1-2019Q4. Captures higher convergence growth in CEE-5: PL 0.00959 (3.8% p.a.), SK 0.00938 (3.8% p.a.), RO 0.01057 (4.2% p.a.), CZ 0.00597 (2.4% p.a.), HU 0.00558 (2.2% p.a.) vs EU28 0.00271 (1.1% p.a.).")),
    ("GTFP0", ("Structural & Steady-State", "Trend quarterly TFP growth rate (derived from GY0, ALPHAE, ALPHAGE)",
               "Ratto, Roeger & in 't Veld (2009); spec.py",
               "Derived along balanced growth path as (ALPHAE + ALPHAGE - 1) / ALPHAE * GY0.")),
    ("GYW0", ("Structural & Steady-State", "Trend quarterly foreign real GDP per capita growth rate (= GY0)",
              "Ratto, Roeger & in 't Veld (2009); spec.py",
              "Set equal to GY0 (relative foreign output LYWY is detrended in data_build.py).")),
    ("UCAP0", ("Structural & Steady-State", "Steady-state capacity utilisation rate",
               "Ratto, Roeger & in 't Veld (2009, Table 1)",
               "Normalized to 1 in steady state across all models.")),
    ("L0", ("Structural & Steady-State", "Steady-state employment rate (employment / total population)",
            "Eurostat namq_10_pe (EMP_DC / POP_NC) via data_build.py (1999Q1-2019Q4)",
            "Sample mean of total domestic employment to total population on 1999Q1-2019Q4 (EU28 0.448, PL 0.400, CZ 0.485, HU 0.418, SK 0.404, RO 0.442; note EA_2009 used working-age population = 0.65).")),
    ("E_EX_R", ("Structural & Steady-State", "Steady-state quarterly real interest rate (1/BETAE - 1)",
                "Ratto, Roeger & in 't Veld (2009); spec.py",
                "Derived from discount factor BETAE as 1/BETAE - 1.")),
    ("E_EX_INOMW", ("Structural & Steady-State", "Steady-state quarterly foreign nominal interest rate (E_EX_R + GP0)",
                    "Ratto, Roeger & in 't Veld (2009); spec.py",
                    "Derived from Fisher equation in steady state: E_EX_R + GP0.")),
    ("E_EX_RW", ("Structural & Steady-State", "Steady-state quarterly foreign real interest rate (E_EX_INOMW - GPW0)",
                 "Ratto, Roeger & in 't Veld (2009); spec.py",
                 "Derived as E_EX_INOMW - GPW0 = E_EX_R.")),
    ("LYWY0", ("Structural & Steady-State", "Steady-state log foreign to domestic GDP ratio",
               "Ratto, Roeger & in 't Veld (2009); data_build.py",
               "Normalized to 0 because log(YW/Y) is demeaned on the estimation sample in data_build.py.")),

    # 2. Foreign Block VAR(1) & Investment-Specific Technology AR(4)
    ("RXY", ("Foreign VAR(1) & IST AR(4)", "Foreign output gap error-correction feedback from log(YW/Y)",
             "Ratto, Roeger & in 't Veld (2009); data_build.py",
             "Fixed at -0.0001 following Ratto et al. (2009).")),
    ("RII", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign interest rate on lagged foreign interest rate",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block [E_INOMW, E_PHIW, GYW] in deviations from country steady state.")),
    ("RIP", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign interest rate on lagged foreign inflation",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RIX", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign interest rate on lagged foreign GDP growth",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RPI", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign inflation on lagged foreign interest rate",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RPP", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign inflation on lagged foreign inflation",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RPX", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign inflation on lagged foreign GDP growth",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RXI", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign GDP growth on lagged foreign interest rate",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RXP", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign GDP growth on lagged foreign inflation",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RXX", ("Foreign VAR(1) & IST AR(4)", "Foreign VAR(1): foreign GDP growth on lagged foreign GDP growth",
             "Eurostat/OECD/BIS trade-weighted partner data via data_build.py (1999Q1-2019Q4)",
             "OLS VAR(1) coefficient estimated on trade-weighted external block (1999Q1-2019Q4).")),
    ("RHOPPI1", ("Foreign VAR(1) & IST AR(4)", "AR(4) of relative investment price growth (E_PHIPI), lag 1",
                 "Eurostat namq_10_gdp (P51G deflator / B1GQ deflator) via data_build.py (1999Q1-2019Q4)",
                 "Country-specific OLS AR(4) coefficient on relative investment price change E_PHIPI = dlog(P/PI).")),
    ("RHOPPI2", ("Foreign VAR(1) & IST AR(4)", "AR(4) of relative investment price growth (E_PHIPI), lag 2",
                 "Eurostat namq_10_gdp (P51G deflator / B1GQ deflator) via data_build.py (1999Q1-2019Q4)",
                 "Country-specific OLS AR(4) coefficient on relative investment price change E_PHIPI.")),
    ("RHOPPI3", ("Foreign VAR(1) & IST AR(4)", "AR(4) of relative investment price growth (E_PHIPI), lag 3",
                 "Eurostat namq_10_gdp (P51G deflator / B1GQ deflator) via data_build.py (1999Q1-2019Q4)",
                 "Country-specific OLS AR(4) coefficient on relative investment price change E_PHIPI.")),
    ("RHOPPI4", ("Foreign VAR(1) & IST AR(4)", "AR(4) of relative investment price growth (E_PHIPI), lag 4",
                 "Eurostat namq_10_gdp (P51G deflator / B1GQ deflator) via data_build.py (1999Q1-2019Q4)",
                 "Country-specific OLS AR(4) coefficient on relative investment price change E_PHIPI.")),

    # 3. Model Switches
    ("DDYN", ("Model Switches", "Dynamic debt / fiscal feedback switch (1 = active)",
              "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("GFLAG", ("Model Switches", "Government consumption rule switch (1 = active)",
               "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("GLAGFLAG", ("Model Switches", "Government consumption lag switch (1 = active)",
                  "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("IGLAGFLAG", ("Model Switches", "Government investment lag switch (1 = active)",
                   "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("IGFLAG", ("Model Switches", "Government investment rule switch (1 = active)",
                "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("TRFLAG", ("Model Switches", "Transfers rule switch (1 = active)",
                "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("TWFLAG", ("Model Switches", "Labour tax rule switch (1 = active)",
                "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("GEXOFLAG", ("Model Switches", "Government consumption shock switch (1 = active)",
                  "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("IGEXOFLAG", ("Model Switches", "Government investment shock switch (1 = active)",
                   "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("TREXOFLAG", ("Model Switches", "Transfers shock switch (1 = active)",
                   "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("SLCFLAG", ("Model Switches", "Liquidity-constrained households switch (1 = active)",
                 "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),
    ("GAMIFLAG", ("Model Switches", "Capital adjustment cost switch (1 = active)",
                  "Ratto, Roeger & in 't Veld (2009)", "Model switch (1 = active).")),

    # 4. Energy Block & Pandemic Calibrated Parameters (quest3e)
    ("SIGEN", ("Energy Block (quest3e)", "Elasticity of substitution between energy and non-energy (households & firms)",
               "Pataracchia, Pfeiffer, Ratto & Teresinski (2025, European Economy DP 233); Varga, Roeger & in 't Veld (2022, E-QUEST)",
               "Posterior mode of Pataracchia et al. (2025, DP 233) = 0.08, capturing strong short-run complementarity of energy in consumption and production.")),
    ("SFPEN", ("Energy Block (quest3e)", "Forward-looking share in retail energy price Phillips curve (1 = no indexation)",
               "Pataracchia et al. (2025, DP 233); spec_energy.py",
               "Set to 1.0 (purely forward-looking retail energy price Phillips curve; 0.98 in Pataracchia et al. 2025).")),
    ("RHOPEW1", ("Energy Block (quest3e)", "First AR root of world real energy price (fixed)",
                 "Pataracchia et al. (2025, DP 233); spec_energy.py",
                 "First autoregressive root of world real energy price fixed at 0.95 as in Pataracchia et al. (2025).")),
    ("RHOPEW2", ("Energy Block (quest3e)", "Second AR root of world real energy price (OLS on u_t = z_t - 0.95*z_{t-1})",
                 "Eurostat ext_st_eu27_2020sitc (IVU) & national deflators via data_build.py (2002Q1-2019Q4)",
                 "Estimated by OLS on quasi-differenced real border energy price z_t = LPEMP_t - LER_t on 2002Q1-2019Q4 (~0.278-0.296).")),
    ("EMSN0", ("Energy Block (quest3e)", "Steady-state net energy import bill to GDP share (SITC 3 imports minus exports / GDP)",
               "Eurostat Comext SITC 3 (ext_st_eu27_2020sitc / bop_its6_det) & Varga, Roeger & in 't Veld (2022, E-QUEST)",
               "Net mineral fuels (SITC 3) import bill over GDP: EU28 2.36%, PL 2.80%, CZ 3.10%, HU 4.20%, SK 4.80% (high hydrocarbon import dependence), RO 1.80% (significant domestic gas & oil production).")),
    ("SCE", ("Energy Block (quest3e)", "Steady-state share of energy in household consumption (national accounts + HICP weights)",
             "Eurostat nama_10_co3_p3 (CP045/TOTAL) & prc_hicp_inw (NRG/CP045) via data_build.py (1999-2019)",
             "Computed directly from Eurostat national accounts COICOP 04.5 scaled by HICP energy weights to include motor fuels: EU28 0.0715, PL 0.1073, CZ 0.1048, HU 0.1010, SK 0.1170, RO 0.0575.")),
    ("WEMO", ("Energy Block (quest3e)", "Weight of energy products in the national-accounts import deflator",
              "Eurostat Comext SITC 3 / National Accounts imports (P7) & Pataracchia et al. (2025, DP 233)",
              "Share of SITC 3 mineral fuels in total goods & services imports: EU28 0.1073, PL 0.1100, CZ 0.0950, HU 0.1150, SK 0.1200, RO 0.0850.")),
    ("WEXO", ("Energy Block (quest3e)", "Weight of energy products in the national-accounts export deflator",
              "Eurostat Comext SITC 3 / National Accounts exports (P6) & Pataracchia et al. (2025, DP 233)",
              "Share of SITC 3 mineral fuels in total goods & services exports: EU28 0.0444, PL 0.0350, CZ 0.0250, HU 0.0300, SK 0.0350, RO 0.0400.")),
    ("DGPEN", ("Energy Block (quest3e)", "Quarterly drift of retail energy price not explained by border energy price",
               "Eurostat prc_hicp_minr (NRG) & namq_10_gdp via data_build.py (2002Q1-2019Q4)",
               "Computed from country regression of dlog(PE/P) on current and 4 lags of dlog(PEM/P); captures domestic energy excise taxes, carbon levies and network tariff trends.")),
    ("SEP", ("Energy Block (quest3e)", "Firms' energy cost share in gross output (pinned down in steady state)",
             "Pataracchia et al. (2025, DP 233); quest3e_steadystate.inc",
             "Endogenously pinned down in steady state as EPSN0 / (1 + EPSN0), where firms' energy use EPSN0 = EMSN0/ALPHAEN - SCE*CSN > 0.")),
    ("EXSCALE", ("Energy Block (quest3e)", "Export demand scale factor (pinned down in steady state to balance trade)",
                 "quest3e_steadystate.inc",
                 "Endogenously pinned down in steady state as EXYN / EXBASE so that net trade balance including energy imports equals TBYN = 0.")),
    ("CORRFLAG", ("Energy Block (quest3e)", "Model corrections switch (1 = debt interest, exporter margin & hours corrections on)",
                  "spec_energy.py (2026-10-18); ESTIMATION.md",
                  "1 = enables corrections to public debt interest timing, exporter profit margin in GDP/tax base, and hours worked in utility; 0 in EA_2009 nesting.")),
    ("MUFLAG", ("Monetary Policy", "Monetary union closure switch (1 = exogenous EA rate & effective FX, 0 = domestic Taylor rule & UIP)",
                "spec_energy.py; Euro area closure for Slovakia from 2009Q1",
                "1 for Slovakia (Euro area member from 2009Q1: domestic Taylor rule & UIP replaced by exogenous ECB rate + risk premium and exogenous effective FX); 0 for all other economies.")),
])

FIXED_META = OrderedDict([
    ("E_EPS_INOMW", ("Fixed Shocks (stderr)", "Foreign interest rate shock standard deviation (from VAR(1) residuals)",
                     "Eurostat/OECD/BIS via data_build.py (1999Q1-2019Q4)",
                     "Residual standard deviation of the foreign interest rate equation in the external VAR(1).")),
    ("E_EPS_PW", ("Fixed Shocks (stderr)", "Foreign inflation shock standard deviation (from VAR(1) residuals)",
                  "Eurostat/OECD/BIS via data_build.py (1999Q1-2019Q4)",
                  "Residual standard deviation of the foreign inflation equation in the external VAR(1).")),
    ("E_EPS_YW", ("Fixed Shocks (stderr)", "Foreign demand shock standard deviation (from VAR(1) residuals)",
                  "Eurostat/OECD/BIS via data_build.py (1999Q1-2019Q4)",
                  "Residual standard deviation of the foreign output growth equation in the external VAR(1).")),
    ("E_EPS_PPI", ("Fixed Shocks (stderr)", "Investment-specific technology shock s.d. (AR(4) residual s.d. on E_PHIPI)",
                   "Eurostat namq_10_gdp via data_build.py (1999Q1-2019Q4)",
                   "Residual standard deviation of AR(4) process on relative investment price growth E_PHIPI (fixed in baseline quest3, estimated in quest3e).")),
    ("E_EPS_PEW", ("Fixed Shocks (stderr)", "World real energy price shock standard deviation (AR(2) innovation s.d.)",
                   "Eurostat ext_st_eu27_2020sitc (IVU) via data_build.py (2002Q1-2019Q4)",
                   "Residual standard deviation of the world real energy price AR(2) process (~0.0929-0.0935 quarterly).")),
    ("E_EPS_FS_PANDEMIC", ("Pandemic Shocks (2020Q1-2021Q4)", "Forced-saving shock s.d. active inside pandemic window (0 outside)",
                           "Pataracchia et al. (2025, DP 233, Table E.2); Cardani et al. (2022, EER)",
                           "Calibrated at 0.03 inside the pandemic window 2020Q1-2021Q4 (0 outside) following Pataracchia et al. (2025).")),
    ("E_EPS_LH_PANDEMIC", ("Pandemic Shocks (2020Q1-2021Q4)", "Labour-hoarding shock s.d. active inside pandemic window (RMS of E_ZLH)",
                           "Eurostat namq_10_a10_e (THS_HW / THS_PER) via data_build.py (2020Q1-2021Q4)",
                           "Computed from Eurostat quarterly hours worked per employed person as RMS of hours wedge E_ZLH during 2020Q1-2021Q4 (EU28 0.0498, PL 0.0171, CZ 0.0411, HU 0.0301, SK 0.1017, RO 0.0407).")),
    ("RATE_CONST_E_INOM", ("Measurement Equations", "Constant subtracted from domestic short rate E_INOM (rate_constant=True)",
                           "Eurostat irt_st_q & namq_10_gdp via data_build.py (1999Q1-2019Q4)",
                           "Measurement constant mean(E_INOM - E_PHI) - (1/BETAE - 1) aligning sample mean real interest rate with steady-state real rate 1/BETAE - 1.")),
    ("RATE_CONST_E_INOMW", ("Measurement Equations", "Constant subtracted from foreign short rate E_INOMW (rate_constant=True)",
                            "Eurostat/OECD/BIS via data_build.py (1999Q1-2019Q4)",
                            "Measurement constant mean(E_INOMW - E_PHIW) - (1/BETAE - 1) aligning foreign sample mean real interest rate with steady-state real rate.")),
])

# Literature comments for Sheet 2 (Estimated_Parameters)
ESTIMATED_COMMENTS = {
    "SLC": (
        "Varga & in 't Veld (2009, Economic Papers 371; 2011, Economic Papers 387); Roeger, Varga & in 't Veld (2014)",
        "Higher share of liquidity-constrained (hand-to-mouth) households in CEE due to shallower credit markets: CZ 0.35, PL 0.40, SK 0.40, HU 0.45, RO 0.50 (vs EA_2009 0.329)."
    ),
    "SE": (
        "Varga & in 't Veld (2011); Eurostat namq_10_gdp & FIGARO import shares; Kolasa (2009); Franta et al. (2014)",
        "Home bias (1 - non-energy import openness) is substantially lower in small open CEE economies integrated into European GVCs: SK 0.42, HU 0.48, CZ 0.50, PL 0.62, RO 0.65 (vs EU28 aggregate 0.829)."
    ),
    "HABE": (
        "Brzoza-Brzezina & Kolasa (2013, JMCB); Franta et al. (2014, CNB g3+); Copaciu et al. (2015, BNR R.E.M. 2.0); energy_tighter_priors.json",
        "External/internal consumption habit persistence estimated in CEE DSGE models ranges between 0.68 and 0.75 (CZ 0.68, PL/SK 0.70, HU 0.72, RO 0.75 vs EU28 mode 0.608)."
    ),
    "SIGEXE": (
        "Varga & in 't Veld (2011); Bielecki et al. (2021, NBP); Ambriško et al. (2015, CNB)",
        "Export price elasticity: higher in manufacturing/automotive-intensive V4 economies (CZ 2.00, HU 2.00, SK 2.10, PL 1.80) and 1.60 in RO (vs EU28 mode 1.570)."
    ),
    "SIGIME": (
        "Galí, López-Salido & Vallés (2007) SOE-CEE; Kolasa (2009); Copaciu et al. (2015)",
        "Armington elasticity between domestic and imported goods: lower in CEE-5 (1.30-1.50 vs EU28 mode 3.114) due to high share of complementary imported intermediate inputs in production."
    ),
    "RPREME": (
        "Brzoza-Brzezina, Kolasa & Makarski (2013); Szilágyi et al. (2013, MNB MPM); Copaciu et al. (2015)",
        "UIP external risk-premium sensitivity to NFA position: higher for floating CEE currencies with higher risk spreads (HU 0.025, RO 0.025, PL 0.015, CZ 0.010) and low for Eurozone member SK (0.005)."
    ),
    "RPREMK": (
        "Varga & in 't Veld (2011); Roeger, Varga & in 't Veld (2014)",
        "Quarterly equity/capital risk premium: PL 0.025, CZ 0.022, HU 0.030, SK 0.022, RO 0.032 (reflecting corporate financing spreads)."
    ),
    "ALPHAEN": (
        "Pataracchia, Pfeiffer, Ratto & Teresinski (2025, DP 233); spec_energy.py check_calibration",
        "Commodity cost share in energy (long-run pass-through): PL 0.30, CZ 0.30, HU 0.28, SK 0.32, RO 0.28 (all strictly below upper bound EMSN0/(SCE*CSN) ensuring positive firm energy demand EPSN0 > 0)."
    ),
    "TINFE": (
        "Kolasa (2009); Franta et al. (2014); Szilágyi et al. (2013); Copaciu et al. (2015)",
        "Taylor rule inflation response: PL 2.20, CZ 2.20, HU 2.00, SK 2.00, RO 2.00 (EU28 mode 2.545)."
    ),
    "ILAGE": (
        "Kolasa (2009); Franta et al. (2014); Szilágyi et al. (2013); Copaciu et al. (2015)",
        "Taylor rule interest-rate smoothing: PL 0.85, CZ 0.85, HU 0.85, SK 0.90 (EA monetary policy), RO 0.82 (EU28 mode 0.961)."
    ),
    "WRLAG": (
        "Pataracchia et al. (2025, DP 233); configs/energy_tighter_priors.json",
        "Real wage sluggishness / rigidity parameter (tighter prior N(0.5, 0.1), EU28 posterior mode 0.628)."
    ),
    "GAMWE": (
        "Pataracchia et al. (2025, DP 233); configs/energy_tighter_priors.json",
        "Nominal wage adjustment cost parameter (tighter prior Gamma(2.0, 1.5), EU28 posterior mode 2.408)."
    ),
    "GAMPEN": (
        "Pataracchia, Pfeiffer, Ratto & Teresinski (2025, DP 233); spec_energy.py",
        "Retail energy price adjustment cost governing pass-through speed from border energy price to household HICP energy (EU28 posterior mode 0.411)."
    ),
    "RHOETAEN": (
        "Pataracchia, Pfeiffer, Ratto & Teresinski (2025, DP 233); spec_energy.py",
        "AR(1) persistence of retail energy mark-up shock (EU28 posterior mode 0.909)."
    ),
    "RHOPC": (
        "Pataracchia, Pfeiffer, Ratto & Teresinski (2025, DP 233); spec_energy.py",
        "AR(1) persistence of non-energy consumption price wedge shock (EU28 posterior mode 0.994)."
    ),
}


def to_num_or_str(val):
    if val == "" or val is None:
        return ""
    if isinstance(val, (int, float)):
        if math.isnan(val) or math.isinf(val):
            return str(val)
        return float(val) if not float(val).is_integer() else int(val)
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return str(val)
        return f if not f.is_integer() else int(f)
    except Exception:
        return str(val)


def build_excel():
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Calibrated_Parameters"

    headers1 = [
        "Variable", "Category", "Description",
        "EA_2009", "EU28", "PL", "CZ", "HU", "SK", "RO",
        "Source", "Literature_Comment"
    ]
    ws1.append(headers1)

    # 1. Build EU28 calibrated dictionary
    eu28_cal = OrderedDict(cal_data["calibration"])
    eu28_cal.update(spec_energy.CALIBRATION)
    et = info_data["energy_targets"]
    eu28_cal.update({
        "EMSN0": round(et["EMYN0_NET"], 6),
        "SCE": round(et["SCE_NA"], 6),
        "WEMO": round(et["WPME"], 6),
        "WEXO": round(et["WPXE"], 6),
        "DGPEN": round(et["DGPEN"], 6),
        "RHOPEW2": round(et["RHOPEW2"], 6),
        "A1E": round(params_mode["A1E"], 6),
        "OMEGE": round(params_mode["OMEGE"], 6),
        "ISN": round(params_mode["ISN"], 6),
        "GTFP0": round(params_mode["GTFP0"], 6),
        "E_EX_R": round(params_mode["E_EX_R"], 6),
        "E_EX_INOMW": round(params_mode["E_EX_INOMW"], 6),
        "E_EX_RW": round(params_mode["E_EX_RW"], 6),
        "BGADJ1": round(params_mode["BGADJ1"], 8),
        "GPW0": round(params_mode["GPW0"], 6),
        "GYW0": round(params_mode["GYW0"], 6),
        "SEP": round(params_mode["SEP"], 6),
        "EXSCALE": round(params_mode["EXSCALE"], 6),
    })

    # 2. Build EA_2009 calibrated dictionary
    ea2009_cal = OrderedDict(spec.CALIBRATION_EA2009)
    ea2009_cal.update(spec_energy.CALIBRATION)
    ea2009_cal.update(spec_energy.NESTING_CALIBRATION)

    # 3. Build PL, CZ, HU, SK, RO calibrated and estimated dictionaries
    cee_cal_full = {}
    cee_est_full = {}
    for g in GEOS:
        c_dict = OrderedDict(cee_computed[g]["cal"])
        c_dict.update(spec_energy.CALIBRATION)
        # Apply literature calibrated parameters
        for k, v in CEE_CALIBRATED_LIT[g].items():
            c_dict[k] = v
        c_dict["MUFLAG"] = 1 if g == "SK" else 0
        # Apply computed energy block parameters
        c_dict["SCE"] = cee_computed[g]["sce"]
        c_dict["DGPEN"] = cee_computed[g]["dgpen"]
        c_dict["RHOPEW2"] = cee_computed[g]["rhopew2"]
        c_dict["EMSN0"] = cee_computed[g]["emsn0"]
        c_dict["WEMO"] = cee_computed[g]["wemo"]
        c_dict["WEXO"] = cee_computed[g]["wexo"]

        # Estimated / behavioral parameters for country g (EU28 mode + CEE literature overrides)
        e_dict = dict(mode_val)
        e_dict.update(CEE_ESTIMATED_LIT[g])
        if "alphaen_sut" in cee_computed[g]:
            e_dict["ALPHAEN"] = cee_computed[g]["alphaen_sut"]
        cee_est_full[g] = e_dict

        # Compute exact steady-state derived parameters (ISN, A1E, OMEGE, SEP, EXSCALE, GTFP0, E_EX_R, etc.)
        ss_derived = compute_steady_state_derived(c_dict, e_dict)
        c_dict.update(ss_derived)
        cee_cal_full[g] = c_dict

    for var_name, (cat, desc, src, comment) in CALIBRATED_META.items():
        val_ea = to_num_or_str(ea2009_cal.get(var_name, ""))
        val_eu = to_num_or_str(eu28_cal.get(var_name, ""))
        row = [
            var_name, cat, desc,
            val_ea, val_eu,
            *[to_num_or_str(cee_cal_full[g].get(var_name, "")) for g in GEOS],
            src, comment
        ]
        ws1.append(row)

    # Fixed Shocks & Rate Constants in Sheet 1
    ea_fixed = {
        "E_EPS_INOMW": 0.0023,
        "E_EPS_PW": 0.0029,
        "E_EPS_YW": 0.0044,
        "E_EPS_PPI": 0.00312217,
        "E_EPS_PEW": 0.0,
        "E_EPS_FS_PANDEMIC": 0.0,
        "E_EPS_LH_PANDEMIC": 0.0,
        "RATE_CONST_E_INOM": 0.0,
        "RATE_CONST_E_INOMW": 0.0,
    }
    eu_fixed = {
        "E_EPS_INOMW": cal_data["fixed_shocks"]["E_EPS_INOMW"],
        "E_EPS_PW": cal_data["fixed_shocks"]["E_EPS_PW"],
        "E_EPS_YW": cal_data["fixed_shocks"]["E_EPS_YW"],
        "E_EPS_PPI": cal_data["fixed_shocks"]["E_EPS_PPI"],
        "E_EPS_PEW": round(et["SD_PEW"], 6),
        "E_EPS_FS_PANDEMIC": 0.03,
        "E_EPS_LH_PANDEMIC": 0.0498,
        "RATE_CONST_E_INOM": info_data["rate_constants"]["E_INOM"],
        "RATE_CONST_E_INOMW": info_data["rate_constants"]["E_INOMW"],
    }
    cee_fixed_full = {}
    for g in GEOS:
        cee_fixed_full[g] = {
            "E_EPS_INOMW": cee_computed[g]["fixed"]["E_EPS_INOMW"],
            "E_EPS_PW": cee_computed[g]["fixed"]["E_EPS_PW"],
            "E_EPS_YW": cee_computed[g]["fixed"]["E_EPS_YW"],
            "E_EPS_PPI": cee_computed[g]["fixed"]["E_EPS_PPI"],
            "E_EPS_PEW": cee_computed[g]["sd_pew"],
            "E_EPS_FS_PANDEMIC": 0.03,
            "E_EPS_LH_PANDEMIC": cee_computed[g]["sd_lh"],
            "RATE_CONST_E_INOM": cee_computed[g]["rate_constants"]["E_INOM"],
            "RATE_CONST_E_INOMW": cee_computed[g]["rate_constants"]["E_INOMW"],
        }

    for var_name, (cat, desc, src, comment) in FIXED_META.items():
        ws1.append([
            var_name, cat, desc,
            ea_fixed[var_name], eu_fixed[var_name],
            *[cee_fixed_full[g][var_name] for g in GEOS],
            src, comment
        ])

    # Sheet 2: Estimated_Parameters
    ws2 = wb.create_sheet(title="Estimated_Parameters")
    headers2 = [
        "Variable", "Kind", "Description",
        "Prior_Shape", "Prior_Mean", "Prior_Std", "Prior_LB", "Prior_UB",
        "EA_2009_Mode", "EU28_Baseline_Mode", "EU28", "EU28_Mode_Std",
        "PL", "CZ", "HU", "SK", "RO",
        "Source", "Literature_Comment"
    ]
    ws2.append(headers2)

    all_priors = spec_energy.PRIORS
    for name, kind, shape, p_mean, p_std, lb, ub in all_priors:
        if name in tighter_priors:
            p_mean, p_std = tighter_priors[name][0], tighter_priors[name][1]
        if kind == "stderr":
            desc = f"Shock std. dev.: {spec.SHOCK_LABELS.get(name, name)}"
        else:
            desc = spec.PARAM_LABELS.get(name, name)

        ea_m = spec.REFERENCE_MODE_EA2009.get(name, "")
        base_m = base_mode_val.get(name, "")
        eu_m = mode_val.get(name, "")
        eu_sd = mode_std.get(name, "")

        if name in ESTIMATED_COMMENTS:
            src, comment = ESTIMATED_COMMENTS[name]
        else:
            src = "Ratto, Roeger & in 't Veld (2009); eu27_energy_corr_20261018 posterior mode"
            if kind == "stderr":
                comment = "Posterior mode from EU28 estimation (eu27_energy_corr_20261018); serves as starting value for country Bayesian estimation."
            else:
                comment = "Posterior mode from EU28 estimation (eu27_energy_corr_20261018); prior distribution follows Ratto et al. (2009)."

        ws2.append([
            name, kind, desc,
            shape, to_num_or_str(p_mean), to_num_or_str(p_std), to_num_or_str(lb), to_num_or_str(ub),
            to_num_or_str(ea_m),
            to_num_or_str(base_m),
            to_num_or_str(eu_m),
            to_num_or_str(eu_sd),
            *[to_num_or_str(cee_est_full[g].get(name, eu_m)) for g in GEOS],
            src, comment
        ])

    # Sheet 3: Country_Config
    ws3 = wb.create_sheet(title="Country_Config")
    headers3 = [
        "Economy_Col", "Eurostat_Geo", "Rate_Geo", "Foreign_Rate_Geo", "Currency", "CLV_Unit",
        "Data_Start", "Est_Start", "Est_End", "GP0_Quarterly", "BETAE", "Rate_Constant",
        "ALPHAEN_Prior_Mean", "Source", "Literature_Comment"
    ]
    ws3.append(headers3)
    country_configs = [
        ("EU28", "EU27_2020", "EA", "WEIGHTED", "EUR", "CLV20_MEUR", "1995Q1", "1999Q1", "2019Q4", 0.005, 0.996, True,
         0.250, "data_build.py / EU27_2020_1999Q1_2019Q4_bcfdbc",
         "Baseline EU-27 aggregate used in Chapter 4 (ECB 2% inflation target, BETAE=0.996, rate_constant=True)."),
        ("PL", "PL", "PL", "EA", "PLN", "CLV20_MNAC", "1995Q1", "1999Q1", "2019Q4", 0.00625, 0.988, True,
         cee_computed["PL"]["alphaen_sut"], "Eurostat (PL) + SUT naio_10_cp16 + NBP inflation target + Brzoza-Brzezina & Kolasa (2013)",
         "Poland: NBP inflation target 2.5% p.a., WIBOR 3M, EA foreign rate, SUT-anchored ALPHAEN prior (std=0.04)."),
        ("CZ", "CZ", "CZ", "EA", "CZK", "CLV20_MNAC", "1995Q1", "1999Q1", "2019Q4", 0.005, 0.991, True,
         cee_computed["CZ"]["alphaen_sut"], "Eurostat (CZ) + SUT naio_10_cp16 + CNB inflation target + Franta et al. (2014)",
         "Czechia: CNB inflation target 2.0% p.a., PRIBOR 3M, EA foreign rate, SUT-anchored ALPHAEN prior (std=0.04)."),
        ("HU", "HU", "HU", "EA", "HUF", "CLV20_MNAC", "1995Q1", "1999Q1", "2019Q4", 0.0075, 0.989, True,
         cee_computed["HU"]["alphaen_sut"], "Eurostat (HU) + SUT naio_10_cp16 + MNB inflation target + Szilágyi et al. (2013)",
         "Hungary: MNB inflation target 3.0% p.a., BUBOR 3M, EA foreign rate, SUT-anchored ALPHAEN prior (std=0.04)."),
        ("SK", "SK", "EA", "EA", "EUR", "CLV20_MNAC", "2007Q1", "2009Q1", "2019Q4", 0.005, 0.988, True,
         cee_computed["SK"]["alphaen_sut"], "Eurostat (SK) + SUT naio_10_cp16 + ECB inflation target + Varga & in 't Veld (2011)",
         "Slovakia: Euro area member from 2009Q1 (MUFLAG=1, exogenous ECB rate, effective FX, SUT-anchored ALPHAEN prior std=0.04)."),
        ("RO", "RO", "RO", "EA", "RON", "CLV20_MNAC", "2003Q1", "2005Q1", "2019Q4", 0.00625, 0.985, True,
         cee_computed["RO"]["alphaen_sut"], "Eurostat (RO) + SUT naio_10_cp16 + BNR inflation target + Copaciu et al. (2015)",
         "Romania: BNR inflation targeting from 2005Q1 (2003Q1-2004Q4 presample), ROBOR 3M, EA foreign rate, SUT-anchored ALPHAEN prior (std=0.04)."),
    ]
    for cfg_row in country_configs:
        ws3.append(list(cfg_row))

    # Sheet 4: Foreign_Weights (2010-2019 bilateral trade weights across unified 14-partner pool)
    ws4 = wb.create_sheet(title="Foreign_Weights")
    headers4 = ["Partner", "Partner_Name", "Region", "Currency", "EU28", "PL", "CZ", "HU", "SK", "RO", "Source"]
    ws4.append(headers4)
    partner_meta = [
        ("EA20", "Euro Area (20 members)", "Euro Area", "EUR"),
        ("PL", "Poland", "Rest of EU", "PLN"),
        ("CZ", "Czechia", "Rest of EU", "CZK"),
        ("HU", "Hungary", "Rest of EU", "HUF"),
        ("RO", "Romania", "Rest of EU", "RON"),
        ("SE", "Sweden", "Rest of EU", "SEK"),
        ("DK", "Denmark", "Rest of EU", "DKK"),
        ("US", "United States", "Extra-EU", "USD"),
        ("UK", "United Kingdom", "Extra-EU", "GBP"),
        ("CH", "Switzerland", "Extra-EU", "CHF"),
        ("JP", "Japan", "Extra-EU", "JPY"),
        ("KR", "South Korea", "Extra-EU", "KRW"),
        ("CA", "Canada", "Extra-EU", "CAD"),
        ("NO", "Norway", "Extra-EU", "NOK"),
    ]
    eu_w = info_data.get("weights", {})
    for code, pname, region, cur in partner_meta:
        row = [
            code, pname, region, cur,
            round(float(eu_w.get(code, 0.0)), 6),
            *[round(float(cee_computed[g].get("foreign_weights", {}).get(code, 0.0)), 6) for g in GEOS],
            "Eurostat ext_lt_maineu (EU28) & Comext ds-045409 (CEE-5), 2010-2019 bilateral trade (exports + imports)",
        ]
        ws4.append(row)

    # Formatting all sheets
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    var_font = Font(name="Consolas", size=10, bold=True)
    reg_font = Font(name="Calibri", size=10)
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    for ws in (ws1, ws2, ws3, ws4):
        ws.freeze_panes = "D2" if ws in (ws1, ws2) else "C2"
        for col_idx in range(1, ws.max_column + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for row_idx in range(2, ws.max_row + 1):
            for col_idx in range(1, ws.max_column + 1):
                c = ws.cell(row=row_idx, column=col_idx)
                c.border = thin_border
                c.font = var_font if col_idx == 1 else reg_font
                if isinstance(c.value, float):
                    c.number_format = "0.000000" if abs(c.value) < 10 else "0.0000"

        for col_idx in range(1, ws.max_column + 1):
            col_letter = get_column_letter(col_idx)
            max_len = max(
                len(str(ws.cell(row=r, column=col_idx).value or ""))
                for r in range(1, min(ws.max_row + 1, 100))
            )
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 60)

    out_path = ROOT / "Calibrations_candidate.xlsx"
    wb.save(out_path)
    print(f"Successfully updated {out_path}")


if __name__ == "__main__":
    build_excel()
