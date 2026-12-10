import argparse
import re
import shutil
import subprocess
import tempfile
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUTS_DIR = ROOT / "outputs"
OUTPUT_FIG_DIR = OUTPUTS_DIR / "paper_figures"

def build_and_run_policy_sim():
    # Read base mod file from outputs/PL/check/quest3.mod
    mod_text = (OUTPUTS_DIR / "PL" / "check" / "quest3.mod").read_text(encoding="utf-8")
    params_df = pd.read_csv(OUTPUTS_DIR / "PL" / "smooth" / "export" / "parameters.csv").set_index("parameter")
    est_df = pd.read_csv(OUTPUTS_DIR / "PL" / "tables" / "estimates.csv").set_index("name")
    cz_est_df = pd.read_csv(OUTPUTS_DIR / "CZ" / "tables" / "estimates.csv").set_index("name")
    gampen_pl = float(est_df.loc["GAMPEN", "mode"])
    se_pl = float(est_df.loc["GAMPEN", "std_at_mode"])
    gampen_cz = float(cz_est_df.loc["GAMPEN", "mode"])
    sigma = float(params_df.loc["SIGEN", "value"])
    sensitivity_regimes = [
        (f"Gamma_{gamma}", gamma, 0, sigma) for gamma in (2, 5, 10)
    ]
    for label, elasticity in (("Half", sigma / 2), ("Double", sigma * 2)):
        sensitivity_regimes.extend([
            (f"Sigma_{label}_A", 25, 0, elasticity),
            (f"Sigma_{label}_B", gampen_pl, 0, elasticity),
            (f"Sigma_{label}_C", gampen_cz, 0, elasticity),
            (f"Sigma_{label}_D", gampen_cz, 1, elasticity),
        ])
    extra_rows = "\n".join(
        f"    '{name}', {gamma:.12g}, {voucher}, {elasticity:.12g};"
        for name, gamma, voucher, elasticity in sensitivity_regimes
    )

    # Replace parameter assignments with PL posterior mode values
    for pname, row in params_df.iterrows():
        val = row["value"]
        if pd.notna(val):
            pattern = rf"^({re.escape(pname)}\s*=\s*)([^;]+)(;)"
            mod_text = re.sub(pattern, rf"\g<1>{val:.12g}\g<3>", mod_text, flags=re.MULTILINE)

    # Replace shock stderrs with PL posterior mode values
    for sname, row in est_df.iterrows():
        if sname.startswith("E_EPS_"):
            val = row["mode"]
            pattern = rf"(var\s+{re.escape(sname)}\s*;\s*stderr\s+)([^;]+)(;)"
            mod_text = re.sub(pattern, rf"\g<1>{val:.12g}\g<3>", mod_text)

    # Activate unit targeted-voucher shock E_EPS_TRLC (0 in estimation, 0.01 = 1% of GDP per LC household here)
    mod_text = re.sub(r"(var\s+E_EPS_TRLC\s*;\s*stderr\s+)([^;]+)(;)", r"\g<1>0.01\g<3>", mod_text)

    # Remove the quest3_export call at the end and replace with custom multi-regime simulation
    mod_text = re.sub(r"// flat-file export for Python.*", "", mod_text, flags=re.DOTALL)

    sim_block = f"""
// ============================================================================
// Policy counterfactuals and parameter sensitivity
// Shock: +0.20 log-point world real energy price innovation
// ============================================================================
verbatim;
idx_pew = find(strcmp(cellstr(M_.exo_names), 'E_EPS_PEW'));
pew_sd = sqrt(M_.Sigma_e(idx_pew, idx_pew));
shock_scale = 0.20 / pew_sd;

vars_to_track = {{'E_LPEP', 'E_LMCEN', 'E_LPEMP', 'E_PHIEN', 'E_PHIC', 'E_PHI', ...
                 'E_INOM', 'E_GY', 'E_GC', 'E_GCLC', 'E_GCNLC', 'E_GI', ...
                 'E_PROFE', 'E_ECSN', 'E_EPSN', 'E_EMSN', 'E_TBYN', 'E_BGYN', ...
                 'E_TRW', 'E_TRYN', 'E_ZTRLC', 'E_ZPEW'}};

regimes = {{
    'Regulated_Shield_PL', {gampen_pl:.12g}, 0, {sigma:.12g};
    'Polish_Low', {gampen_pl - 2 * se_pl:.12g}, 0, {sigma:.12g};
    'Polish_High', {gampen_pl + 2 * se_pl:.12g}, 0, {sigma:.12g};
    'Strict_Tariff_Freeze', 25, 0, {sigma:.12g};
    'Liberalized_Market_CZ', {gampen_cz:.12g}, 0, {sigma:.12g};
    'Liberalized_Plus_Targeted_Voucher', {gampen_cz:.12g}, 1, {sigma:.12g};
{extra_rows}
}};

idx_gampen = find(strcmp(cellstr(M_.param_names), 'GAMPEN'));
idx_slc    = find(strcmp(cellstr(M_.param_names), 'SLC'));
idx_sigma  = find(strcmp(cellstr(M_.param_names), 'SIGEN'));
idx_ecsn   = find(strcmp(cellstr(M_.endo_names), 'E_ECSN'));

fid = fopen('policy_counterfactual_irfs.csv', 'w');
fprintf(fid, 'regime,variable,horizon,value\\n');

for r = 1:size(regimes, 1)
    r_name = regimes{{r, 1}};
    gampen_val = regimes{{r, 2}};
    voucher_flag = regimes{{r, 3}};
    
    M_.params(idx_gampen) = gampen_val;
    M_.params(idx_sigma) = regimes{{r, 4}};
    [oo_.steady_state, M_.params, info_ss] = evaluate_steady_state(oo_.steady_state, [oo_.exo_steady_state; oo_.exo_det_steady_state], M_, options_, 0);
    assert(info_ss(1) == 0);
    [info_ stoch_oo_] = stoch_simul(M_, options_, oo_, {{}});
    assert(info_(1) == 0);
    oo_ = stoch_oo_;
    fprintf(fid, '%s,E_ECSN_STEADY_STATE,0,%.16g\\n', r_name, oo_.steady_state(idx_ecsn));
    
    % For targeted voucher regime, activate E_EPS_TRLC (LC households ONLY).
    % Scale so each LC household receives +0.45% of GDP per capita on impact
    % (same LC income protection as before, at aggregate fiscal cost SLC * 0.45% of GDP).
    tr_scale = 0.0;
    if voucher_flag > 0
        trlc_imp = oo_.irfs.E_ZTRLC_E_EPS_TRLC(1);
        assert(abs(trlc_imp) > 1e-8);
        tr_scale = 0.0045 / trlc_imp;
        slc_val = M_.params(idx_slc);
        impact_fiscal_pct = 100 * slc_val * tr_scale * trlc_imp;
        cum_fiscal_pct = 100 * slc_val * tr_scale * sum(oo_.irfs.E_ZTRLC_E_EPS_TRLC);
        fprintf('Targeted Voucher (LC only, SLC=%.4f): impact fiscal cost=%.4f%% GDP, cumulative 40q cost=%.4f%% quarterly GDP\\n', ...
                slc_val, impact_fiscal_pct, cum_fiscal_pct);
    end
    
    for v = 1:length(vars_to_track)
        vname = vars_to_track{{v}};
        f_pew = [vname '_E_EPS_PEW'];
        f_tr  = [vname '_E_EPS_TRLC'];
        
        irf_pew = zeros(1, 40);
        irf_tr  = zeros(1, 40);
        if isfield(oo_.irfs, f_pew)
            irf_pew = oo_.irfs.(f_pew);
        end
        if isfield(oo_.irfs, f_tr)
            irf_tr = oo_.irfs.(f_tr);
        end
        
        combined = shock_scale * irf_pew + tr_scale * irf_tr;
        for h = 1:40
            fprintf(fid, '%s,%s,%d,%.10g\\n', r_name, vname, h, combined(h));
        end
    end
end
fclose(fid);
disp('POLICY_SIM_DONE');
end;
"""
    mod_text = mod_text + "\n" + sim_block

    work_dir = Path(tempfile.mkdtemp(prefix="quest_policy_sim_"))

    (work_dir / "quest3_policy.mod").write_text(mod_text, encoding="utf-8")

    import sys
    sys.path.insert(0, str(ROOT / "model"))
    from quest3 import engine
    print("Running MATLAB/Dynare policy counterfactual simulation...")
    rc, secs = engine.run_dynare(work_dir, "quest3_policy", progress=0)
    log_txt = (work_dir / "quest3_policy_console.log").read_text(errors="replace")
    if rc != 0 or "POLICY_SIM_DONE" not in log_txt:
        print("DYNARE LOG:\n", log_txt[-2000:])
        raise RuntimeError(f"Policy simulation failed with return code {rc}")
    for line in log_txt.splitlines():
        if "Targeted Voucher" in line or "POLICY_SIM_DONE" in line:
            print(line)

    dest_csv = OUTPUT_FIG_DIR / "policy_counterfactual_irfs.csv"
    shutil.copy2(work_dir / "policy_counterfactual_irfs.csv", dest_csv)
    print(f"Saved policy counterfactual IRFs to {dest_csv} ({secs:.1f}s)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUTPUTS_DIR)
    OUTPUTS_DIR = parser.parse_args().output_dir.resolve()
    OUTPUT_FIG_DIR = OUTPUTS_DIR / "paper_figures"
    OUTPUT_FIG_DIR.mkdir(parents=True, exist_ok=True)
    build_and_run_policy_sim()
