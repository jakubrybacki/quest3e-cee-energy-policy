# -*- coding: utf-8 -*-
"""Generate Dynare Estimation_Setup/{COUNTRY}_{calibration,measurement,shocks}.mod files from Calibrations.xlsx
and generate the main modular Dynare file QUEST3_CEE.mod following the dsge-model-specification standard.
"""
import argparse
import hashlib
import json
import math
import tempfile
import re
import sys
from collections import OrderedDict
from dataclasses import replace
from zipfile import ZIP_DEFLATED, ZipFile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "model" / ".runtime" / "python"))
sys.path.insert(0, str(ROOT / "model"))

from quest3 import spec, spec_energy

ECONOMIES = ["EU28", "PL", "CZ", "HU", "SK", "RO", "EA_2009"]

# Non-parameter entries in Calibrated_Parameters sheet (handled in shocks / measurement files)
SHOCK_AND_MEAS_ROWS = {
    "E_EPS_INOMW", "E_EPS_PW", "E_EPS_YW", "E_EPS_PPI", "E_EPS_PEW",
    "E_EPS_FS_PANDEMIC", "E_EPS_LH_PANDEMIC",
    "RATE_CONST_E_INOM", "RATE_CONST_E_INOMW",
}


def clean_desc(text):
    """Sanitize description string for LaTeX long_name in Dynare (no raw %, &, _, #, $)."""
    s = str(text or "").strip()
    for ch, rep in [("%", " pct"), ("&", " and "), ("_", "-"), ("#", "No."), ("$", "")]:
        s = s.replace(ch, rep)
    s = s.replace("'", "")
    return re.sub(r"\s+", " ", s).strip()


def clean_tex(tex_str, fallback_name):
    """Convert $...$ from quest3_declarations.inc into ${...}$ required by dsge-model-specification."""
    t = str(tex_str or "").strip()
    t = t.strip("$").strip()
    if not t:
        t = fallback_name.replace("_", r"\_")
    return f"${{{t}}}$"


def fmt_num(val):
    if isinstance(val, str):
        try:
            f = float(val)
            return f"{f:.8g}"
        except Exception:
            return val
    if isinstance(val, (int, float)):
        if math.isnan(val):
            return "0"
        return f"{float(val):.8g}"
    return str(val)


def export_all_countries(excel_path: Path = ROOT / "Calibrations.xlsx", output_dir: Path = ROOT / "Estimation_Setup"):
    output_dir.mkdir(parents=True, exist_ok=True)
    df_cal = pd.read_excel(excel_path, sheet_name="Calibrated_Parameters")
    df_est = pd.read_excel(excel_path, sheet_name="Estimated_Parameters")
    estimated_structural = set(df_est.loc[df_est["Kind"] == "param", "Variable"])
    estimated_shocks = set(df_est.loc[df_est["Kind"] == "stderr", "Variable"])

    for country in ECONOMIES:
        est_col = "EA_2009_Mode" if country == "EA_2009" else country

        # 1. {COUNTRY}_calibration.mod (Single file with ALL structural & calibrated parameters)
        cal_lines = [
            f"// =========================================================================",
            f"// Calibrated and starting parameters automatically generated from {excel_path.name}",
            f"// Specification / Country: {country}",
            f"// =========================================================================",
            "",
            "// --- 1. Structural & Steady-State Calibrated Parameters ---",
        ]
        shock_meta = {}
        fixed_structural = set()
        calibrated_shocks = {}
        for _, row in df_cal.iterrows():
            var_name = str(row["Variable"]).strip()
            if not var_name or var_name.startswith(("//", "#")):
                continue
            val = row[country]
            desc = str(row.get("Description", "")).strip()
            src = str(row.get("Source", "")).strip()
            if var_name in SHOCK_AND_MEAS_ROWS:
                shock_meta[var_name] = (val, desc, src)
                continue
            if var_name in estimated_shocks:
                if pd.notna(val) and val != "":
                    calibrated_shocks[var_name] = val
                continue
            if var_name in estimated_structural:
                if pd.isna(val) or val == "":
                    continue
                fixed_structural.add(var_name)
            cal_lines.append(f"{var_name:<14s} = {fmt_num(val)}; // {desc} [{src}]")

        cal_lines.extend([
            "",
            "// --- 2. Behavioral & Estimated Parameters (Posterior Mode / Literature Calibration) ---",
        ])
        est_shocks = []
        for _, row in df_est.iterrows():
            var_name = str(row["Variable"]).strip()
            kind = str(row["Kind"]).strip()
            desc = str(row.get("Description", "")).strip()
            src = str(row.get("Source", "")).strip()
            val = row[est_col]
            if pd.isna(val) or val == "":
                val = row["EU28"]
            if kind == "stderr":
                est_shocks.append((var_name, calibrated_shocks.get(var_name, val), desc, src))
            elif var_name not in fixed_structural:
                cal_lines.append(f"{var_name:<14s} = {fmt_num(val)}; // {desc} [{src}]")

        cal_path = output_dir / f"{country}_calibration.mod"
        cal_path.write_text("\n".join(cal_lines) + "\n", encoding="utf-8")

        # 2. {COUNTRY}_measurement.mod (Single file with measurement equations for observed counterparts)
        rc_inom = fmt_num(shock_meta["RATE_CONST_E_INOM"][0])
        rc_inomw = fmt_num(shock_meta["RATE_CONST_E_INOMW"][0])
        meas_lines = [
            f"// =========================================================================",
            f"// Measurement equations automatically generated from {excel_path.name}",
            f"// Specification / Country: {country}",
            f"// Reference rate constants (applied in data pipeline): RATE_CONST_E_INOM = {rc_inom}, RATE_CONST_E_INOMW = {rc_inomw}",
            f"// =========================================================================",
            "",
            "[name = 'Measurement equation: Real consumption to GDP log ratio']",
            "E_LCY = E_LCSN - E_LPCP;",
            "",
            "[name = 'Measurement equation: Real government consumption to GDP log ratio']",
            "E_LGY = E_LGSN - E_LPDP;",
            "",
            "[name = 'Measurement equation: Log wage share']",
            "E_LWS = E_LL - E_LYWR;",
            "",
            "[name = 'Measurement equation: Observed national-accounts import price deflator (with energy weight WEMO)']",
            "O_LPMP = (1 - WEMO)*E_LPMP + WEMO*E_LPEMP;",
            "",
            "[name = 'Measurement equation: Observed national-accounts export price deflator (with energy weight WEXO)']",
            "O_LPXP = (1 - WEXO)*E_LPXP + WEXO*E_LPEMP;",
            "",
            "[name = 'Measurement equation: Observed HICP energy inflation (with trend drift DGPEN)']",
            "O_PHIEN = E_PHIEN + DGPEN;",
        ]
        meas_path = output_dir / f"{country}_measurement.mod"
        meas_path.write_text("\n".join(meas_lines) + "\n", encoding="utf-8")

        # 3. {COUNTRY}_shocks.mod (Single file with shock standard deviations for this economy)
        shocks_lines = [
            f"// =========================================================================",
            f"// Exogenous shocks block automatically generated from {excel_path.name}",
            f"// Specification / Country: {country}",
            f"// =========================================================================",
            "",
            "shocks;",
            "    // --- Fixed / External Block & Energy Shocks ---",
            f"    var E_EPS_INOMW; stderr {fmt_num(shock_meta['E_EPS_INOMW'][0])}; // {shock_meta['E_EPS_INOMW'][1]}",
            f"    var E_EPS_PW;    stderr {fmt_num(shock_meta['E_EPS_PW'][0])}; // {shock_meta['E_EPS_PW'][1]}",
            f"    var E_EPS_YW;    stderr {fmt_num(shock_meta['E_EPS_YW'][0])}; // {shock_meta['E_EPS_YW'][1]}",
            f"    var E_EPS_PEW;   stderr {fmt_num(shock_meta['E_EPS_PEW'][0])}; // {shock_meta['E_EPS_PEW'][1]}",
            f"    var E_EPS_FS;    stderr 0; // Pandemic forced-saving shock (0 outside window; {fmt_num(shock_meta['E_EPS_FS_PANDEMIC'][0])} in 2020Q1-2021Q4)",
            f"    var E_EPS_LH;    stderr 0; // Pandemic labour-hoarding shock (0 outside window; {fmt_num(shock_meta['E_EPS_LH_PANDEMIC'][0])} in 2020Q1-2021Q4)",
            "    var E_EPS_TRLC;  stderr 0; // Targeted energy voucher shock for LC households (activated only in policy counterfactuals)",
            "",
            "    // --- Structural Shocks (Posterior Mode / Starting Standard Deviations) ---",
        ]
        is_mu = False
        for _, row in df_cal.iterrows():
            var_name = str(row["Variable"]).strip()
            if var_name == "MUFLAG" and float(row[country]) == 1.0:
                is_mu = True
        for s_name, s_val, s_desc, s_src in est_shocks:
            val_out = 0 if (is_mu and s_name == "E_EPS_M") else s_val
            shocks_lines.append(f"    var {s_name:<13s}; stderr {fmt_num(val_out)}; // {s_desc}")
        shocks_lines.append("end;")

        shocks_path = output_dir / f"{country}_shocks.mod"
        shocks_path.write_text("\n".join(shocks_lines) + "\n", encoding="utf-8")

        print(f"Generated 3 modular files for {country}: {cal_path.name}, {meas_path.name}, {shocks_path.name}")


def parse_declarations():
    """Parse quest3e_declarations.inc and enrich all var, varexo, and parameters with ${...}$ and (long_name = '...')."""
    decl_path = ROOT / "model" / "quest3" / "dynare" / "quest3e_declarations.inc"
    text = decl_path.read_text(encoding="utf-8")

    df_cal = pd.read_excel(ROOT / "Calibrations.xlsx", sheet_name="Calibrated_Parameters").set_index("Variable")
    df_est = pd.read_excel(ROOT / "Calibrations.xlsx", sheet_name="Estimated_Parameters").set_index("Variable")

    param_desc_map = {}
    for k, r in df_cal.iterrows():
        param_desc_map[k] = r["Description"]
    for k, r in df_est.iterrows():
        param_desc_map[k] = r["Description"]

    var_desc_map = {
        "E_CLCSN": "Consumption share, constrained households",
        "E_GCL": "Aggregate consumption growth (level)",
        "E_GEXL": "Aggregate export growth (level)",
        "E_GGL": "Aggregate government consumption growth (level)",
        "E_GIL": "Aggregate private investment growth (level)",
        "E_GIML": "Aggregate import growth (level)",
        "E_GK": "Private capital stock growth per capita",
        "E_GKG": "Public capital stock growth per capita",
        "E_GSN": "Government consumption to GDP share",
        "E_GTAX": "Lump-sum tax growth rate",
        "E_GTFP": "Total factor productivity growth rate",
        "E_GTFPUCAP": "Effective productivity growth (TFP and capacity utilisation)",
        "E_GUC": "Marginal utility of consumption growth (Ricardian)",
        "E_GUCAP": "Capacity utilisation growth rate",
        "E_GWRY": "Wage-to-GDP ratio growth rate",
        "E_GYL": "Aggregate real GDP growth (level, including population growth)",
        "E_GYPOT": "Potential GDP per capita growth rate",
        "E_GYW": "Foreign real GDP per capita growth rate",
        "E_LL0": "Trend log employment rate",
        "E_LBGYN": "Log government debt to GDP ratio",
        "E_LCLCSN": "Log consumption share, constrained households",
        "E_LCNLCSN": "Log consumption share, Ricardian households",
        "E_LEXYN": "Log export to GDP share (nominal)",
        "E_LGSN": "Log government consumption to GDP share (nominal)",
        "E_LIMYN": "Log non-energy import to GDP share (nominal)",
        "E_LIK": "Log private investment to capital ratio",
        "E_LIKG": "Log public investment to public capital ratio",
        "E_LOL": "Overhead labour share",
        "E_LTRYN": "Log transfers to GDP share",
        "E_LUCYN": "Log marginal utility of consumption, Ricardian households",
        "E_LUCLCYN": "Log marginal utility of consumption, constrained households",
        "E_LYKPPI": "Log inverse private capital-to-GDP ratio",
        "E_MRY": "Log real money balances to GDP share",
        "E_PHIM": "Non-energy import price inflation (q/q, detrended)",
        "E_PHIML": "Non-energy import price inflation (q/q, including trend drift)",
        "E_PHIX": "Non-energy export price inflation (q/q, detrended)",
        "E_PHIXL": "Non-energy export price inflation (q/q, including trend drift)",
        "E_TAXYN": "Lump-sum tax to GDP share",
        "E_TRTAXYN": "Net transfers (transfers minus lump-sum taxes) to GDP share",
        "E_TRYN": "Government transfers to GDP share",
        "E_TW": "Effective labour income tax rate",
        "E_UCAP0": "Trend capacity utilisation rate",
        "E_VL": "Marginal disutility of labour, Ricardian households",
        "E_VLLC": "Marginal disutility of labour, constrained households",
        "E_WPHI": "Nominal wage inflation (q/q)",
        "E_WS": "Wage bill to GDP share",
        "E_WSW": "After-tax wage bill to GDP share",
        "E_ZEPS_C": "AR(1) shock process: Consumption preference",
        "E_ZEPS_ETA": "AR(1) shock process: Price mark-up",
        "E_ZEPS_ETAM": "AR(1) shock process: Import price mark-up",
        "E_ZEPS_ETAX": "AR(1) shock process: Export price mark-up",
        "E_ZEPS_EX": "AR(1) shock process: Trade / export demand",
        "E_ZEPS_G": "AR(1) shock process: Government consumption",
        "E_ZEPS_IG": "AR(1) shock process: Government investment",
        "E_ZEPS_L": "AR(1) shock process: Labour supply (leisure)",
        "E_ZEPS_M": "Shock process: Monetary policy",
        "E_ZEPS_PPI": "AR(4) shock process: Investment-specific technology",
        "E_ZEPS_RPREME": "AR(1) shock process: Exchange-rate risk premium",
        "E_ZEPS_RPREMK": "AR(1) shock process: Investment risk premium",
        "E_ZEPS_TR": "AR(1) shock process: Government transfers",
        "E_ZEPS_W": "Shock process: Wage mark-up / labour cost",
        "E_ZPHIT": "Perceived inflation target",
        "E_LWS": "Log wage share",
    }
    var_desc_map.update(spec.VARIABLE_LABELS)
    var_desc_map.update(spec.OBSERVABLE_LABELS)

    # Parse raw blocks from quest3e_declarations.inc
    vars_list = []
    varexo_list = []
    params_list = []

    blocks = re.findall(r"(var|varexo|parameters)\s+(.*?);", text, flags=re.DOTALL)
    for btype, body in blocks:
        for line in body.splitlines():
            line_clean = line.strip()
            if not line_clean or line_clean.startswith("//"):
                continue
            # Check for inline comment
            comment = ""
            if "//" in line_clean:
                line_clean, comment = line_clean.split("//", 1)
                line_clean = line_clean.strip()
                comment = comment.strip()
            if not line_clean:
                continue
            # Check if line has LaTeX $...$
            if "$" in line_clean:
                parts = line_clean.split("$", 1)
                vname = parts[0].strip()
                tex = "$" + parts[1].strip()
                if btype == "var":
                    vars_list.append((vname, tex, comment))
                elif btype == "varexo":
                    varexo_list.append((vname, tex, comment))
                else:
                    params_list.append((vname, tex, comment))
            else:
                # Could be space-separated tokens or single token with comment
                tokens = line_clean.split()
                for tok in tokens:
                    if btype == "var":
                        vars_list.append((tok, "", comment if len(tokens) == 1 else ""))
                    elif btype == "varexo":
                        varexo_list.append((tok, "", comment if len(tokens) == 1 else ""))
                    else:
                        params_list.append((tok, "", comment if len(tokens) == 1 else ""))

    out_lines = [
        "// 1. Endogenous Variables (with LaTeX symbols and long_name metadata)",
        "var",
    ]
    for vname, tex, comment in vars_list:
        tex_fmt = clean_tex(tex, vname)
        desc = var_desc_map.get(vname) or comment or f"Endogenous variable {vname}"
        out_lines.append(f"    {vname:<14s} {tex_fmt:<26s} (long_name = '{clean_desc(desc)}')")
    out_lines.extend([";", "", "// 2. Exogenous Shocks (with LaTeX symbols and long_name metadata)", "varexo"])
    for vname, tex, comment in varexo_list:
        tex_fmt = clean_tex(tex, vname)
        desc = spec.SHOCK_LABELS.get(vname) or comment or f"Exogenous shock {vname}"
        out_lines.append(f"    {vname:<14s} {tex_fmt:<26s} (long_name = '{clean_desc(desc)}')")
    out_lines.extend([";", "", "// 3. Observed Variables (with LaTeX symbols and long_name metadata)", "varobs"])
    for vname in spec_energy.OBSERVABLES:
        desc = spec.OBSERVABLE_LABELS.get(vname, f"Observed variable {vname}")
        out_lines.append(f"    {vname}")
    out_lines.extend([";", "", "// 4. Parameters (with LaTeX symbols and long_name metadata)", "parameters"])
    for pname, tex, comment in params_list:
        tex_fmt = clean_tex(tex, pname)
        desc = param_desc_map.get(pname) or spec.PARAM_LABELS.get(pname) or comment or f"Parameter {pname}"
        out_lines.append(f"    {pname:<14s} {tex_fmt:<26s} (long_name = '{clean_desc(desc)}')")
    out_lines.extend([";", ""])
    return "\n".join(out_lines)


def format_model_block():
    """Read quest3e_model.inc, label equations with [name = '...'], and replace measurement equations with @#include MEASUREMENT_EQ_FILE."""
    model_path = ROOT / "model" / "quest3" / "dynare" / "quest3e_model.inc"
    text = model_path.read_text(encoding="utf-8")

    # Remove the trailing measurement equations that are now moved into {COUNTRY}_measurement.mod
    # In quest3e_model.inc, lines 241-245 are E_LCY, E_LGY, E_LWS and lines 307-317 are Observed counterparts
    text = re.sub(r"E_LCY\s*=\s*E_LCSN\s*-\s*E_LPCP;\s*E_LGY\s*=\s*E_LGSN\s*-\s*E_LPDP;\s*E_LWS\s*=\s*E_LL-E_LYWR;", "", text)
    cutoff = text.find("// ============================================================================\n// Observed counterparts")
    if cutoff != -1:
        text = text[:cutoff].rstrip()

    # Add [name = '...'] tags before equations using inline comments where available
    lines = text.splitlines()
    out = ["model;", ""]
    eq_idx = 0
    buf = []
    pending_comment = ""

    for ln in lines[1:]:
        s = ln.strip()
        if not s:
            continue
        if s.startswith("//"):
            if not s.startswith("// =="):
                pending_comment = s.lstrip("/").strip()
            out.append("    " + s)
            continue
        buf.append(ln)
        if ";" in s:
            full_eq = "\n".join(buf)
            eq_idx += 1
            # Extract trailing comment if present
            label = f"Equation {eq_idx}"
            if "//" in full_eq:
                eq_part, c_part = full_eq.rsplit("//", 1)
                c_clean = clean_desc(c_part)
                if c_clean:
                    label = f"Eq {c_clean}"
            elif pending_comment:
                label = clean_desc(pending_comment)
            out.append(f"    [name = '{label}']")
            for b_ln in buf:
                out.append("    " + b_ln.strip())
            out.append("")
            buf = []
            pending_comment = ""

    out.extend([
        "    // --- Include the single measurement equations module for the selected country ---",
        "    @#include MEASUREMENT_EQ_FILE",
        "end;",
        ""
    ])
    return "\n".join(out)


def build_master_mod():
    """Assemble the master modular Dynare file QUEST3_CEE.mod following dsge-model-specification."""
    decl_block = parse_declarations()
    model_block = format_model_block()
    steady_block = (ROOT / "model" / "quest3" / "dynare" / "quest3e_steadystate.inc").read_text(encoding="utf-8")

    master_lines = [
        "// =========================================================================",
        "// QUEST III with Energy Block (QUEST3e) - Multi-Country Modular Dynare File",
        "// Compliant with dsge-model-specification:",
        "//   - Full LaTeX ${...}$ and (long_name = '...') declarations",
        "//   - Single calibration file per country: Estimation_Setup/<COUNTRY>_calibration.mod",
        "//   - Single measurement file per country: Estimation_Setup/<COUNTRY>_measurement.mod",
        "//   - Single shocks file per country:      Estimation_Setup/<COUNTRY>_shocks.mod",
        "//",
        "// Usage in MATLAB / Octave:",
        "//   dynare QUEST3_CEE -DCOUNTRY=\"EU28\"",
        "//   dynare QUEST3_CEE -DCOUNTRY=\"PL\"",
        "//   dynare QUEST3_CEE -DCOUNTRY=\"CZ\"",
        "//   dynare QUEST3_CEE -DCOUNTRY=\"HU\"",
        "//   dynare QUEST3_CEE -DCOUNTRY=\"SK\"",
        "//   dynare QUEST3_CEE -DCOUNTRY=\"RO\"",
        "// =========================================================================",
        "",
        "@#ifndef COUNTRY",
        "    @#define COUNTRY = \"EU28\"",
        "@#endif",
        "",
        "@#define CALIBRATION_FILE    = \"Estimation_Setup/\" + COUNTRY + \"_calibration.mod\"",
        "@#define MEASUREMENT_EQ_FILE = \"Estimation_Setup/\" + COUNTRY + \"_measurement.mod\"",
        "@#define SHOCKS_FILE         = \"Estimation_Setup/\" + COUNTRY + \"_shocks.mod\"",
        "",
        decl_block,
        "// 5. Include EXACTLY ONE calibration file for the selected country",
        "@#include CALIBRATION_FILE",
        "",
        "// 6. Model equations with EXACTLY ONE measurement equations file included inside",
        model_block,
        "// 7. Analytical steady-state block",
        steady_block,
        "",
        "// 8. Include EXACTLY ONE shocks file for the selected country",
        "@#include SHOCKS_FILE",
        "",
        "// 9. Generate LaTeX documentation for PDF compilation",
        "write_latex_original_model;",
        "write_latex_static_model;",
        "write_latex_dynamic_model;",
        "",
        "// 10. Steady state, Blanchard-Kahn check, and stochastic simulation",
        "steady;",
        "check;",
        "stoch_simul(order=1, irf=40, nograph) E_GY E_GC E_GI E_PHI E_PHIC E_PHIEN E_INOM E_R E_LYGAP E_LL E_WRPHI E_TBYN E_LER E_LPEMP E_EMSN E_PROFE;",
        ""
    ]

    master_path = ROOT / "QUEST3_CEE.mod"
    master_path.write_text("\n".join(master_lines), encoding="utf-8")
    print(f"Generated master modular Dynare file: {master_path}")


def build_estimation_bundle(destination, countries, calibration=ROOT / "Calibrations.xlsx",
                            newrat_maxiter=None):
    from quest3 import pipeline
    from quest3.cee_estimation import country_config
    from quest3.country_data import DATA_DIR, load_excel_inputs

    df_cal, df_est, df_cfg = load_excel_inputs(calibration)
    prior_file = ROOT / "model/configs/energy_tighter_priors.json"
    if prior_file.is_file():
        country_priors = dict.fromkeys(countries, json.loads(prior_file.read_text(encoding="utf-8")))
    else:
        reference = ROOT / "Estimation_Setup/cee_estimation.zip"
        with ZipFile(reference) as archive:
            previous = json.loads(archive.read("manifest.json"))["countries"]
            country_priors = {
                country: json.loads(archive.read(previous[country]["config"]))["priors"]
                for country in countries
            }
        print(f"Using stored country priors from {reference}")
    source = Path(pipeline.__file__).parent
    files = {
        Path("quest3") / path.relative_to(source): path.read_bytes()
        for path in sorted([*source.glob("*.py"), *(source / "dynare").glob("*")])
        if path.is_file()
    }
    runtime_hash = hashlib.sha256()
    for path, content in files.items():
        runtime_hash.update(path.as_posix().encode())
        runtime_hash.update(hashlib.sha256(content).digest())

    manifest = {"version": 1, "countries": {}}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="quest-setup-", dir=destination.parent) as temp:
        staging = Path(temp)
        for country in countries:
            name = "EU27" if country == "EU28" else country
            dataset = DATA_DIR / f"{name}.xlsx"
            cfg = country_config(country, dataset, df_cal, df_est, country_priors[country], df_cfg=df_cfg)
            if newrat_maxiter is not None:
                cfg = replace(cfg, newrat_maxiter=newrat_maxiter)
            prepared_path = Path("prepared") / country
            pipeline.prepare_estimation(cfg, staging / prepared_path)

            data_path = Path("data") / dataset.name
            config_path = Path("configs") / f"{country}.json"
            config = replace(cfg, dataset_file=data_path.as_posix()).to_json().encode()
            data = dataset.read_bytes()
            digest = runtime_hash.copy()
            digest.update(hashlib.sha256(config).digest())
            digest.update(hashlib.sha256(data).digest())
            for path in sorted((staging / prepared_path).rglob("*")):
                if path.is_file():
                    relative = path.relative_to(staging)
                    content = path.read_bytes()
                    files[relative] = content
                    digest.update(relative.as_posix().encode())
                    digest.update(hashlib.sha256(content).digest())
            files[data_path] = data
            files[config_path] = config
            manifest["countries"][country] = {
                "config": config_path.as_posix(),
                "prepared": prepared_path.as_posix(),
                "sha256": digest.hexdigest(),
            }

        staged_zip = staging / destination.name
        with ZipFile(staged_zip, "w", compression=ZIP_DEFLATED) as archive:
            for path, content in files.items():
                archive.writestr(path.as_posix(), content)
            archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        staged_zip.replace(destination)
    print(f"Generated estimation bundle: {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--countries", nargs="+", choices=ECONOMIES[:-1], default=ECONOMIES[:-1])
    parser.add_argument("--bundle", type=Path, default=ROOT / "Estimation_Setup/cee_estimation.zip")
    parser.add_argument("--bundle-only", action="store_true", help="Skip the interactive run_CEE.m inputs.")
    parser.add_argument("--calibration", type=Path, default=ROOT / "Calibrations.xlsx")
    parser.add_argument("--newrat-maxiter", type=int)
    args = parser.parse_args()
    if args.newrat_maxiter is not None and args.newrat_maxiter < 1:
        parser.error("--newrat-maxiter must be positive")
    if args.calibration.resolve() != (ROOT / "Calibrations.xlsx").resolve() and not args.bundle_only:
        parser.error("--calibration requires --bundle-only for an alternative workbook")
    build_estimation_bundle(args.bundle.resolve(), args.countries, args.calibration,
                            args.newrat_maxiter)
    if not args.bundle_only:
        export_all_countries()
        build_master_mod()


if __name__ == "__main__":
    main()
