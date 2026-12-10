// =========================================================================
// Exogenous shocks block automatically generated from Calibrations.xlsx
// Specification / Country: EA_2009
// =========================================================================

shocks;
    // --- Fixed / External Block & Energy Shocks ---
    var E_EPS_INOMW; stderr 0.0023; // Foreign interest rate shock standard deviation (from VAR(1) residuals)
    var E_EPS_PW;    stderr 0.0029; // Foreign inflation shock standard deviation (from VAR(1) residuals)
    var E_EPS_YW;    stderr 0.0044; // Foreign demand shock standard deviation (from VAR(1) residuals)
    var E_EPS_PEW;   stderr 0; // World real energy price shock standard deviation (AR(2) innovation s.d.)
    var E_EPS_FS;    stderr 0; // Pandemic forced-saving shock (0 outside window; 0 in 2020Q1-2021Q4)
    var E_EPS_LH;    stderr 0; // Pandemic labour-hoarding shock (0 outside window; 0 in 2020Q1-2021Q4)
    var E_EPS_TRLC;  stderr 0; // Targeted energy voucher shock for LC households (activated only in policy counterfactuals)

    // --- Structural Shocks (Posterior Mode / Starting Standard Deviations) ---
    var E_EPS_C      ; stderr 0.0525; // Shock std. dev.: Consumption preference
    var E_EPS_ETA    ; stderr 0.1151; // Shock std. dev.: Price mark-up
    var E_EPS_ETAM   ; stderr 0.0182; // Shock std. dev.: Import price mark-up
    var E_EPS_ETAX   ; stderr 0.0273; // Shock std. dev.: Export price mark-up
    var E_EPS_EX     ; stderr 0.0044; // Shock std. dev.: Trade
    var E_EPS_G      ; stderr 0.0047; // Shock std. dev.: Government consumption
    var E_EPS_IG     ; stderr 0.0054; // Shock std. dev.: Government investment
    var E_EPS_L      ; stderr 0.0221; // Shock std. dev.: Labour supply (leisure)
    var E_EPS_LOL    ; stderr 0.004; // Shock std. dev.: Overhead labour
    var E_EPS_M      ; stderr 0.0012; // Shock std. dev.: Monetary policy
    var E_EPS_RPREME ; stderr 0.0015; // Shock std. dev.: Exchange-rate risk premium
    var E_EPS_RPREMK ; stderr 0.0049; // Shock std. dev.: Investment risk premium
    var E_EPS_TR     ; stderr 0.0022; // Shock std. dev.: Transfers
    var E_EPS_W      ; stderr 0.0394; // Shock std. dev.: Labour cost
    var E_EPS_Y      ; stderr 0.0118; // Shock std. dev.: Technology (TFP)
    var E_EPS_ETAEN  ; stderr 0.016406077; // Shock std. dev.: Retail energy mark-up
    var E_EPS_PC     ; stderr 0.0022384969; // Shock std. dev.: Consumer-price wedge
    var E_EPS_PPI    ; stderr 0.002954422; // Shock std. dev.: Investment-specific technology
end;
