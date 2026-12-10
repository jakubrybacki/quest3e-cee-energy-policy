// =========================================================================
// Exogenous shocks block automatically generated from Calibrations.xlsx
// Specification / Country: EU28
// =========================================================================

shocks;
    // --- Fixed / External Block & Energy Shocks ---
    var E_EPS_INOMW; stderr 0.000561; // Foreign interest rate shock standard deviation (from VAR(1) residuals)
    var E_EPS_PW;    stderr 0.002799; // Foreign inflation shock standard deviation (from VAR(1) residuals)
    var E_EPS_YW;    stderr 0.003325; // Foreign demand shock standard deviation (from VAR(1) residuals)
    var E_EPS_PEW;   stderr 0.092892; // World real energy price shock standard deviation (AR(2) innovation s.d.)
    var E_EPS_FS;    stderr 0; // Pandemic forced-saving shock (0 outside window; 0.03 in 2020Q1-2021Q4)
    var E_EPS_LH;    stderr 0; // Pandemic labour-hoarding shock (0 outside window; 0.0498 in 2020Q1-2021Q4)
    var E_EPS_TRLC;  stderr 0; // Targeted energy voucher shock for LC households (activated only in policy counterfactuals)

    // --- Structural Shocks (Posterior Mode / Starting Standard Deviations) ---
    var E_EPS_C      ; stderr 0.061548066; // Shock std. dev.: Consumption preference
    var E_EPS_ETA    ; stderr 0.087343329; // Shock std. dev.: Price mark-up
    var E_EPS_ETAM   ; stderr 0.014134105; // Shock std. dev.: Import price mark-up
    var E_EPS_ETAX   ; stderr 0.012879902; // Shock std. dev.: Export price mark-up
    var E_EPS_EX     ; stderr 0.0043394173; // Shock std. dev.: Trade
    var E_EPS_G      ; stderr 0.0037487085; // Shock std. dev.: Government consumption
    var E_EPS_IG     ; stderr 0.024829688; // Shock std. dev.: Government investment
    var E_EPS_L      ; stderr 0.021579245; // Shock std. dev.: Labour supply (leisure)
    var E_EPS_LOL    ; stderr 0.0035696395; // Shock std. dev.: Overhead labour
    var E_EPS_M      ; stderr 0.00077675461; // Shock std. dev.: Monetary policy
    var E_EPS_RPREME ; stderr 0.0022096504; // Shock std. dev.: Exchange-rate risk premium
    var E_EPS_RPREMK ; stderr 0.0043164962; // Shock std. dev.: Investment risk premium
    var E_EPS_TR     ; stderr 0.0017719477; // Shock std. dev.: Transfers
    var E_EPS_W      ; stderr 0.04644526; // Shock std. dev.: Labour cost
    var E_EPS_Y      ; stderr 0.0054350588; // Shock std. dev.: Technology (TFP)
    var E_EPS_ETAEN  ; stderr 0.016406077; // Shock std. dev.: Retail energy mark-up
    var E_EPS_PC     ; stderr 0.0022384969; // Shock std. dev.: Consumer-price wedge
    var E_EPS_PPI    ; stderr 0.002954422; // Shock std. dev.: Investment-specific technology
end;
