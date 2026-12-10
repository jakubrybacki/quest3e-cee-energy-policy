# -*- coding: utf-8 -*-
"""Specification of the variant "quest3e": QUEST III with an energy block and pandemic shocks.

- One energy good, consumed by households and used by firms: the demand structure of
  Pataracchia, Pfeiffer, Ratto and Teresinski (2025), European Economy Discussion Paper 233,
  where oil and gas form one energy composite with a single elasticity of substitution in
  production and in consumption.
- Energy retailers combine the imported commodity and domestic gross output in fixed
  proportions. Firms buy energy at the retailers' marginal cost, households at a sticky retail
  price (in Discussion Paper 233 all users pay one price). The import price is the real
  exchange rate times an exogenous world real energy price.
- The steady-state energy import bill is net of energy exports to non-EU countries.
- Investment goods are priced like gross output.
- The observed import and export deflators contain energy products (weights from trade data).
- Forced-saving and labour-hoarding shocks are active only in a pandemic window, as in
  Cardani et al. (2022) and Discussion Paper 233.
- Energy price support measures are not modelled.
"""
from collections import OrderedDict

import numpy as np

from . import spec

# ---------------------------------------------------------------- observables
OBSERVABLES = [
    "E_LCY", "E_LER", "E_LGY", "E_LIGSN", "E_LISN", "E_LL", "E_GY", "E_LYWR",
    "E_INOM", "E_PHI", "O_LPMP", "O_LPXP", "E_TRW", "E_INOMW", "E_PHIW", "E_LYWY", "E_PHIPI",
    "O_PHIEN", "E_LPEMP", "E_PHIC", "E_ZLH",
]
# the 17 observables of the original model under their names in this variant
BASELINE_OBSERVABLES = OBSERVABLES[:17]

# model observable -> (table, column): "base" = the 17 baseline series, "energy" = energy.csv.
# Observables not listed here are columns of the base table under their own name.
OBSERVABLE_MAP = OrderedDict([
    ("O_LPMP", ("base", "E_LPMP")),       # import deflator of the national accounts (contains energy)
    ("O_LPXP", ("base", "E_LPXP")),       # export deflator of the national accounts (contains energy)
    ("O_PHIEN", ("energy", "PHIE")),      # quarterly inflation of HICP energy
    ("E_LPEMP", ("energy", "LPEMP")),     # energy import unit value over the GDP deflator, centred
    ("E_PHIC", ("energy", "PHICD")),      # inflation of the private consumption deflator
    ("E_ZLH", ("energy", "ZLH")),         # hours per employed person below their trend
])

# Pandemic window and the standard deviations of the two shocks inside it (zero outside).
# Forced saving: 0.03 is the posterior mode of Discussion Paper 233 (Table E.2); labour hoarding
# is set from the data (root mean square of the hours wedge in the window).
PANDEMIC = dict(start="2020Q1", end="2021Q4", shocks=OrderedDict([("E_EPS_FS", 0.03), ("E_EPS_LH", None)]),
                window_only=["E_ZLH"])
# quarters left out of the likelihood in the estimation steps (the smoother uses all data)
LIKELIHOOD_SKIP = ("2020Q1", "2020Q4")

# --------------------------------------------------------------------- priors
NEW_SHOCK_PRIORS = [
    ("E_EPS_ETAEN", "stderr", "GAMMA_PDF", 0.02, 0.015, 0, "inf"),      # prior of the import mark-up shock
    ("E_EPS_PC", "stderr", "GAMMA_PDF", 0.0025, 0.0015, 0, "inf"),
    # investment-price shock: fixed outside the model in the original; estimated here because the
    # observed relative price of investment now also moves with the gross-output price (equation 50)
    ("E_EPS_PPI", "stderr", "GAMMA_PDF", 0.0025, 0.0015, 0, "inf"),
]
NEW_PARAM_PRIORS = [
    # commodity cost share of energy = long-run pass-through of the border price. The upper bound
    # keeps firms' energy use positive: ALPHAEN < EMSN0/(SCE*CSN), which is 0.56 at the starting values
    # and 0.52 at the upper bound of the prior of RPREMK on EU-27 data (see check_calibration).
    ("ALPHAEN", "param", "BETA_PDF", 0.30, 0.10, 0.05, 0.50),
    ("GAMPEN", "param", "GAMMA_PDF", 4, 3, 0, "inf"),       # retail energy price adjustment cost
    ("RHOETAEN", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
    ("RHOPC", "param", "BETA_PDF", 0.85, 0.075, 0, 1),
]
# Dynare orders the estimated parameters with all shock standard deviations first
PRIORS = ([p for p in spec.PRIORS if p[1] == "stderr"] + NEW_SHOCK_PRIORS
          + [p for p in spec.PRIORS if p[1] == "param"] + NEW_PARAM_PRIORS)
INIT = {"ALPHAEN": 0.30, "GAMPEN": 1.5, "RHOETAEN": 0.85, "RHOPC": 0.95,
        "E_EPS_ETAEN": 0.02, "E_EPS_PC": 0.002, "E_EPS_PPI": 0.0025}

# ---------------------------------------------------------------- calibration
CALIBRATION = OrderedDict([
    ("SIGEN", "0.08"),         # elasticity of substitution, both nests: posterior mode of Pataracchia et al. (2026)
    ("SFPEN", "1"),            # no indexation of retail energy prices to past inflation (0.98 in Pataracchia et al. 2026)
    ("RHOPEW1", "0.95"),       # first root of the world energy price, fixed as in Pataracchia et al. (2026)
    ("SEP", "0"), ("EXSCALE", "1"),   # reset in the steady state
    ("CORRFLAG", "1"),         # corrections of the original code (debt interest, margin of exporters, hours worked); 0 = original
    ("MUFLAG", "0"),           # 1 = monetary union (exogenous EA rate, effective FX), 0 = domestic Taylor rule & UIP
])

# Parameters and observables excluded from estimation when MUFLAG = 1 (currency-union member)
MU_EXCLUDED_PRIORS = ("ILAGE", "TINFE", "TYE1", "TYE2", "E_EPS_M")
MU_EXCLUDED_OBSERVABLES = ("E_INOM",)


def calibrate(obs, extra, cal):
    """Data-dependent calibration of the energy block.

    Returns dict(calibration, fixed_shocks, pandemic_values).
    """
    t = extra["info"]["energy_targets"]
    zlh = obs["E_ZLH"].dropna()
    lh = float(np.sqrt(np.mean(zlh.to_numpy() ** 2))) if len(zlh) else 0.05
    pandemic = {k: (round(lh, 4) if v is None else v) for k, v in PANDEMIC["shocks"].items()}
    calibration = OrderedDict([
        ("EMSN0", repr(round(t["EMYN0_NET"], 6))),    # mean energy import bill over GDP, net of energy exports
        ("SCE", repr(round(t["SCE_NA"], 6))),         # share of energy in household consumption (national accounts)
        ("WEMO", repr(round(t["WPME"], 6))),          # weight of energy in the import deflator
        ("WEXO", repr(round(t["WPXE"], 6))),          # weight of energy in the export deflator
        ("DGPEN", repr(round(t["DGPEN"], 6))),        # drift of the retail energy price not explained by the border price
        ("RHOPEW2", repr(round(t["RHOPEW2"], 6))),    # second root of the world energy price (OLS)
    ])
    fixed = {"E_EPS_PEW": round(t["SD_PEW"], 6), "E_EPS_TRLC": 0}
    fixed.update({k: 0 for k in pandemic})            # zero outside the window; values inside come from the block
    return dict(calibration=calibration, fixed_shocks=fixed, pandemic_values=pandemic)


def check_calibration(cal, priors=None, extra=None):
    """Firms' energy use is energy sales minus households' part and must stay positive over the whole
    support of the priors: ALPHAEN < EMSN0/(SCE*CSN). CSN is the consumption share of the model's steady
    state, 1-GSN-IGSN-ISN, and the investment share ISN falls with the risk premium RPREMK, so the
    bound is evaluated at the upper bound of the prior of RPREMK."""
    num = lambda k: float(cal[k])
    if not 0 <= num("WEXO") < 1 or not 0 <= num("WEMO") < 1:
        raise ValueError("WEMO and WEXO are weights between 0 and 1")
    if num("SCE") > 0 and num("EMSN0") <= 0:
        raise ValueError(f"EMSN0 must be positive when SCE > 0 (firms' energy use would be negative), got {cal['EMSN0']}")
    if num("SIGEN") == 1 or num("SIGEN") < 0:
        raise ValueError(f"SIGEN must be non-negative and different from 1 (the CES price indices divide by 1-SIGEN), got {cal['SIGEN']}")
    bounds = {p[0]: p[6] for p in priors or []}
    upper = bounds.get("ALPHAEN")
    if upper is not None and num("EMSN0") > 0 and num("SCE") > 0:
        rp = float(bounds.get("RPREMK", "inf"))
        ykn = (1 / num("BETAE") - 1 + rp + num("DELTAE")) / (1 - num("TP")) / (1 - num("TAUE")) / (1 - num("ALPHAE"))
        csn = 1 - num("IGSN") - num("GSN") - (num("DELTAE") + num("GPOP0") + num("GY0") + num("GPCPI0")) / ykn
        amax = num("EMSN0") / (num("SCE") * csn)
        if float(upper) >= amax:
            raise ValueError(f"The prior of ALPHAEN reaches {upper}, but firms' energy use is positive only for "
                             f"ALPHAEN < {amax:.3f} at EMSN0 = {cal['EMSN0']}; lower the upper bound of the prior")


# switches the energy block and the pandemic shocks off: reproduces the original model exactly
NESTING_CALIBRATION = OrderedDict([
    ("EMSN0", "0"), ("SCE", "0"), ("WEMO", "0"), ("WEXO", "0"), ("DGPEN", "0"), ("RHOPEW2", "0.3"),
    ("ALPHAEN", "0.3"), ("GAMPEN", "4"), ("RHOETAEN", "0.85"), ("RHOPC", "0.85"), ("CORRFLAG", "0"),
])

# --------------------------------------------------------------------- labels
spec.SHOCK_LABELS.update(OrderedDict([
    ("E_EPS_PEW", "World energy price"), ("E_EPS_ETAEN", "Retail energy mark-up"),
    ("E_EPS_PC", "Consumer-price wedge"), ("E_EPS_FS", "Forced saving"), ("E_EPS_LH", "Labour hoarding"),
    ("E_EPS_TRLC", "Targeted energy voucher (LC households)"),
]))
spec.VARIABLE_LABELS.update({
    "E_PHIEN": "Retail energy inflation", "E_LPEP": "Retail energy price, relative (log)",
    "E_LMCEN": "Energy price paid by firms, relative (log)",
    "E_LPEMP": "Energy import price, relative (log)", "E_EMSN": "Energy imports to GDP",
    "E_PROFE": "Energy retail margin to GDP", "E_ZPEW": "World real energy price (log)",
    "E_ZTRLC": "Targeted energy voucher per LC household (share of GDP)",
})
spec.OBSERVABLE_LABELS.update({
    "O_LPMP": spec.OBSERVABLE_LABELS["E_LPMP"], "O_LPXP": spec.OBSERVABLE_LABELS["E_LPXP"],
    "O_PHIEN": "HICP energy inflation (q/q)", "E_LPEMP": "Energy import price, relative (log)",
    "E_PHIC": "Consumption deflator inflation (q/q)", "E_ZLH": "Hours per employed person, shortfall (log)",
})
spec.PARAM_LABELS.update({
    "ALPHAEN": "Commodity cost share in energy (pass-through)",
    "GAMPEN": "Retail energy price adjustment cost",
    "RHOETAEN": "AR retail energy mark-up", "RHOPC": "AR consumer-price wedge",
})

SHOCK_GROUPS = OrderedDict([
    ("Energy", ["E_EPS_PEW", "E_EPS_ETAEN"]),
    ("Pandemic", ["E_EPS_FS", "E_EPS_LH"]),
    ("Foreign and trade", ["E_EPS_EX", "E_EPS_ETAM", "E_EPS_ETAX", "E_EPS_RPREME",
                           "E_EPS_INOMW", "E_EPS_PW", "E_EPS_YW"]),
    ("Private demand", ["E_EPS_C", "E_EPS_RPREMK"]),
    ("Fiscal policy", ["E_EPS_G", "E_EPS_IG", "E_EPS_TR"]),
    ("Monetary policy", ["E_EPS_M"]),
    ("Domestic supply", ["E_EPS_Y", "E_EPS_PPI", "E_EPS_LOL", "E_EPS_ETA", "E_EPS_W", "E_EPS_L"]),
    ("Consumer-price wedge", ["E_EPS_PC"]),
])

IRF_VARIABLES = ["E_GY", "E_GC", "E_GI", "E_PHI", "E_PHIC", "E_PHIEN", "E_INOM", "E_R",
                 "E_LYGAP", "E_LL", "E_WRPHI", "E_TBYN", "E_LER", "E_LPEMP", "E_EMSN", "E_PROFE"]
MAIN_SHOCKS = ["E_EPS_PEW", "E_EPS_ETAEN", "E_EPS_PC", "E_EPS_M", "E_EPS_G", "E_EPS_Y",
               "E_EPS_ETA", "E_EPS_ETAM", "E_EPS_C", "E_EPS_RPREMK", "E_EPS_W", "E_EPS_YW"]
VD_VARIABLES = ["E_GY", "E_GC", "E_GI", "E_PHI", "E_PHIC", "E_PHIEN", "E_INOM", "E_LYGAP",
                "E_GL", "E_WRPHI", "E_TBYN", "E_LER"]


def model_spec():
    return dict(name="quest3e", variant="quest3e", observables=list(OBSERVABLES), priors=list(PRIORS),
                calibration=CALIBRATION.copy(), calibrate=calibrate, init=dict(INIT), fixed_shocks={},
                check_calibration=check_calibration,
                energy_data=True, observable_map=OBSERVABLE_MAP, pandemic=PANDEMIC,
                likelihood_skip=LIKELIHOOD_SKIP, shock_groups=SHOCK_GROUPS,
                irf_variables=list(IRF_VARIABLES), main_shocks=list(MAIN_SHOCKS),
                vd_variables=list(VD_VARIABLES))
