// =========================================================================
// Measurement equations automatically generated from Calibrations.xlsx
// Specification / Country: EU28
// Reference rate constants (applied in data pipeline): RATE_CONST_E_INOM = -0.00375477, RATE_CONST_E_INOMW = -0.00286952
// =========================================================================

[name = 'Measurement equation: Real consumption to GDP log ratio']
E_LCY = E_LCSN - E_LPCP;

[name = 'Measurement equation: Real government consumption to GDP log ratio']
E_LGY = E_LGSN - E_LPDP;

[name = 'Measurement equation: Log wage share']
E_LWS = E_LL - E_LYWR;

[name = 'Measurement equation: Observed national-accounts import price deflator (with energy weight WEMO)']
O_LPMP = (1 - WEMO)*E_LPMP + WEMO*E_LPEMP;

[name = 'Measurement equation: Observed national-accounts export price deflator (with energy weight WEXO)']
O_LPXP = (1 - WEXO)*E_LPXP + WEXO*E_LPEMP;

[name = 'Measurement equation: Observed HICP energy inflation (with trend drift DGPEN)']
O_PHIEN = E_PHIEN + DGPEN;
