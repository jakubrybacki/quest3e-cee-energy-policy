# -*- coding: utf-8 -*-
"""Static specification of the QUEST III model (Ratto, Roeger, in 't Veld 2009).

Everything in this module is taken from the authors' Dynare distribution
(quest1.mod, JRC): observables, priors, calibration, starting values and the
posterior mode they report. Country- or sample-specific numbers are *not*
defined here; they are computed from the data in ``quest3.data_build``.
"""
from collections import OrderedDict

# ---------------------------------------------------------------- observables
OBSERVABLES = [
    "E_LCY", "E_LER", "E_LGY", "E_LIGSN", "E_LISN", "E_LL", "E_GY", "E_LYWR",
    "E_INOM", "E_PHI", "E_LPMP", "E_LPXP", "E_TRW", "E_INOMW", "E_PHIW",
    "E_LYWY", "E_PHIPI",
]

OBSERVABLE_LABELS = {
    "E_LCY": "Consumption to GDP (log, real)",
    "E_LER": "Real exchange rate (log)",
    "E_LGY": "Gov. consumption to GDP (log, real)",
    "E_LIGSN": "Gov. investment share (log, nominal)",
    "E_LISN": "Private investment share (log)",
    "E_LL": "Employment rate (log)",
    "E_GY": "GDP growth per capita (q/q)",
    "E_LYWR": "GDP per capita / real wage (log)",
    "E_INOM": "Nominal interest rate (quarterly)",
    "E_PHI": "GDP deflator inflation (q/q)",
    "E_LPMP": "Relative import price (log)",
    "E_LPXP": "Relative export price (log)",
    "E_TRW": "Transfers over wage bill",
    "E_INOMW": "Foreign interest rate (quarterly)",
    "E_PHIW": "Foreign inflation (q/q)",
    "E_LYWY": "Foreign to domestic GDP (log)",
    "E_PHIPI": "Investment price, relative growth",
}

# --------------------------------------------------------------------- shocks
SHOCK_LABELS = OrderedDict([
    ("E_EPS_C", "Consumption preference"),
    ("E_EPS_ETA", "Price mark-up"),
    ("E_EPS_ETAM", "Import price mark-up"),
    ("E_EPS_ETAX", "Export price mark-up"),
    ("E_EPS_EX", "Trade"),
    ("E_EPS_G", "Government consumption"),
    ("E_EPS_IG", "Government investment"),
    ("E_EPS_INOMW", "Foreign interest rate"),
    ("E_EPS_L", "Labour supply (leisure)"),
    ("E_EPS_LOL", "Overhead labour"),
    ("E_EPS_M", "Monetary policy"),
    ("E_EPS_PPI", "Investment-specific technology"),
    ("E_EPS_PW", "Foreign inflation"),
    ("E_EPS_RPREME", "Exchange-rate risk premium"),
    ("E_EPS_RPREMK", "Investment risk premium"),
    ("E_EPS_TR", "Transfers"),
    ("E_EPS_W", "Labour cost"),
    ("E_EPS_Y", "Technology (TFP)"),
    ("E_EPS_YW", "Foreign demand"),
])

# groups used in shock-decomposition charts
SHOCK_GROUPS = OrderedDict([
    ("Technology", ["E_EPS_Y", "E_EPS_PPI", "E_EPS_LOL"]),
    ("Price mark-up and labour cost", ["E_EPS_ETA", "E_EPS_W"]),
    ("Labour supply", ["E_EPS_L"]),
    ("Private demand", ["E_EPS_C", "E_EPS_RPREMK"]),
    ("Fiscal policy", ["E_EPS_G", "E_EPS_IG", "E_EPS_TR"]),
    ("Monetary policy", ["E_EPS_M"]),
    ("Foreign and trade", ["E_EPS_EX", "E_EPS_ETAM", "E_EPS_ETAX", "E_EPS_RPREME",
                           "E_EPS_INOMW", "E_EPS_PW", "E_EPS_YW"]),
])

VARIABLE_LABELS = {
    "E_GY": "GDP growth", "E_GC": "Consumption growth", "E_GI": "Investment growth",
    "E_GCNLC": "Consumption growth, Ricardian",
    "E_GCLC": "Consumption growth, constrained",
    "E_PHI": "GDP deflator inflation", "E_PHIC": "Consumer price inflation",
    "E_INOM": "Nominal interest rate", "E_R": "Real interest rate",
    "E_LYGAP": "Output gap", "E_GL": "Employment growth", "E_LL": "Employment (log)",
    "E_WRPHI": "Real wage growth", "E_TBYN": "Trade balance to GDP",
    "E_LER": "Real exchange rate (log)", "E_GE": "Nominal depreciation",
    "E_BGYN": "Government debt to GDP", "E_DBGYN": "Change in government debt to GDP",
    "E_UCAP": "Capacity utilisation", "E_GEX": "Export growth", "E_GIM": "Import growth",
    "E_GG": "Government consumption growth", "E_GIG": "Government investment growth",
    "E_GTR": "Transfers growth", "E_LCSN": "Consumption share (log)",
    "E_LISN": "Investment share (log)", "E_Q": "Tobin's Q", "E_ETA": "Inverse price mark-up",
    "E_BWRY": "Net foreign assets to GDP", "E_LPMP": "Relative import price (log)",
    "E_LPXP": "Relative export price (log)", "E_LPCP": "Relative consumer price (log)",
}

# variables reported in the default impulse-response charts
IRF_VARIABLES = ["E_GY", "E_GC", "E_GI", "E_PHI", "E_PHIC", "E_INOM", "E_R", "E_LYGAP",
                 "E_LL", "E_WRPHI", "E_TBYN", "E_LER", "E_BGYN", "E_UCAP", "E_GCNLC",
                 "E_GCLC"]

# ----------------------------------------------------------------- priors
# (name, kind, shape, prior mean, prior std, lower bound, upper bound)
# kind: "stderr" for a shock standard deviation, "param" for a structural parameter.
PRIORS = [
    ("E_EPS_C", "stderr", "GAMMA_PDF", 0.05, 0.03, 0, "inf"),
    ("E_EPS_ETA", "stderr", "GAMMA_PDF", 0.1, 0.06, 0, "inf"),
    ("E_EPS_ETAM", "stderr", "GAMMA_PDF", 0.02, 0.015, 0, "inf"),
    ("E_EPS_ETAX", "stderr", "GAMMA_PDF", 0.1, 0.06, 0, "inf"),
    ("E_EPS_EX", "stderr", "GAMMA_PDF", 0.005, 0.03, 0, "inf"),
    ("E_EPS_G", "stderr", "GAMMA_PDF", 0.05, 0.03, 0, "inf"),
    ("E_EPS_IG", "stderr", "GAMMA_PDF", 0.05, 0.03, 0, "inf"),
    ("E_EPS_L", "stderr", "GAMMA_PDF", 0.05, 0.03, 0, "inf"),
    ("E_EPS_LOL", "stderr", "GAMMA_PDF", 0.005, 0.003, 0, "inf"),
    ("E_EPS_M", "stderr", "GAMMA_PDF", 0.0025, 0.0015, 0, "inf"),
    ("E_EPS_RPREME", "stderr", "GAMMA_PDF", 0.005, 0.003, 0, "inf"),
    ("E_EPS_RPREMK", "stderr", "GAMMA_PDF", 0.005, 0.003, 0, "inf"),
    ("E_EPS_TR", "stderr", "GAMMA_PDF", 0.05, 0.03, 0, "inf"),
    ("E_EPS_W", "stderr", "GAMMA_PDF", 0.05, 0.03, 0, "inf"),
    ("E_EPS_Y", "stderr", "GAMMA_PDF", 0.05, 0.03, 0, "inf"),
    ("A2E", "param", "BETA_PDF", 0.05, 0.024, 0, 0.1),
    ("G1E", "param", "BETA_PDF", 0, 0.6, -1.5, 1.5),
    ("GAMIE", "param", "GAMMA_PDF", 30, 20, 0, "inf"),
    ("GAMI2E", "param", "GAMMA_PDF", 15, 10, 0, "inf"),
    ("GAMLE", "param", "GAMMA_PDF", 30, 20, 0, "inf"),
    ("GAMPE", "param", "GAMMA_PDF", 30, 20, 0, "inf"),
    ("GAMPME", "param", "GAMMA_PDF", 30, 20, 0, "inf"),
    ("GAMPXE", "param", "GAMMA_PDF", 30, 20, 0, "inf"),
    ("GAMWE", "param", "GAMMA_PDF", 30, 20, 0, "inf"),
    ("GSLAG", "param", "BETA_PDF", 0, 0.4, -1, 1),
    ("GVECM", "param", "BETA_PDF", -0.5, 0.2, -1, 0),
    ("HABE", "param", "BETA_PDF", 0.7, 0.1, 0, 1),
    ("HABLE", "param", "BETA_PDF", 0.7, 0.1, 0, 1),
    ("IG1E", "param", "BETA_PDF", 0, 0.6, -1.5, 1.5),
    ("IGSLAG", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("IGVECM", "param", "BETA_PDF", -0.5, 0.2, -1, 0),
    ("ILAGE", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("KAPPAE", "param", "GAMMA_PDF", 1.25, 0.5, 0, "inf"),
    ("RHOCE", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHOETA", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("RHOETAM", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHOETAX", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHOGE", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("RHOIG", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHOLE", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHOL0", "param", "BETA_PDF", 0.95, 0.02, 0, 1),
    ("RHOPCPM", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("RHOPWPX", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("RHORPE", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHORPK", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHOUCAP0", "param", "BETA_PDF", 0.95, 0.02, 0, 1),
    ("RPREME", "param", "BETA_PDF", 0.02, 0.008, 0, 0.04),
    ("RPREMK", "param", "BETA_PDF", 0.02, 0.008, 0, 0.04),
    ("SE", "param", "BETA_PDF", 0.8, 0.08, 0.6, 1),
    ("SFPE", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("SFPME", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("SFPXE", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("SFWE", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
    ("SIGC", "param", "GAMMA_PDF", 2, 1, 0, "inf"),
    ("SIGEXE", "param", "GAMMA_PDF", 1.25, 0.5, 0, "inf"),
    ("SIGIME", "param", "GAMMA_PDF", 1.25, 0.5, 0, "inf"),
    ("SLC", "param", "BETA_PDF", 0.5, 0.1, 0, 1),
    ("TINFE", "param", "BETA_PDF", 2, 0.4, 1, 3),
    ("TR1E", "param", "BETA_PDF", 0, 0.6, -1.5, 1.5),
    ("RHOTR", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("TYE1", "param", "BETA_PDF", 0.3, 0.2, 0, 1.5),
    ("TYE2", "param", "BETA_PDF", 0.3, 0.2, 0, 1.5),
    ("WRLAG", "param", "BETA_PDF", 0.5, 0.2, 0, 1),
]

PARAM_LABELS = {
    "A2E": "Capacity utilisation cost, quadratic", "G1E": "Gov. consumption response to output gap change",
    "GAMIE": "Capital adjustment cost", "GAMI2E": "Investment adjustment cost",
    "GAMLE": "Labour adjustment cost", "GAMPE": "Price adjustment cost",
    "GAMPME": "Import price adjustment cost", "GAMPXE": "Export price adjustment cost",
    "GAMWE": "Wage adjustment cost", "GSLAG": "Gov. consumption smoothing",
    "GVECM": "Gov. consumption error correction", "HABE": "Consumption habit",
    "HABLE": "Leisure habit", "IG1E": "Gov. investment response to output gap change",
    "IGSLAG": "Gov. investment smoothing", "IGVECM": "Gov. investment error correction",
    "ILAGE": "Interest-rate smoothing", "KAPPAE": "Labour supply curvature",
    "RHOCE": "AR consumption preference", "RHOETA": "AR price mark-up",
    "RHOETAM": "AR import price mark-up", "RHOETAX": "AR export price mark-up",
    "RHOGE": "AR gov. consumption shock", "RHOIG": "AR gov. investment shock",
    "RHOLE": "AR labour supply", "RHOL0": "Trend employment smoothing",
    "RHOPCPM": "Import demand lag", "RHOPWPX": "Export demand lag",
    "RHORPE": "AR exchange-rate risk premium", "RHORPK": "AR investment risk premium",
    "RHOUCAP0": "Trend capacity utilisation smoothing", "RPREME": "External risk premium on net foreign assets",
    "RPREMK": "Equity risk premium", "SE": "Home bias (domestic share)",
    "SFPE": "Forward-looking share, prices", "SFPME": "Forward-looking share, import prices",
    "SFPXE": "Forward-looking share, export prices", "SFWE": "Forward-looking share, wages",
    "SIGC": "Risk aversion (consumption)", "SIGEXE": "Export price elasticity",
    "SIGIME": "Import price elasticity", "SLC": "Share of liquidity-constrained households",
    "TINFE": "Taylor rule, inflation", "TR1E": "Transfers response to employment gap",
    "RHOTR": "AR transfers shock", "TYE1": "Taylor rule, output gap level",
    "TYE2": "Taylor rule, output gap change", "WRLAG": "Real wage rigidity",
}

# ----------------------------------------------- starting values (authors')
INIT_ESTIMATED = OrderedDict([
    ("A2E", 0.001), ("G1E", -1.28162312508807), ("GAMI2E", 12.07), ("GAMIE", 14.37),
    ("GAMLE", 26.14), ("GAMPE", 22.77), ("GAMPME", 25), ("GAMPXE", 25), ("GAMWE", 12.07),
    ("GSLAG", 0.82445677707374), ("GVECM", -0.1901), ("HABE", 0.7982), ("HABLE", 0.4678),
    ("IG1E", 0.4501), ("IGSLAG", 0.8549), ("IGVECM", -0.001), ("ILAGE", 0.8795),
    ("KAPPAE", 1.4513), ("RHOCE", 0.38), ("RHOETA", 0), ("RHOETAM", 0.975),
    ("RHOETAX", 0.975), ("RHOGE", 0.85), ("RHOIG", 0.975), ("RHOLE", 0.975),
    ("RHOL0", 0.975), ("RHOPCPM", 0.9), ("RHOPWPX", 0.9), ("RHORPE", 0.99349706705477),
    ("RHORPK", 0.5), ("RHOUCAP0", 0.975), ("RPREMK", -9.8577e-004), ("RPREME", 0.001),
    ("SE", 0.85), ("SFPE", 0.5936), ("SFPME", 0.7), ("SFPXE", 0.4027), ("SFWE", 0.9928),
    ("SIGC", 2), ("SIGEXE", 0.7), ("SIGIME", 0.83), ("SLC", 0.5), ("TINFE", 1.2),
    ("TR1E", -0.60826792863670), ("RHOTR", 0.91), ("TYE1", 0.1),
    ("TYE2", -0.26564690418357), ("WRLAG", 0.5),
])

# -------------------------------------- calibration of the 2009 euro-area model
# Values are strings so that expressions are passed to Dynare unchanged.
# Order matters (later entries may refer to earlier ones).
CALIBRATION_EA2009 = OrderedDict([
    # structural, not estimated
    ("ALPHAX", "0.5"), ("BETAE", "0.996"), ("ALPHAE", "0.52"), ("ALPHAGE", "0.9"),
    ("BGADJ2", "0.004"), ("BGADJ1", "0.001*BGADJ2"), ("BGTAR", "2.4"),
    ("DELTAE", "0.025"), ("DELTAGE", "0.0125"),
    ("DGIM", "0.00738619107021"), ("DGEX", "0.00738619107021"),
    ("DGPM", "-0.00396650612294"), ("DGPX", "-0.00396650612294"),
    ("INFLAGE", "0.98"), ("LOL", "0"), ("RHOEXE", "0.975"), ("RHOLOL", "0.99"),
    ("SSC", "0.2"), ("TAUE", "0.1"), ("THETAE", "1.6"), ("TP", "0.2"), ("TRSN", "0.36"),
    ("TVAT", "0.2"), ("TW0", "0.2"), ("TW1", "0.8"), ("ZETE", "0.4"),
    # steady state
    ("A1E", "0.0267"), ("OMEGE", "0.3"), ("GSN", "0.203"), ("IGSN", "0.025"),
    ("ISN", "0.17"), ("GPCPI0", "0"), ("GP0", "0.005"), ("GPW0", "GP0"),
    ("GPOP0", "0.00113377677398"), ("GY0", "0.003"),
    ("GTFP0", "(ALPHAE+ALPHAGE-1)/ALPHAE*GY0-(2-ALPHAE-ALPHAGE)/ALPHAE*GPCPI0"),
    ("GYW0", "GY0"), ("UCAP0", "1"), ("L0", "0.65"),
    ("E_EX_R", "1/BETAE-1"), ("E_EX_INOMW", "E_EX_R+GP0"), ("E_EX_RW", "E_EX_INOMW-GPW0"),
    ("LYWY0", "0"),
    # VAR(1) of the foreign block, estimated outside the model
    ("RXY", "-0.0001"), ("RII", "0.887131978334279"), ("RIP", "0.147455589872832"),
    ("RIX", "0.120095599681076"), ("RPI", "0.112067224979767"), ("RPP", "0.502758194258928"),
    ("RPX", "0.082535400836409"), ("RXI", "0.073730131176521"), ("RXP", "-0.302655015002645"),
    ("RXX", "0.495000246553550"),
    # AR(4) of investment-specific technology, estimated outside the model
    ("RHOPPI1", "0.24797097628284"), ("RHOPPI2", "0.13739098460472"),
    ("RHOPPI3", "0.10483962746747"), ("RHOPPI4", "0.09282876044442"),
    # switches
    ("DDYN", "1"), ("GFLAG", "1"), ("GLAGFLAG", "1"), ("IGLAGFLAG", "1"), ("IGFLAG", "1"),
    ("TRFLAG", "1"), ("TWFLAG", "1"), ("GEXOFLAG", "1"), ("IGEXOFLAG", "1"),
    ("TREXOFLAG", "1"), ("SLCFLAG", "1"), ("GAMIFLAG", "1"),
])

# standard deviations of shocks that are not estimated jointly with the model
FIXED_SHOCKS_EA2009 = OrderedDict([
    ("E_EPS_INOMW", 0.0023), ("E_EPS_PW", 0.0029), ("E_EPS_YW", 0.0044),
    ("E_EPS_PPI", 0.00312216772065),
])

# authors' estimation settings (1981Q1-2006Q4, training sample from 1978)
ESTIMATION_EA2009 = dict(first_obs=2, presample=11, nobs=116)

# ------------------------------------- reference results reported by the authors
# posterior mode from quest1.log (first estimation call, mode file quest1_mode)
REFERENCE_MODE_EA2009 = {
    "E_EPS_C": 0.0525, "E_EPS_ETA": 0.1151, "E_EPS_ETAM": 0.0182, "E_EPS_ETAX": 0.0273,
    "E_EPS_EX": 0.0044, "E_EPS_G": 0.0047, "E_EPS_IG": 0.0054, "E_EPS_L": 0.0221,
    "E_EPS_LOL": 0.0040, "E_EPS_M": 0.0012, "E_EPS_RPREME": 0.0015, "E_EPS_RPREMK": 0.0049,
    "E_EPS_TR": 0.0022, "E_EPS_W": 0.0394, "E_EPS_Y": 0.0118,
    "A2E": 0.0379, "G1E": -0.0464, "GAMIE": 62.5087, "GAMI2E": 0.6023, "GAMLE": 53.8502,
    "GAMPE": 45.3780, "GAMPME": 1.3199, "GAMPXE": 8.9716, "GAMWE": 0.5959, "GSLAG": -0.4338,
    "GVECM": -0.1551, "HABE": 0.5383, "HABLE": 0.8733, "IG1E": 0.1796, "IGSLAG": 0.4383,
    "IGVECM": -0.1329, "ILAGE": 0.8886, "KAPPAE": 1.6663, "RHOCE": 0.9300, "RHOETA": 0.0770,
    "RHOETAM": 0.9600, "RHOETAX": 0.8844, "RHOGE": 0.2932, "RHOIG": 0.8788, "RHOLE": 0.9842,
    "RHOL0": 0.9362, "RHOPCPM": 0.7010, "RHOPWPX": 0.1900, "RHORPE": 0.9908, "RHORPK": 0.9254,
    "RHOUCAP0": 0.9601, "RPREME": 0.0203, "RPREMK": 0.0242, "SE": 0.8542, "SFPE": 0.8833,
    "SFPME": 0.7203, "SFPXE": 0.9289, "SFWE": 0.8001, "SIGC": 4.3226, "SIGEXE": 2.4779,
    "SIGIME": 1.1495, "SLC": 0.3294, "TINFE": 1.9067, "TR1E": 0.9232, "RHOTR": 0.8589,
    "TYE1": 0.3423, "TYE2": 0.0722, "WRLAG": 0.2272,
}
REFERENCE_LOGPOST_AT_MODE_EA2009 = 7234.4453     # "Initial value of the log posterior"
REFERENCE_LAPLACE_EA2009 = 7032.761421           # log data density, Laplace approximation


def estimated_names():
    """Names of estimated parameters in Dynare's internal order (stderr first)."""
    return [p[0] for p in PRIORS]


def model_spec(name="quest3"):
    """Everything that differs between model variants.

    variant         prefix of the include files in quest3/dynare
    observables     observed variables, in the order of the data file
    priors          estimated parameters (shock standard deviations first)
    calibration     additional calibrated parameters (name -> expression)
    calibrate       function (obs, extra, calibration) -> data-dependent calibration, or None
    init            starting values of estimated parameters not covered by the starting point
    energy_data     True if the data set must contain the energy series
    observable_map  model observable -> column of the energy table
    pandemic        dict(shocks, start, end) for shocks active only in a window, or None
    """
    if name == "quest3":
        return dict(name=name, variant="quest3", observables=list(OBSERVABLES), priors=list(PRIORS),
                    calibration=OrderedDict(), calibrate=None, init={}, fixed_shocks={},
                    energy_data=False, observable_map={}, pandemic=None,
                    shock_groups=SHOCK_GROUPS, irf_variables=list(IRF_VARIABLES))
    if name == "quest3e":
        from . import spec_energy
        return spec_energy.model_spec()
    raise ValueError(f"unknown model variant {name!r}")
