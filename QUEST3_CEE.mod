// =========================================================================
// QUEST III with Energy Block (QUEST3e) - Multi-Country Modular Dynare File
// Compliant with dsge-model-specification:
//   - Full LaTeX ${...}$ and (long_name = '...') declarations
//   - Single calibration file per country: Estimation_Setup/<COUNTRY>_calibration.mod
//   - Single measurement file per country: Estimation_Setup/<COUNTRY>_measurement.mod
//   - Single shocks file per country:      Estimation_Setup/<COUNTRY>_shocks.mod
//
// Usage in MATLAB / Octave:
//   dynare QUEST3_CEE -DCOUNTRY="EU28"
//   dynare QUEST3_CEE -DCOUNTRY="PL"
//   dynare QUEST3_CEE -DCOUNTRY="CZ"
//   dynare QUEST3_CEE -DCOUNTRY="HU"
//   dynare QUEST3_CEE -DCOUNTRY="SK"
//   dynare QUEST3_CEE -DCOUNTRY="RO"
// =========================================================================

@#ifndef COUNTRY
    @#define COUNTRY = "EU28"
@#endif

@#define CALIBRATION_FILE    = "Estimation_Setup/" + COUNTRY + "_calibration.mod"
@#define MEASUREMENT_EQ_FILE = "Estimation_Setup/" + COUNTRY + "_measurement.mod"
@#define SHOCKS_FILE         = "Estimation_Setup/" + COUNTRY + "_shocks.mod"

// 1. Endogenous Variables (with LaTeX symbols and long_name metadata)
var
    E_BGYN         ${BGYN_t}$                 (long_name = 'Government debt to GDP')
    E_BWRY         ${BWRY_t}$                 (long_name = 'Net foreign assets to GDP')
    E_CLCSN        ${CSN_t^k}$                (long_name = 'Consumption share, constrained households')
    E_DBGYN        ${deficit_t}$              (long_name = 'Change in government debt to GDP')
    E_LER          ${\log(ER_t)}$             (long_name = 'Real exchange rate (log)')
    E_ETA          ${\eta_t}$                 (long_name = 'Inverse price mark-up')
    E_GC           ${GC_t}$                   (long_name = 'Consumption growth')
    E_GCL          ${GC_t^{lev}}$             (long_name = 'Aggregate consumption growth (level)')
    E_GCLC         ${GC_t^k}$                 (long_name = 'Consumption growth, constrained')
    E_GCNLC        ${GC_t^i}$                 (long_name = 'Consumption growth, Ricardian')
    E_GE           ${GE_t}$                   (long_name = 'Nominal depreciation')
    E_GEX          ${GEX_t}$                  (long_name = 'Export growth')
    E_GEXL         ${GEX_t^{lev}}$            (long_name = 'Aggregate export growth (level)')
    E_GG           ${GG_t}$                   (long_name = 'Government consumption growth')
    E_GGL          ${GG_t^{lev}}$             (long_name = 'Aggregate government consumption growth (level)')
    E_GI           ${GI_t}$                   (long_name = 'Investment growth')
    E_GIG          ${GGI_t}$                  (long_name = 'Government investment growth')
    E_GIL          ${GI_t^{lev}}$             (long_name = 'Aggregate private investment growth (level)')
    E_GIM          ${GIM_t}$                  (long_name = 'Import growth')
    E_GIML         ${GIM_t^{lev}}$            (long_name = 'Aggregate import growth (level)')
    E_GK           ${GK_t}$                   (long_name = 'Private capital stock growth per capita')
    E_GKG          ${GKG_t}$                  (long_name = 'Public capital stock growth per capita')
    E_GL           ${GL_t}$                   (long_name = 'Employment growth')
    E_GSN          ${GSN_t}$                  (long_name = 'Government consumption to GDP share')
    E_GTAX         ${GTAX_t}$                 (long_name = 'Lump-sum tax growth rate')
    E_GTFP         ${GTFP_t}$                 (long_name = 'Total factor productivity growth rate')
    E_GTFPUCAP     ${GTFPUCAP_t}$             (long_name = 'Effective productivity growth (TFP and capacity utilisation)')
    E_GTR          ${GTR_t}$                  (long_name = 'Transfers growth')
    E_GUC          ${GUC_t}$                  (long_name = 'Marginal utility of consumption growth (Ricardian)')
    E_GUCAP        ${GUCAP_t}$                (long_name = 'Capacity utilisation growth rate')
    E_GWRY         ${GWRY_t}$                 (long_name = 'Wage-to-GDP ratio growth rate')
    E_GY           ${GY_t}$                   (long_name = 'GDP growth per capita (q/q)')
    E_GYL          ${GY_t^{lev}}$             (long_name = 'Aggregate real GDP growth (level, including population growth)')
    E_GYPOT        ${GYPOT_t}$                (long_name = 'Potential GDP per capita growth rate')
    E_GYW          ${GY^W_t}$                 (long_name = 'Foreign real GDP per capita growth rate')
    E_INOM         ${inom_t}$                 (long_name = 'Nominal interest rate (quarterly)')
    E_INOMW        ${inom_t^F}$               (long_name = 'Foreign interest rate (quarterly)')
    E_LL           ${\log(L_t)}$              (long_name = 'Employment rate (log)')
    E_LL0          ${\log(L_t)}$              (long_name = 'Trend log employment rate')
    E_LBGYN        ${\log(BGYN_t)}$           (long_name = 'Log government debt to GDP ratio')
    E_LCSN         ${\log(CSN_t)}$            (long_name = 'Consumption share (log)')
    E_LCLCSN       ${\log(CSN_t^k)}$          (long_name = 'Log consumption share, constrained households')
    E_LCNLCSN      ${\log(CSN_t^i)}$          (long_name = 'Log consumption share, Ricardian households')
    E_LEXYN        ${\log(EXSN_t)}$           (long_name = 'Log export to GDP share (nominal)')
    E_LGSN         ${\log(GSN_t)}$            (long_name = 'Log government consumption to GDP share (nominal)')
    E_LIGSN        ${\log(GISN_t)}$           (long_name = 'Gov. investment share (log, nominal)')
    E_LIMYN        ${\log(IMSN_t)}$           (long_name = 'Log non-energy import to GDP share (nominal)')
    E_LIK          ${\log(I_t/K_{t-1})}$      (long_name = 'Log private investment to capital ratio')
    E_LIKG         ${\log(I^G_t/K^G_{t-1})}$  (long_name = 'Log public investment to public capital ratio')
    E_LISN         ${\log(ISN_t)}$            (long_name = 'Private investment share (log)')
    E_LOL          ${LOL_t}$                  (long_name = 'Overhead labour share')
    E_LPCP         ${\log(PC_t/P_t)}$         (long_name = 'Relative consumer price (log)')
    E_LPMP         ${\log(PM_t/P_t)}$         (long_name = 'Relative import price (log)')
    E_LPXP         ${\log(PX_t/P_t)}$         (long_name = 'Relative export price (log)')
    E_LTRYN        ${\log(TRSN_t)}$           (long_name = 'Log transfers to GDP share')
    E_LUCYN        ${\log(UCYN^i_t)}$         (long_name = 'Log marginal utility of consumption, Ricardian households')
    E_LUCLCYN      ${\log(UCYN^k_t)}$         (long_name = 'Log marginal utility of consumption, constrained households')
    E_LYGAP        ${\log(YGAP_t)}$           (long_name = 'Output gap')
    E_LYKPPI       ${\log(1/KSN_t)}$          (long_name = 'Log inverse private capital-to-GDP ratio')
    E_LYWR         ${\log(YWR_t)}$            (long_name = 'GDP per capita / real wage (log)')
    E_LYWY         ${\log(YWY_t)}$            (long_name = 'Foreign to domestic GDP (log)')
    E_MRY          ${\log(MSN_t)}$            (long_name = 'Log real money balances to GDP share')
    E_PHI          ${\pi_t}$                  (long_name = 'GDP deflator inflation (q/q)')
    E_PHIC         ${\pi_t^C}$                (long_name = 'Consumption deflator inflation (q/q)')
    E_PHIPI        ${g_t^{UI}}$               (long_name = 'Investment price, relative growth')
    E_PHIM         ${\pi_t^M}$                (long_name = 'Non-energy import price inflation (q/q, detrended)')
    E_PHIML        ${\pi_t^{M,lev}}$          (long_name = 'Non-energy import price inflation (q/q, including trend drift)')
    E_PHIW         ${\pi_t^F}$                (long_name = 'Foreign inflation (q/q)')
    E_PHIX         ${\pi_t^X}$                (long_name = 'Non-energy export price inflation (q/q, detrended)')
    E_PHIXL        ${\pi_t^{X,lev}}$          (long_name = 'Non-energy export price inflation (q/q, including trend drift)')
    E_Q            ${Q_t}$                    (long_name = 'Tobins Q')
    E_R            ${r_t}$                    (long_name = 'Real interest rate')
    E_TAXYN        ${TAXSN_t}$                (long_name = 'Lump-sum tax to GDP share')
    E_TBYN         ${NTBSN_t}$                (long_name = 'Trade balance to GDP')
    E_TRTAXYN      ${NETTRSN_t}$              (long_name = 'Net transfers (transfers minus lump-sum taxes) to GDP share')
    E_TRW          ${TRSN_t}$                 (long_name = 'Transfers over wage bill')
    E_TRYN         ${TRSN_t}$                 (long_name = 'Government transfers to GDP share')
    E_TW           ${t^w_t}$                  (long_name = 'Effective labour income tax rate')
    E_UCAP         ${ucap_t}$                 (long_name = 'Capacity utilisation')
    E_UCAP0        ${ucap_t^{ss}}$            (long_name = 'Trend capacity utilisation rate')
    E_VL           ${VL^i_t}$                 (long_name = 'Marginal disutility of labour, Ricardian households')
    E_VLLC         ${VL^k_t}$                 (long_name = 'Marginal disutility of labour, constrained households')
    E_WPHI         ${\pi^W_t}$                (long_name = 'Nominal wage inflation (q/q)')
    E_WRPHI        ${\pi^{WR}_t}$             (long_name = 'Real wage growth')
    E_WS           ${WS_t}$                   (long_name = 'Wage bill to GDP share')
    E_WSW          ${WSW_t}$                  (long_name = 'After-tax wage bill to GDP share')
    E_ZEPS_C       ${e_t^C}$                  (long_name = 'AR(1) shock process: Consumption preference')
    E_ZEPS_ETA     ${e_t^{\eta}}$             (long_name = 'AR(1) shock process: Price mark-up')
    E_ZEPS_ETAM    ${e_t^{PM}}$               (long_name = 'AR(1) shock process: Import price mark-up')
    E_ZEPS_ETAX    ${e_t^{PX}}$               (long_name = 'AR(1) shock process: Export price mark-up')
    E_ZEPS_EX      ${e_t^{EX}}$               (long_name = 'AR(1) shock process: Trade / export demand')
    E_ZEPS_G       ${e_t^{CG}}$               (long_name = 'AR(1) shock process: Government consumption')
    E_ZEPS_IG      ${e_t^{IG}}$               (long_name = 'AR(1) shock process: Government investment')
    E_ZEPS_L       ${e_t^{Leis}}$             (long_name = 'AR(1) shock process: Labour supply (leisure)')
    E_ZEPS_M       ${e_t^{M}}$                (long_name = 'Shock process: Monetary policy')
    E_ZEPS_PPI     ${e_t^{UI}}$               (long_name = 'AR(4) shock process: Investment-specific technology')
    E_ZEPS_RPREME  ${e_t^{B^F}}$              (long_name = 'AR(1) shock process: Exchange-rate risk premium')
    E_ZEPS_RPREMK  ${e_t^{rp}}$               (long_name = 'AR(1) shock process: Investment risk premium')
    E_ZEPS_TR      ${e_t^{TR}}$               (long_name = 'AR(1) shock process: Government transfers')
    E_ZEPS_W       ${e_t^{L}}$                (long_name = 'Shock process: Wage mark-up / labour cost')
    E_ZPHIT        ${\pi_t^{T}}$              (long_name = 'Perceived inflation target')
    E_LCY          ${E\_LCY}$                 (long_name = 'Consumption to GDP (log, real)')
    E_LGY          ${E\_LGY}$                 (long_name = 'Gov. consumption to GDP (log, real)')
    E_LWS          ${E\_LWS}$                 (long_name = 'Log wage share')
    E_LPZP         ${E\_LPZP}$                (long_name = 'log(PZ/P): gross-output price (value added and energy)')
    E_LPDP         ${E\_LPDP}$                (long_name = 'log(PD/P): non-energy final good (gross output and non-energy imports)')
    E_LPEP         ${E\_LPEP}$                (long_name = 'Retail energy price, relative (log)')
    E_LPEMP        ${E\_LPEMP}$               (long_name = 'Energy import price, relative (log)')
    E_LMCEN        ${E\_LMCEN}$               (long_name = 'Energy price paid by firms, relative (log)')
    E_PHIEN        ${E\_PHIEN}$               (long_name = 'Retail energy inflation')
    E_ZPEW         ${E\_ZPEW}$                (long_name = 'World real energy price (log)')
    E_ECSN         ${E\_ECSN}$                (long_name = 'energy consumed by households, share of P*Y')
    E_EPSN         ${E\_EPSN}$                (long_name = 'energy used by firms, share of P*Y')
    E_EMSN         ${E\_EMSN}$                (long_name = 'Energy imports to GDP')
    E_PROFE        ${E\_PROFE}$               (long_name = 'Energy retail margin to GDP')
    E_PROFX        ${E\_PROFX}$               (long_name = 'margin of exporters (PX-PZ)*X, share of P*Y')
    E_ACCRES       ${E\_ACCRES}$              (long_name = 'residual of the gross-output market, identically zero (accounting check)')
    E_ZEPS_ETAEN   ${E\_ZEPS\_ETAEN}$         (long_name = 'retail energy mark-up process')
    E_ZEPS_PC      ${E\_ZEPS\_PC}$            (long_name = 'consumer-price wedge')
    E_ZFS          ${E\_ZFS}$                 (long_name = 'forced saving, share of P*Y, positive = households are forced to save')
    E_ZLH          ${E\_ZLH}$                 (long_name = 'Hours per employed person, shortfall (log)')
    E_FSLC         ${E\_FSLC}$                (long_name = 'forced saving of liquidity-constrained households net of later spending')
    E_ZTRLC        ${E\_ZTRLC}$               (long_name = 'Targeted energy voucher per LC household (share of GDP)')
    O_LPMP         ${O\_LPMP}$                (long_name = 'Relative import price (log)')
    O_LPXP         ${O\_LPXP}$                (long_name = 'Relative export price (log)')
    O_PHIEN        ${O\_PHIEN}$               (long_name = 'HICP energy inflation (q/q)')
;

// 2. Exogenous Shocks (with LaTeX symbols and long_name metadata)
varexo
    E_EPS_C        ${\epsilon^{C^i}_t}$       (long_name = 'Consumption preference')
    E_EPS_ETA      ${\epsilon^{\eta}_t}$      (long_name = 'Price mark-up')
    E_EPS_ETAM     ${\epsilon^{PM}_t}$        (long_name = 'Import price mark-up')
    E_EPS_ETAX     ${\epsilon^{PX}_t}$        (long_name = 'Export price mark-up')
    E_EPS_EX       ${\epsilon^{EX}_t}$        (long_name = 'Trade')
    E_EPS_G        ${\epsilon^{CG}_t}$        (long_name = 'Government consumption')
    E_EPS_IG       ${\epsilon^{IG}_t}$        (long_name = 'Government investment')
    E_EPS_INOMW    ${\epsilon^{inom^F}_t}$    (long_name = 'Foreign interest rate')
    E_EPS_L        ${\epsilon^{Leis}_t}$      (long_name = 'Labour supply (leisure)')
    E_EPS_LOL      ${\epsilon^{LOL}_t}$       (long_name = 'Overhead labour')
    E_EPS_M        ${\epsilon^{M}_t}$         (long_name = 'Monetary policy')
    E_EPS_PPI      ${\epsilon^{UI}_t}$        (long_name = 'Investment-specific technology')
    E_EPS_PW       ${\epsilon^{PW}_t}$        (long_name = 'Foreign inflation')
    E_EPS_RPREME   ${\epsilon^{B^F}_t}$       (long_name = 'Exchange-rate risk premium')
    E_EPS_RPREMK   ${\epsilon^{rp}_t}$        (long_name = 'Investment risk premium')
    E_EPS_TR       ${\epsilon^{TR}_t}$        (long_name = 'Transfers')
    E_EPS_W        ${\epsilon^{L}_t}$         (long_name = 'Labour cost')
    E_EPS_Y        ${\epsilon^{UP}_t}$        (long_name = 'Technology (TFP)')
    E_EPS_YW       ${\epsilon^{YW}_t}$        (long_name = 'Foreign demand')
    E_EPS_PEW      ${E\_EPS\_PEW}$            (long_name = 'World energy price')
    E_EPS_ETAEN    ${E\_EPS\_ETAEN}$          (long_name = 'Retail energy mark-up')
    E_EPS_PC       ${E\_EPS\_PC}$             (long_name = 'Consumer-price wedge')
    E_EPS_FS       ${E\_EPS\_FS}$             (long_name = 'Forced saving')
    E_EPS_LH       ${E\_EPS\_LH}$             (long_name = 'Labour hoarding')
    E_EPS_TRLC     ${E\_EPS\_TRLC}$           (long_name = 'Targeted energy voucher (LC households)')
;

// 3. Observed Variables (with LaTeX symbols and long_name metadata)
varobs
    E_LCY
    E_LER
    E_LGY
    E_LIGSN
    E_LISN
    E_LL
    E_GY
    E_LYWR
    E_INOM
    E_PHI
    O_LPMP
    O_LPXP
    E_TRW
    E_INOMW
    E_PHIW
    E_LYWY
    E_PHIPI
    O_PHIEN
    E_LPEMP
    E_PHIC
    E_ZLH
;

// 4. Parameters (with LaTeX symbols and long_name metadata)
parameters
    A1E            ${\gamma_{ucap,1}}$        (long_name = 'Capacity utilisation cost, linear term (pinned down in steady state)')
    A2E            ${\gamma_{ucap,2}}$        (long_name = 'Capacity utilisation cost, quadratic')
    ALPHAX         ${\alpha^X}$               (long_name = 'Weight of domestic/foreign output in export demand')
    ALPHAE         ${\alpha}$                 (long_name = 'Labour share parameter in production function')
    ALPHAGE        ${\alpha^G}$               (long_name = 'Output elasticity of public capital (1 - ALPHAGE = 0.1)')
    BETAE          ${\beta}$                  (long_name = 'Household discount factor (quarterly, growth-adjusted)')
    BGADJ1         ${bgadj_1}$                (long_name = 'Fiscal rule: lump-sum tax response to public debt change (0.001*BGADJ2)')
    BGADJ2         ${bgadj_2}$                (long_name = 'Fiscal rule: lump-sum tax response to public debt gap')
    BGTAR          ${btar}$                   (long_name = 'Target public debt to quarterly GDP ratio (4 x annual debt/GDP target)')
    DELTAE         ${\delta}$                 (long_name = 'Depreciation rate of private capital (quarterly)')
    DELTAGE        ${\delta^G}$               (long_name = 'Depreciation rate of public capital (quarterly)')
    DGEX           ${dgex}$                   (long_name = 'Trend growth drift of export-to-GDP volume ratio')
    DGIM           ${dgim}$                   (long_name = 'Trend growth drift of import-to-GDP volume ratio')
    DGPM           ${\delta}$                 (long_name = 'Trend drift of relative import price deflator')
    DGPX           ${dgpx}$                   (long_name = 'Trend drift of relative export price deflator')
    DDYN           ${DDYN}$                   (long_name = 'Dynamic debt / fiscal feedback switch (1 = active)')
    E_EX_INOMW     ${\bar{inom^F}}$           (long_name = 'Steady-state quarterly foreign nominal interest rate (E-EX-R + GP0)')
    E_EX_R         ${E\_EX\_R}$               (long_name = 'Steady-state quarterly real interest rate (1/BETAE - 1)')
    E_EX_RW        ${E\_EX\_RW}$              (long_name = 'Steady-state quarterly foreign real interest rate (E-EX-INOMW - GPW0)')
    G1E            ${t_0^{CG}}$               (long_name = 'Gov. consumption response to output gap change')
    GAMI2E         ${\gamma_I}$               (long_name = 'Investment adjustment cost')
    GAMIE          ${\gamma_K}$               (long_name = 'Capital adjustment cost')
    GAMLE          ${\gamma_L}$               (long_name = 'Labour adjustment cost')
    GAMPE          ${\gamma_P}$               (long_name = 'Price adjustment cost')
    GAMPME         ${\gamma_{PM}}$            (long_name = 'Import price adjustment cost')
    GAMPXE         ${\gamma_{PX}}$            (long_name = 'Export price adjustment cost')
    GAMWE          ${\gamma_W}$               (long_name = 'Wage adjustment cost')
    GP0            ${\bar{\pi}}$              (long_name = 'Steady-state quarterly GDP deflator inflation')
    GPCPI0         ${g^{UI}}$                 (long_name = 'Steady-state relative investment goods price growth')
    GPOP0          ${g^{pop}}$                (long_name = 'Trend quarterly population growth rate')
    GPW0           ${\bar{\pi^F}}$            (long_name = 'Steady-state quarterly foreign inflation (= GP0)')
    GSLAG          ${\tau_{Lag}^{CG}}$        (long_name = 'Gov. consumption smoothing')
    GVECM          ${\tau_{Adj}^{CG}}$        (long_name = 'Gov. consumption error correction')
    GFLAG          ${GFLAG}$                  (long_name = 'Government consumption rule switch (1 = active)')
    GLAGFLAG       ${GLAGFLAG}$               (long_name = 'Government consumption lag switch (1 = active)')
    IGLAGFLAG      ${IGLAGFLAG}$              (long_name = 'Government investment lag switch (1 = active)')
    IGFLAG         ${IGFLAG}$                 (long_name = 'Government investment rule switch (1 = active)')
    TRFLAG         ${TRFLAG}$                 (long_name = 'Transfers rule switch (1 = active)')
    TWFLAG         ${TWFLAG}$                 (long_name = 'Labour tax rule switch (1 = active)')
    GEXOFLAG       ${GEXOFLAG}$               (long_name = 'Government consumption shock switch (1 = active)')
    IGEXOFLAG      ${IGEXOFLAG}$              (long_name = 'Government investment shock switch (1 = active)')
    TREXOFLAG      ${TREXOFLAG}$              (long_name = 'Transfers shock switch (1 = active)')
    GAMIFLAG       ${GAMIFLAG}$               (long_name = 'Capital adjustment cost switch (1 = active)')
    SLCFLAG        ${SLCFLAG}$                (long_name = 'Liquidity-constrained households switch (1 = active)')
    GSN            ${\bar{gsn}}$              (long_name = 'Steady-state government consumption to GDP share')
    GTFP0          ${\bar{g^U}}$              (long_name = 'Trend quarterly TFP growth rate (derived from GY0, ALPHAE, ALPHAGE)')
    GY0            ${\bar{GY}}$               (long_name = 'Trend quarterly real GDP per capita growth rate')
    GYW0           ${\bar{GY^W}}$             (long_name = 'Trend quarterly foreign real GDP per capita growth rate (= GY0)')
    HABE           ${h^C}$                    (long_name = 'Consumption habit')
    HABLE          ${h^L}$                    (long_name = 'Leisure habit')
    IGSLAG         ${\tau_{Lag}^{IG}}$        (long_name = 'Gov. investment smoothing')
    IGVECM         ${\tau_{Adj}^{IG}}$        (long_name = 'Gov. investment error correction')
    ILAGE          ${\tau_{Lag}^{INOM}}$      (long_name = 'Interest-rate smoothing')
    INFLAGE        ${\rho^{\pi^T}}$           (long_name = 'Persistence of inflation target / perceived inflation')
    IG1E           ${\tau_0^{IG}}$            (long_name = 'Gov. investment response to output gap change')
    IGSN           ${\bar{gisn}}$             (long_name = 'Steady-state government investment to GDP share')
    ISN            ${\bar{isn}}$              (long_name = 'Steady-state private investment to GDP share (pinned down in steady state)')
    KAPPAE         ${\kappa}$                 (long_name = 'Labour supply curvature')
    L0             ${\bar{L}}$                (long_name = 'Steady-state employment rate (employment / total population)')
    LOL            ${\bar{LOL}}$              (long_name = 'Steady-state overhead labour share')
    LYWY0          ${(\bar{Y^W/Y})}$          (long_name = 'Steady-state log foreign to domestic GDP ratio')
    OMEGE          ${\omega}$                 (long_name = 'Leisure weight in utility (pinned down in steady state to match L0)')
    RHOCE          ${\rho^{C^i}}$             (long_name = 'AR consumption preference')
    RHOETA         ${\rho^\eta}$              (long_name = 'AR price mark-up')
    RHOETAM        ${\rho^{PM}}$              (long_name = 'AR import price mark-up')
    RHOETAX        ${\rho^{PX}}$              (long_name = 'AR export price mark-up')
    RHOEXE         ${\rho^{EX}}$              (long_name = 'AR(1) persistence of export demand / trade shock')
    RHOGE          ${\rho^{G}}$               (long_name = 'AR gov. consumption shock')
    RHOIG          ${\rho^{GI}}$              (long_name = 'AR gov. investment shock')
    RHOL0          ${\rho^{L0}}$              (long_name = 'Trend employment smoothing')
    RHOLE          ${\rho^{Leis}}$            (long_name = 'AR labour supply')
    RHOLOL         ${\rho^{LOL}}$             (long_name = 'AR(1) persistence of overhead labour shock')
    RHOPPI1        ${\rho^{UI}_1}$            (long_name = 'AR(4) of relative investment price growth (E-PHIPI), lag 1')
    RHOPPI2        ${\rho^{UI}_2}$            (long_name = 'AR(4) of relative investment price growth (E-PHIPI), lag 2')
    RHOPPI3        ${\rho^{UI}_3}$            (long_name = 'AR(4) of relative investment price growth (E-PHIPI), lag 3')
    RHOPPI4        ${\rho^{UI}_4}$            (long_name = 'AR(4) of relative investment price growth (E-PHIPI), lag 4')
    RHOPCPM        ${\rho^{PCPM}}$            (long_name = 'Import demand lag')
    RHOPWPX        ${\rho^{PWPX}}$            (long_name = 'Export demand lag')
    RHORPE         ${\rho^{B^F}}$             (long_name = 'AR exchange-rate risk premium')
    RHORPK         ${\rho^{rp}}$              (long_name = 'AR investment risk premium')
    RHOUCAP0       ${\rho^{ucap}}$            (long_name = 'Trend capacity utilisation smoothing')
    RII            ${\rho^{inom^F}}$          (long_name = 'Foreign VAR(1): foreign interest rate on lagged foreign interest rate')
    RIP            ${\rho^{inom^F,\pi^F}}$    (long_name = 'Foreign VAR(1): foreign interest rate on lagged foreign inflation')
    RIX            ${\rho^{inom^F,GY^W}}$     (long_name = 'Foreign VAR(1): foreign interest rate on lagged foreign GDP growth')
    RPI            ${\rho^{\pi^F,inom^F}}$    (long_name = 'Foreign VAR(1): foreign inflation on lagged foreign interest rate')
    RPP            ${\rho^{\pi^F}}$           (long_name = 'Foreign VAR(1): foreign inflation on lagged foreign inflation')
    RPX            ${\rho^{\pi^F,GY^W}}$      (long_name = 'Foreign VAR(1): foreign inflation on lagged foreign GDP growth')
    RXI            ${\rho^{GY^W,inom^F}}$     (long_name = 'Foreign VAR(1): foreign GDP growth on lagged foreign interest rate')
    RXP            ${\rho^{GY^W,\pi^F}}$      (long_name = 'Foreign VAR(1): foreign GDP growth on lagged foreign inflation')
    RXX            ${\rho^{GY^W}}$            (long_name = 'Foreign VAR(1): foreign GDP growth on lagged foreign GDP growth')
    RXY            ${\rho^{GY,GY^W}}$         (long_name = 'Foreign output gap error-correction feedback from log(YW/Y)')
    RPREME         ${risk}$                   (long_name = 'External risk premium on net foreign assets')
    RPREMK         ${rp}$                     (long_name = 'Equity risk premium')
    SE             ${\omega^X}$               (long_name = 'Home bias (domestic share)')
    SFPE           ${sfp}$                    (long_name = 'Forward-looking share, prices')
    SFPME          ${sfpm}$                   (long_name = 'Forward-looking share, import prices')
    SFPXE          ${sfpx}$                   (long_name = 'Forward-looking share, export prices')
    SFWE           ${sfw}$                    (long_name = 'Forward-looking share, wages')
    SIGC           ${\sigma^c}$               (long_name = 'Risk aversion (consumption)')
    SIGEXE         ${\sigma^X}$               (long_name = 'Export price elasticity')
    SIGIME         ${\sigma}$                 (long_name = 'Import price elasticity')
    SLC            ${slc}$                    (long_name = 'Share of liquidity-constrained households')
    SSC            ${ssc}$                    (long_name = 'Employers social security contribution rate')
    TAUE           ${\tau}$                   (long_name = 'Steady-state final goods price mark-up parameter')
    TP             ${t^p}$                    (long_name = 'Corporate profit tax rate (CIT / effective corporate tax rate)')
    THETAE         ${\theta}$                 (long_name = 'Elasticity of substitution between labour varieties (wage mark-up)')
    TINFE          ${t_{\pi}^{INOM}}$         (long_name = 'Taylor rule, inflation')
    TR1E           ${b^U}$                    (long_name = 'Transfers response to employment gap')
    TRSN           ${\bar{trsn}}$             (long_name = 'Steady-state ratio of government transfers to wage bill')
    RHOTR          ${\rho_{TR}}$              (long_name = 'AR transfers shock')
    TYE1           ${t^{INOM}_{Y,1}}$         (long_name = 'Taylor rule, output gap level')
    TYE2           ${t^{INOM}_{Y,2}}$         (long_name = 'Taylor rule, output gap change')
    TVAT           ${t^c}$                    (long_name = 'Consumption (VAT / implicit consumption) tax rate')
    TW0            ${t^w_0}$                  (long_name = 'Steady-state labour income tax rate (PIT component of tax wedge)')
    TW1            ${t^w_1}$                  (long_name = 'Cyclical elasticity of labour income tax to output gap')
    UCAP0          ${\bar{ucap}}$             (long_name = 'Steady-state capacity utilisation rate')
    WRLAG          ${wrlag}$                  (long_name = 'Real wage rigidity')
    ZETE           ${\zeta}$                  (long_name = 'Interest elasticity of money demand')
    EMSN0          ${EMSN0}$                  (long_name = 'Steady-state net energy import bill to GDP share (SITC 3 imports minus exports / GDP)')
    ALPHAEN        ${ALPHAEN}$                (long_name = 'Commodity cost share in energy (pass-through)')
    SIGEN          ${SIGEN}$                  (long_name = 'Elasticity of substitution between energy and non-energy (households and firms)')
    SCE            ${SCE}$                    (long_name = 'Steady-state share of energy in household consumption (national accounts + HICP weights)')
    SEP            ${SEP}$                    (long_name = 'Firms energy cost share in gross output (pinned down in steady state)')
    EXSCALE        ${EXSCALE}$                (long_name = 'Export demand scale factor (pinned down in steady state to balance trade)')
    GAMPEN         ${GAMPEN}$                 (long_name = 'Retail energy price adjustment cost')
    SFPEN          ${SFPEN}$                  (long_name = 'Forward-looking share in retail energy price Phillips curve (1 = no indexation)')
    RHOETAEN       ${RHOETAEN}$               (long_name = 'AR retail energy mark-up')
    RHOPC          ${RHOPC}$                  (long_name = 'AR consumer-price wedge')
    RHOPEW1        ${RHOPEW1}$                (long_name = 'First AR root of world real energy price (fixed)')
    RHOPEW2        ${RHOPEW2}$                (long_name = 'Second AR root of world real energy price (OLS on u-t = z-t - 0.95*z-{t-1})')
    WEMO           ${WEMO}$                   (long_name = 'Weight of energy products in the national-accounts import deflator')
    WEXO           ${WEXO}$                   (long_name = 'Weight of energy products in the national-accounts export deflator')
    DGPEN          ${DGPEN}$                  (long_name = 'Quarterly drift of retail energy price not explained by border energy price')
    CORRFLAG       ${CORRFLAG}$               (long_name = 'Model corrections switch (1 = debt interest, exporter margin and hours corrections on)')
    MUFLAG         ${MUFLAG}$                 (long_name = 'Monetary union closure switch (1 = exogenous EA rate and effective FX, 0 = domestic Taylor rule and UIP)')
;

// 5. Include EXACTLY ONE calibration file for the selected country
@#include CALIBRATION_FILE

// 6. Model equations with EXACTLY ONE measurement equations file included inside
model;

    [name = 'Eq 1: EUC']
    exp(E_LUCYN) = exp(E_ZEPS_C)*(exp(E_LCNLCSN)*((1+E_ZFS/exp(E_LCNLCSN))-HABE*(1+E_ZFS(-1)/exp(E_LCNLCSN(-1)))/(1+E_GCNLC-GY0)))^(-SIGC)*
    (1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(1-SIGC);                       //   1: EUC

    [name = 'Eq 2: EUCLC']
    exp(E_LUCLCYN) = (exp(E_LCLCSN)+E_FSLC)^(-SIGC)*
    (1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(1-SIGC);                       //   2: EUCLC

    [name = 'Eq 3: EVL']
    E_VL = exp(E_ZEPS_C)*(exp(E_LCNLCSN)*((1+E_ZFS/exp(E_LCNLCSN))-HABE*(1+E_ZFS(-1)/exp(E_LCNLCSN(-1)))/(1+E_GCNLC-GY0)))^(1-SIGC)
    *(1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(-SIGC)
    *KAPPAE*OMEGE*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^(KAPPAE-1)*exp(E_ZEPS_L)*exp(-CORRFLAG*E_ZLH);                        //   3: EVL

    [name = 'Eq 4: EVL']
    E_VLLC = (exp(E_LCLCSN)+E_FSLC)^(1-SIGC)
    *(1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(-SIGC)
    *KAPPAE*OMEGE*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^(KAPPAE-1)*exp(E_ZEPS_L)*exp(-CORRFLAG*E_ZLH);                        //   4: EVL

    [name = 'Eq 5: EC']
    1/BETAE-1 = E_GUC(1) + E_INOM - E_PHIC(1);                                                         //   5: EC

    [name = 'Eq 6: ELAM']
    E_LUCYN-E_LUCYN(-1) = E_GUC + SIGC*(E_GY-GY0 - E_PHIC + E_PHI);                                    //   6: ELAM

    [name = 'Eq 7: CLC']
    (1+TVAT)*(exp(E_LCLCSN)+E_FSLC) = (1-E_TW-SSC)*E_WS + E_TRW*E_WS + E_ZTRLC - E_TAXYN;                       //   7: CLC

    [name = 'Eq 8: WS']
    E_WS = exp(E_LL-E_LYWR);                                                                           //   8: WS

    [name = 'Eq 9: EC']
    exp(E_LCSN)=SLCFLAG*SLC*exp(E_LCLCSN)+(1-SLCFLAG*SLC)*exp(E_LCNLCSN);                              //   9: EC

    //(1+TVAT)*((1-SLC)*E_VL+SLC*E_VLLC )/((1-SLC)*exp(E_LUCYN)+SLC*exp(E_LUCLCYN)) =
    [name = 'Eq 10: EW']
    (1+TVAT)*(((1-SLC)*E_VL+SLC*E_VLLC )/((1-SLC)*exp(E_LUCYN)+SLC*exp(E_LUCLCYN)))^(1-WRLAG)*((1-E_TW-SSC)/(1+TVAT)*(THETAE-1)/THETAE/exp(E_LYWR(-1))/(1+E_GY-GY0))^WRLAG =
    ((THETAE-1)/THETAE/exp(E_LYWR)*(1-E_TW-SSC)+GAMIFLAG*GAMWE/THETAE/exp(E_LYWR)*((E_WPHI-GP0-GY0)-(1-SFWE)*(E_PHI(-1)-GP0)))-
    BETAE*GAMIFLAG*GAMWE/THETAE/exp(E_LYWR)*((E_WPHI(1)-GP0-GY0)-(1-SFWE)*(E_PHI-GP0));             //  10: EW

    [name = 'Eq 11: EL']
    (1+E_ZEPS_W)/(exp(E_LYWR)) = E_ETA*ALPHAE/exp(E_LL-E_ZLH)*(1+E_LOL) - 1/(exp(E_LYWR))*GAMLE*(E_LL-E_LL(-1)) +
    1/(exp(E_LYWR(+1)))*(1+E_GY(+1)-GY0)*GAMLE/(1+E_R)*(E_LL(+1)-E_LL);                     //  11: EL

    [name = 'Eq 12: ENU']
    GAMIE*(exp(E_LIK)-(DELTAE +GPOP0+GY0+GPCPI0)) + GAMI2E*(E_GI-GY0-GPCPI0)
    - GAMI2E/(1+E_INOM)*(E_GI(+1)-GY0-GPCPI0) = E_Q-1;                                         //  12: ENU

    [name = 'Eq 13: ERK']
    E_ETA*(1-TP)*(1-ALPHAE)*(exp(E_LYKPPI)) =
    E_Q-(1-E_R-DELTAE-RPREMK-E_ZEPS_RPREMK-E_PHIPI(+1)+GPCPI0)*E_Q(1) +
    (A1E*(E_UCAP-UCAP0)+A2E*(E_UCAP-UCAP0)^2)*(1-TP);                                              //  13: ERK

    [name = 'Eq 14: EK']
    (E_ETA*(1-ALPHAE)*(exp(E_LYKPPI) ) ) =
    (A1E+2*A2E*(E_UCAP-UCAP0))*E_UCAP;                                                         //  14: EK

    [name = 'Eq 15: EETA']
    E_ETA = 1 - (TAUE+E_ZEPS_ETA) -
    GAMIFLAG*GAMPE*(BETAE*(SFPE*E_PHI(1)+(1-SFPE)*E_PHI(-1)-GP0)- (E_PHI-GP0));                   //  15: EETA

    [name = 'Eq 16: EM']
    E_MRY = (1+E_INOM)^(-ZETE);                                                                        //  16: EM

    [name = 'Eq 17: EI']
    E_GK-(GY0+GPCPI0) = exp(E_LIK) -(DELTAE +GPOP0+GY0+GPCPI0);                                        //  17: EI

    [name = 'Eq 18: EIG']
    E_GKG-(GY0+GPCPI0)= exp(E_LIKG)-(DELTAGE+GPOP0+GY0+GPCPI0);                                        //  18: EIG

    [name = 'Eq 19: ISN']
    E_LISN = -E_LYKPPI+E_LIK+GY0+GPCPI0-E_GK;                                                          //  19: ISN

    [name = 'Eq 20: EY']
    E_GY = (1-ALPHAE)*(E_GK+E_GUCAP) +  ALPHAE*(E_GTFP + (E_GL-E_ZLH+E_ZLH(-1))*(1+LOL)) + E_GKG*(1-ALPHAGE);            //  20: EY

    [name = 'Eq 21: EINOM']
    E_R = E_INOM-E_PHI(1);                                                                             //  21: EINOM

    [name = 'Eq 22: EYGAP']
    E_LYGAP = (1-ALPHAE)*(log(E_UCAP)-log(E_UCAP0))+ALPHAE*(E_LL-E_LL0);                               //  22: EYGAP

    [name = 'Eq 23: L0']
    E_LL0 = RHOL0*E_LL0(-1) + (1-RHOL0)*E_LL;                                                          //  23: L0

    [name = 'Eq 24: UCAP0']
    E_UCAP0 = RHOUCAP0*E_UCAP0(-1) + (1-RHOUCAP0)*E_UCAP;                                              //  24: UCAP0

    [name = 'Eq 25: ETAYLOR']
    (1-MUFLAG)*(E_INOM - (ILAGE*E_INOM(-1)+(1-ILAGE)*((1/BETAE-1) + E_ZPHIT + TINFE*(E_PHIC-E_ZPHIT) + TYE1*E_LYGAP(-1))
    + TYE2*(E_LYGAP-E_LYGAP(-1)) + E_ZEPS_M))
    + MUFLAG*(E_INOM - (E_INOMW - RPREME*E_BWRY)) = 0;                                               //  25: ETAYLOR

    [name = 'Eq 26: EPCP']
    exp(E_LPDP) = (SE*exp(E_LPZP)^(1-SIGIME)+(1-SE)*(exp(E_LPMP))^(1-SIGIME))^(1/(1-SIGIME));                                 //  26: EPCP

    [name = 'Eq 27: EPX']
    exp(E_LPMP) =
    (1 + E_ZEPS_ETAM + GAMIFLAG*GAMPME*( BETAE*(SFPME*E_PHIM(1)+(1-SFPME)*E_PHIM(-1)-GP0) -E_PHIM+GP0))*
    exp(E_LER)^ALPHAX;                                                                              //  27: EPX

    [name = 'Eq 28: EPX']
    exp(E_LPXP) = exp(E_LPZP)*
    (1 + E_ZEPS_ETAX + GAMIFLAG*GAMPXE*( BETAE*(SFPXE*E_PHIX(1)+(1-SFPXE)*E_PHIX(-1)-GP0) -E_PHIX+GP0));   //  28: EPX

    [name = 'Eq 29: EQ']
    1 + E_PROFE + CORRFLAG*E_PROFX = exp(E_LCSN)+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN)+E_TBYN;                                       //  29: EQ

    [name = 'Eq 30: TB']
    E_TBYN = exp(E_LEXYN)-exp(E_LIMYN)-E_EMSN + E_ZEPS_EX;                                                    //  30: TB

    //exp(E_LIMYN) = (1-SE)*(exp(E_LPCP-E_LPMP))^(SIGIME-1)*(exp(E_LCSN)+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN));  //  31: IM
    //exp(E_LEXYN) = (1-SE)*exp(E_LER*(ALPHAX*SE)-E_LPXP)^SIGEXE*exp(E_LPXP)*exp(E_LYWY)^ALPHAX;               //  32: EX
    [name = 'Eq 31: IM']
    exp(E_LIMYN) = (1-SE)*(exp(RHOPCPM*(E_LPDP(-1)-E_LPMP(-1)) + (1-RHOPCPM)*(E_LPDP-E_LPMP)))^SIGIME*
    exp(E_LPMP-E_LPDP)*(exp(E_LCSN)-E_ECSN+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN));                        //  31: IM

    [name = 'Eq 32: EX']
    exp(E_LEXYN) = EXSCALE*(1-SE)*
    exp(RHOPWPX*(E_LER(-1)*(ALPHAX*SE)-E_LPXP(-1))+(1-RHOPWPX)*(E_LER*(ALPHAX*SE)-E_LPXP))^SIGEXE*
    exp(E_LPXP)*exp(E_LYWY)^ALPHAX;                                                                //  32: EX

    [name = 'Eq 33: EE']
    (1-MUFLAG)*(E_INOM - (E_INOMW + E_GE(+1) - RPREME*E_BWRY + E_ZEPS_RPREME))
    + MUFLAG*(E_GE - E_ZEPS_RPREME) = 0;                                                             //  33: EE

    [name = 'Eq 34: ECA']
    E_BWRY = (1+E_INOM-E_PHI(+1)-E_GY-GPOP0)*E_BWRY(-1) + E_TBYN;                                      //  34: ECA

    [name = 'Eq 35: BG']
    exp(E_LBGYN) = (1+CORRFLAG*(E_INOM(-1)-E_PHI)+(1-CORRFLAG)*E_R-E_GY-GPOP0)*exp(E_LBGYN(-1))+exp(E_LGSN) + exp(E_LIGSN) + E_TRW*exp(E_LL-E_LYWR) + SLCFLAG*SLC*E_ZTRLC
    -(E_TW+SSC)*E_WS -TP*(1-E_WS+CORRFLAG*(E_PROFE+E_PROFX)) -TVAT*exp(E_LCSN)-E_TAXYN;                                     //  35: BG

    [name = 'Eq 36: G']
    E_GG-GY0 = GSLAG*(E_GG(-1)-GY0) + GFLAG*GVECM*(E_LGSN(-1)-log(GSN)) +
    GFLAG*G1E*(E_LYGAP-E_LYGAP(-1)) + GFLAG*GEXOFLAG*E_ZEPS_G + (1-GFLAG)*(E_ZEPS_G-E_ZEPS_G(-1)); //  36: G

    [name = 'Eq 37: IG']
    E_GIG-GY0-GPCPI0 = IGSLAG*(E_GIG(-1)-GY0-GPCPI0) + IGFLAG*IGVECM*(E_LIGSN(-1)-log(IGSN)) +
    IGFLAG*IG1E*(E_LYGAP-E_LYGAP(-1)) + IGFLAG*IGEXOFLAG*E_ZEPS_IG + (1-IGFLAG)*(E_ZEPS_IG-E_ZEPS_IG(-1)); // 37: IG

    [name = 'Eq 38: IGSN']
    E_GIG-E_GI = E_LIGSN-E_LISN-E_LIGSN(-1)+E_LISN(-1);                                                //  38: IGSN

    [name = 'Eq 39: ETRS']
    E_TRW = TRSN + TRFLAG*(TR1E*(1-exp(E_LL)-(1-L0)))  + E_ZEPS_TR;                                    //  39: ETRS

    [name = 'Eq 40: TAX']
    E_TAXYN-E_TAXYN(-1) = BGADJ1*(exp(E_LBGYN(-1))-BGTAR)+BGADJ2*(exp(E_LBGYN)-exp(E_LBGYN(-1)));      //  40: TAX

    [name = 'Eq 41: TW']
    E_TW=TW0*(1+TW1*TWFLAG*E_LYGAP);                                                                   //  41: TW

    [name = 'Eq 42: TRYN']
    E_TRYN = E_TRW*exp(E_LL-E_LYWR) + SLCFLAG*SLC*E_ZTRLC;                                             //  42: TRYN

    [name = 'Eq 43: TRTAXYN']
    E_TRTAXYN = E_TRW*exp(E_LL-E_LYWR) + SLCFLAG*SLC*E_ZTRLC - E_TAXYN;                                //  43: TRTAXYN

    [name = 'Eq 44: WSW']
    E_WSW = (1-E_TW-SSC)*E_WS;                                                                         //  44: WSW

    [name = 'Eq 45 INOMW (VAR)']
    E_INOMW = (1-RII)*E_EX_INOMW + RII*E_INOMW(-1)
    + RIP*(E_PHIW(-1)-GPW0) + RIX*(E_GYW(-1)-GYW0) + E_EPS_INOMW;                              //  45 INOMW (VAR)

    [name = 'Eq 46: PHIW (VAR)']
    E_PHIW-GPW0  = RPI*(E_INOMW(-1) - E_EX_INOMW)
    + RPP*(E_PHIW(-1)-GPW0) + RPX*(E_GYW(-1)-GYW0) + E_EPS_PW;                                 //  46: PHIW (VAR)

    [name = 'Eq 47: GYW (VECM)']
    E_GYW-GYW0    = RXI*(E_INOMW(-1) - E_EX_INOMW)
    + RXP*(E_PHIW(-1)-GPW0) + RXX*(E_GYW(-1)-GYW0) + RXY*(E_LYWY(-1)-LYWY0) + E_EPS_YW;        //  47: GYW (VECM)

    [name = 'Eq 48: YWY']
    E_LYWY-E_LYWY(-1)=E_GYW-E_GY;                                                                      //  48: YWY

    // EXOGENOUS
    [name = 'Eq 49: ETFP']
    (E_GTFP -GTFP0) = E_EPS_Y;                                                                         // 49: ETFP

    [name = 'Eq 49b: E-LOL']
    E_LOL-LOL = RHOLOL*(E_LOL(-1)-LOL)+E_EPS_LOL;                                                      // 49b: E_LOL

    [name = 'Eq 50: PHIPI']
    E_PHIPI = GPCPI0 + E_ZEPS_PPI - (E_LPZP-E_LPZP(-1));                                                                     // 50: PHIPI

    [name = 'Eq 51: E-ZEPS-C']
    E_ZEPS_C = RHOCE*E_ZEPS_C(-1)+E_EPS_C;                                                             // 51: E_ZEPS_C

    [name = 'Eq 52: E-ZEPS-ETA']
    E_ZEPS_ETA = RHOETA*E_ZEPS_ETA(-1)+E_EPS_ETA;                                                      // 52: E_ZEPS_ETA

    [name = 'Eq 53: E-ZEPS-ETAM']
    E_ZEPS_ETAM = RHOETAM*E_ZEPS_ETAM(-1)+E_EPS_ETAM;                                                  // 53: E_ZEPS_ETAM

    [name = 'Eq 54: E-ZEPS-ETAX']
    E_ZEPS_ETAX = RHOETAX*E_ZEPS_ETAX(-1)+E_EPS_ETAX;                                                  // 54: E_ZEPS_ETAX

    [name = 'Eq 55: E-ZEPS-EX']
    E_ZEPS_EX = RHOEXE*E_ZEPS_EX(-1)+E_EPS_EX;                                                         // 55: E_ZEPS_EX

    [name = 'Eq 56: ZEPS-G']
    E_ZEPS_G = RHOGE*E_ZEPS_G(-1) + E_EPS_G;                                                           // 56: ZEPS_G

    [name = 'Eq 57: ZEPS-IG']
    E_ZEPS_IG = RHOIG*E_ZEPS_IG(-1) + IGEXOFLAG*E_EPS_IG;                                              // 57: ZEPS_IG

    [name = 'Eq 58: E-ZEPS-L']
    E_ZEPS_L = RHOLE*E_ZEPS_L(-1)+E_EPS_L;                                                             // 58: E_ZEPS_L

    [name = 'Eq 59: E-ZEPS-M']
    E_ZEPS_M = E_EPS_M;                                                                                // 59: E_ZEPS_M

    [name = 'Eq 60: ZEPS-PPI']
    E_ZEPS_PPI = RHOPPI1*E_ZEPS_PPI(-1)+RHOPPI2*E_ZEPS_PPI(-2)+RHOPPI3*E_ZEPS_PPI(-3)+RHOPPI4*E_ZEPS_PPI(-4)+E_EPS_PPI;  //  60: ZEPS_PPI

    [name = 'Eq 61: E-ZEPS-RPREME']
    E_ZEPS_RPREME = RHORPE*E_ZEPS_RPREME(-1)+E_EPS_RPREME;                                             //  61: E_ZEPS_RPREME

    [name = 'Eq 62: E-ZEPS-RPREMK']
    E_ZEPS_RPREMK = RHORPK*E_ZEPS_RPREMK(-1)+E_EPS_RPREMK;                                             //  62: E_ZEPS_RPREMK

    [name = 'Eq 63: E-ZEPS-W']
    E_ZEPS_W = E_EPS_W;                                                                                //  63: E_ZEPS_W

    [name = 'Eq 64: ZEPS-TR']
    E_ZEPS_TR = RHOTR*E_ZEPS_TR(-1)+TREXOFLAG*E_EPS_TR;                                                //  64: ZEPS_TR

    [name = 'Eq 64b: ZTRLC']
    E_ZTRLC = RHOTR*E_ZTRLC(-1) + E_EPS_TRLC;                                                          //  64b: ZTRLC

    [name = 'Eq 65: ZPHIT']
    E_ZPHIT-GP0 = 0; //INFLAGE*(E_ZPHIT(-1)-GP0); // + E_EPS_INF;                                      //  65: ZPHIT

    // IDENTITIES
    [name = 'Eq 66: GC']
    E_GC-E_GY+E_PHIC-E_PHI = E_LCSN-E_LCSN(-1);                                                        //  66: GC

    [name = 'Eq 67: GC']
    E_GCLC-E_GY+E_PHIC-E_PHI = E_LCLCSN-E_LCLCSN(-1);                                                  //  67: GC

    [name = 'Eq 68: GC']
    E_GCNLC-E_GY+E_PHIC-E_PHI = E_LCNLCSN-E_LCNLCSN(-1);                                               //  68: GC

    [name = 'Eq 69: GE']
    E_GE + E_PHIW-E_PHI = E_LER-E_LER(-1);                                                             //  69: GE

    [name = 'Eq 70: GEX']
    E_GEX-E_GY+E_PHIX-E_PHI = E_LEXYN-E_LEXYN(-1);                                                     //  70: GEX

    [name = 'Eq 71: GG']
    E_GG-E_GY+E_LPDP-E_LPDP(-1) = E_LGSN-E_LGSN(-1);                                                        //  71: GG

    [name = 'Eq 72: GI']
    E_GI - E_GK(-1) = E_LIK - E_LIK(-1);                                                               //  72: GI

    [name = 'Eq 73: GIG']
    E_GIG-E_GKG(-1) = E_LIKG-E_LIKG(-1);                                                               //  73: GIG

    [name = 'Eq 74: GIM']
    E_GIM-E_GY+E_PHIM-E_PHI = E_LIMYN-E_LIMYN(-1);                                                     //  74: GIM

    [name = 'Eq 75: GK']
    (E_GY - E_GK + E_PHIPI) = E_LYKPPI - E_LYKPPI(-1);                                                 //  75: GK

    [name = 'Eq 76: GL']
    E_GL = E_LL - E_LL(-1);                                                                            //  76: GL

    [name = 'Eq 77: GTAX']
    E_GTAX-E_GY-E_PHI = log(E_TAXYN)-log(E_TAXYN(-1));                                                 //  77: GTAX

    [name = 'Eq 78: E-GTFPUCAP']
    E_GTFPUCAP = (1-ALPHAE)*E_GUCAP+ALPHAE*E_GTFP;                                                     //  78: E_GTFPUCAP

    [name = 'Eq 79: GTR']
    E_GTR-E_GL-E_WRPHI=log(E_TRW)-log(E_TRW(-1));                                                      //  79: GTR

    [name = 'Eq 80: GUCAP']
    E_GUCAP = log(E_UCAP)-log(E_UCAP(-1));                                                             //  80: GUCAP

    [name = 'Eq 81: GWRY']
    E_GWRY=-E_LYWR+E_LYWR(-1);                                                                         //  81: GWRY

    [name = 'Eq 82: GYPOT']
    E_GY - E_GYPOT = E_LYGAP-E_LYGAP(-1);                                                              //  82: GYPOT

    [name = 'Eq 83: BGYN']
    E_BGYN = exp(E_LBGYN);                                                                             //  83: BGYN

    [name = 'Eq 84: DBGYN']
    E_DBGYN = E_BGYN-E_BGYN(-1);                                                                       //  84: DBGYN

    [name = 'Eq 85: CLCSN']
    E_CLCSN = exp(E_LCLCSN);                                                                           //  85: CLCSN

    [name = 'Eq 86: GSN']
    E_GSN = exp(E_LGSN);                                                                               //  86: GSN

    [name = 'Eq 87: log(TRYN)']
    E_LTRYN = log(E_TRYN);                                                                             //  87: log(TRYN)

    [name = 'Eq 88: PHIC']
    E_PHIC-E_PHI = E_LPCP-E_LPCP(-1);                                                                  //  88: PHIC

    [name = 'Eq 89: PHIM']
    E_PHIM-E_PHI = E_LPMP-E_LPMP(-1);                                                                  //  89: PHIM

    [name = 'Eq 90: PHIX']
    E_PHIX-E_PHI = E_LPXP-E_LPXP(-1);                                                                  //  90: PHIX

    [name = 'Eq 91: YWR']
    -E_WPHI + E_GY + E_PHI = E_LYWR - E_LYWR(-1);                                                      //  91: YWR

    [name = 'Eq 92: EWPHI']
    E_WPHI = E_WRPHI+E_PHI;                                                                            //  92: EWPHI

    [name = 'Eq 93: GYL']
    E_GYL = E_GY+GPOP0;                                                                                //  93: GYL

    [name = 'Eq 94: GCL']
    E_GCL = E_GC+GPOP0;                                                                                //  94: GCL

    [name = 'Eq 95: GIL']
    E_GIL = E_GI+GPOP0;                                                                                //  95: GIL

    [name = 'Eq 96: GGL']
    E_GGL = E_GG+GPOP0;                                                                                //  96: GGL

    [name = 'Eq 97: GEXL']
    E_GEXL = E_GEX+GPOP0+DGEX;                                                                         //  97: GEXL

    [name = 'Eq 98: GIML']
    E_GIML = E_GIM+GPOP0+DGIM;                                                                         //  98: GIML

    [name = 'Eq 99: PHIML']
    E_PHIML = E_PHIM + DGPM;                                                                           //  99: PHIML

    [name = 'Eq 100: PHIXL']
    E_PHIXL = E_PHIX + DGPX;                                                                           //  100: PHIXL

    // ============================================================================
    // Energy block
    // ============================================================================
    // E1: gross-output price (CES of value added and energy; firms buy energy at the retailers' marginal cost)
    [name = 'E1: gross-output price (CES of value added and energy; firms buy energy at the retailers marginal cost)']
    exp((1-SIGEN)*E_LPZP) = (1-SEP) + SEP*exp((1-SIGEN)*E_LMCEN);

    // E2: consumer price (CES of the non-energy final good and energy, with a wedge)
    [name = 'E2: consumer price (CES of the non-energy final good and energy, with a wedge)']
    exp((1-SIGEN)*(E_LPCP-E_ZEPS_PC)) = (1-SCE)*exp((1-SIGEN)*E_LPDP) + SCE*exp((1-SIGEN)*E_LPEP);

    // E3: retail energy price paid by households, same form as equation 27
    [name = 'E3: retail energy price paid by households, same form as equation 27']
    exp(E_LPEP) =
    (1 + E_ZEPS_ETAEN + GAMIFLAG*GAMPEN*( BETAE*(SFPEN*E_PHIEN(1)+(1-SFPEN)*E_PHIEN(-1)-GP0) -E_PHIEN+GP0))*
    exp(E_LMCEN);

    // E4: retail energy inflation
    [name = 'E4: retail energy inflation']
    E_PHIEN-E_PHI = E_LPEP-E_LPEP(-1);

    // E5: marginal cost of energy retailers: imported commodity and gross output in fixed proportions
    [name = 'E5: marginal cost of energy retailers: imported commodity and gross output in fixed proportions']
    exp(E_LMCEN) = ALPHAEN*exp(E_LPEMP) + (1-ALPHAEN)*exp(E_LPZP);

    // E6: import price of energy = real exchange rate times the world real energy price
    [name = 'E6: import price of energy = real exchange rate times the world real energy price']
    E_LPEMP = E_LER + E_ZPEW;

    // E7: world real energy price, AR(2) with two real roots
    [name = 'E7: world real energy price, AR(2) with two real roots']
    E_ZPEW = (RHOPEW1+RHOPEW2)*E_ZPEW(-1) - RHOPEW1*RHOPEW2*E_ZPEW(-2) + E_EPS_PEW;

    // E8: energy consumed by households, nominal share
    [name = 'E8: energy consumed by households, nominal share']
    E_ECSN = SCE*exp((1-SIGEN)*(E_LPEP-E_LPCP+E_ZEPS_PC))*exp(E_LCSN);

    // E9: energy used by firms, nominal share (cost of energy over value added)
    [name = 'E9: energy used by firms, nominal share (cost of energy over value added)']
    E_EPSN = SEP/(1-SEP)*exp((1-SIGEN)*E_LMCEN);

    // E10: energy imports at the border price: ALPHAEN units of the commodity per unit of energy sold to
    //      households (at the retail price) and to firms (at marginal cost)
    [name = 'households (at the retail price) and to firms (at marginal cost)']
    E_EMSN = ALPHAEN*exp(E_LPEMP)*(E_ECSN*exp(-E_LPEP)+E_EPSN*exp(-E_LMCEN));

    // E11: profit of energy retailers: the margin on sales to households
    [name = 'E11: profit of energy retailers: the margin on sales to households']
    E_PROFE = E_ECSN*(1-exp(E_LMCEN-E_LPEP));

    // E11b: margin of exporters, who buy gross output at PZ and sell at the sticky export price PX
    [name = 'E11b: margin of exporters, who buy gross output at PZ and sell at the sticky export price PX']
    E_PROFX = exp(E_LEXYN)*(1-exp(E_LPZP-E_LPXP));

    // E12: accounting check: demand for gross output minus supply, identically zero
    [name = 'E12: accounting check: demand for gross output minus supply, identically zero']
    E_ACCRES = exp(E_LCSN)-E_ECSN+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN)-exp(E_LIMYN)+exp(E_LEXYN)-CORRFLAG*E_PROFX+E_ZEPS_EX
    + (1-ALPHAEN)*exp(E_LPZP)*(E_ECSN*exp(-E_LPEP)+E_EPSN*exp(-E_LMCEN)) - (1+E_EPSN);

    // E13, E14: exogenous processes
    [name = 'E13, E14: exogenous processes']
    E_ZEPS_ETAEN = RHOETAEN*E_ZEPS_ETAEN(-1)+E_EPS_ETAEN;

    [name = 'Equation 117']
    E_ZEPS_PC = RHOPC*E_ZEPS_PC(-1)+E_EPS_PC;

    // ============================================================================
    // Pandemic shocks (white noise, active only in the pandemic window)
    // ============================================================================
    [name = 'Pandemic shocks (white noise, active only in the pandemic window)']
    E_ZFS = E_EPS_FS;

    [name = 'Equation 119']
    E_ZLH = E_EPS_LH;

    // liquidity-constrained households save now and spend in quarters t+2 to t+7
    [name = 'liquidity-constrained households save now and spend in quarters t+2 to t+7']
    E_FSLC = E_ZFS - (E_ZFS(-2)+E_ZFS(-3)+E_ZFS(-4)+E_ZFS(-5)+E_ZFS(-6)+E_ZFS(-7))/6;

    // --- Include the single measurement equations module for the selected country ---
    @#include MEASUREMENT_EQ_FILE
end;

// 7. Analytical steady-state block
// Analytical steady state of QUEST III with the energy block (variant quest3e).
// Translation of the authors' quest1_SteadyState.m (estimation branch: SIMFLAG = 0, DDYN = 1)
// into a Dynare steady_state_model block. Parameters A1E, OMEGE, ISN, GTFP0, GYW0,
// E_EX_R, E_EX_RW and E_EX_INOMW are functions of other parameters and are updated here,
// so that capacity utilisation equals UCAP0 and employment equals L0 in steady state.

steady_state_model;

// --- parameters implied by the steady state
E_EX_R     = 1/BETAE-1;
E_EX_RW    = E_EX_R;
E_EX_INOMW = E_EX_RW + GPW0;
GTFP0      = (ALPHAE+ALPHAGE-1)/ALPHAE*GY0-(2-ALPHAE-ALPHAGE)/ALPHAE*GPCPI0;
GYW0       = GY0;
DELTAKE    = DELTAE+GPOP0;
DELTAKGE   = DELTAGE+GPOP0;

// --- growth rates
E_ETA    = 1-TAUE;
E_GC     = GY0;
E_GCL    = GY0+GPOP0;
E_GCLC   = GY0;
E_GCNLC  = GY0;
E_GE     = GP0-GPW0;
E_GEX    = GY0;
E_GEXL   = GY0+GPOP0+DGEX;
E_GG     = GY0;
E_GGL    = GY0+GPOP0;
E_GI     = GY0+GPCPI0;
E_GIG    = E_GI;
E_GIL    = GY0+GPCPI0+GPOP0;
E_GIM    = GY0;
E_GIML   = GY0+GPOP0+DGIM;
E_GK     = E_GI;
E_GKG    = E_GI;
E_GL     = 0;
E_GTFP   = GTFP0;
E_GTFPUCAP = ALPHAE*E_GTFP;
E_GUC    = 0;
E_GUCAP  = 0;
E_GWRY   = 0;
E_GY     = GY0;
E_GYL    = GY0+GPOP0;
E_GTAX   = GY0+GP0;
E_GTR    = GY0;
E_GYPOT  = GY0;
E_GYW    = GYW0;

// --- interest rates, external position
E_INOM   = E_EX_R+GP0;
E_INOMW  = E_EX_INOMW;
E_LOL    = LOL;
E_BWRY   = (E_EX_RW-E_EX_R)/RPREME;
TBYN     = (-E_INOM+GPOP0+GP0+GY0)*E_BWRY;
E_TBYN   = TBYN;
E_LYWY   = LYWY0;

// --- capital
E_LIK    = log(DELTAKE+GY0+GPCPI0);
E_LIKG   = log(DELTAKGE+GY0+GPCPI0);
IK       = DELTAKE+GY0+GPCPI0;
YKN      = (E_EX_R+RPREMK+DELTAE)/(1-TP)/(1-TAUE)/(1-ALPHAE);
E_LYKPPI = log(YKN);
ISN      = IK/YKN;

// --- demand shares (before prices: the energy shares need CSN)
E_LIGSN  = log(IGSN);
E_LGSN   = log(GSN);
E_LISN   = log(ISN);
CSN      = 1-(IGSN+GSN+ISN+TBYN);
E_LCSN   = log(CSN);
E_LBGYN  = log(BGTAR);

// --- energy block: energy sales are the import bill EMSN0 over the commodity cost share ALPHAEN;
//     households' part follows from their energy share SCE (national accounts); firms use the rest
//     (SEP is a parameter updated here; it must come out positive)
ENSN0    = EMSN0/ALPHAEN;
ECSN0    = SCE*CSN;
EPSN0    = ENSN0-ECSN0;
SEP      = EPSN0/(1+EPSN0);

// --- labour, relative prices, trade (all relative prices equal one because E_LER = 0)
E_LL     = log(L0);
E_LL0    = log(L0);
E_LER    = 0;
E_ZPEW   = 0;
E_LPEMP  = E_LER+E_ZPEW;
E_LPEP   = 0;
E_LPZP   = 0;
E_LMCEN  = 0;
E_LPMP   = ALPHAX*E_LER;
PMP      = exp(E_LPMP);
PDP      = (SE*exp(E_LPZP)^(1-SIGIME)+(1-SE)*PMP^(1-SIGIME))^(1/(1-SIGIME));
E_LPDP   = log(PDP);
E_LPCP   = log((1-SCE)*exp((1-SIGEN)*E_LPDP)+SCE*exp((1-SIGEN)*E_LPEP))/(1-SIGEN);
E_LPXP   = E_LPZP;
IMYN     = (1-SE)*exp(E_LPDP-E_LPMP)^(SIGIME-1)*(1-TBYN-ECSN0);
E_LIMYN  = log(IMYN);
EXBASE   = (1-SE)*exp(E_LER*(ALPHAX*SE))^SIGEXE*exp(E_LYWY)^ALPHAX;
EXYN     = TBYN+IMYN+EMSN0;
EXSCALE  = EXYN/EXBASE;
E_LEXYN  = log(EXYN);

// --- wages, taxes, transfers
YWR      = 1/((1-TAUE)*ALPHAE/L0*(1+E_LOL));
E_LYWR   = log(YWR);
E_TW     = TW0;
E_TRW    = TRSN;
E_WS     = exp(E_LL-E_LYWR);
E_TAXYN  = (E_INOM-GP0-GY0-GPOP0)*BGTAR+IGSN+GSN+TRSN*E_WS
           -(E_TW+SSC)*L0/YWR-TP*(1-L0/YWR)-TVAT*CSN;

// --- consumption of liquidity-constrained (k) and Ricardian (i) households
CLCSN    = ((1-E_TW-SSC)*L0/YWR+TRSN*E_WS-E_TAXYN)/(1+TVAT);
E_LCLCSN = log(CLCSN);
CNLCSN   = (CSN-CLCSN*SLC*SLCFLAG)/(1-SLC*SLCFLAG);
E_LCNLCSN = log(CNLCSN);

// --- utility: OMEGE is pinned down so that employment equals L0
UCTERM   = ((1-SLCFLAG*SLC)*(CNLCSN*(1-HABE))^(-SIGC)+SLCFLAG*SLC*CLCSN^(-SIGC))
           /((1-SLCFLAG*SLC)*(CNLCSN*(1-HABE))^(1-SIGC)+SLCFLAG*SLC*CLCSN^(1-SIGC));
AAUX     = (THETAE-1)/THETAE*(1-E_TW-SSC)/(1+TVAT)*E_WS*UCTERM/L0;
OMEGE    = AAUX/(KAPPAE*(L0*(1-HABLE))^(KAPPAE-1)+AAUX*(L0*(1-HABLE))^KAPPAE);
LEIS     = 1-OMEGE*(L0*(1-HABLE))^KAPPAE;
E_LUCYN  = log((CNLCSN*(1-HABE))^(-SIGC)*LEIS^(1-SIGC));
E_LUCLCYN = log(CLCSN^(-SIGC)*LEIS^(1-SIGC));
E_VL     = (CNLCSN*(1-HABE))^(1-SIGC)*LEIS^(-SIGC)*KAPPAE*OMEGE*(L0*(1-HABLE))^(KAPPAE-1);
E_VLLC   = CLCSN^(1-SIGC)*LEIS^(-SIGC)*KAPPAE*OMEGE*(L0*(1-HABLE))^(KAPPAE-1);

// --- remaining definitions
E_LYGAP  = 0;
E_LCY    = E_LCSN-E_LPCP;
E_LGY    = E_LGSN-E_LPDP;
E_LWS    = log(E_WS);
E_CLCSN  = CLCSN;
E_TRYN   = E_TRW*exp(E_LL-E_LYWR);
E_LTRYN  = log(E_TRYN);
E_TRTAXYN = E_TRYN-E_TAXYN;
E_BGYN   = BGTAR;
E_DBGYN  = 0;
E_GSN    = GSN;
E_WSW    = (1-E_TW-SSC)*E_WS;
E_MRY    = (1+E_INOM)^(-ZETE);
E_PHI    = GP0;
E_PHIC   = GP0;
E_PHIPI  = GPCPI0;
E_PHIM   = GP0;
E_PHIML  = GP0+DGPM;
E_PHIW   = GPW0;
E_PHIX   = GP0;
E_PHIXL  = GP0+DGPX;
E_Q      = 1;
E_R      = E_EX_R;
E_UCAP   = UCAP0;
E_UCAP0  = UCAP0;
E_WPHI   = GP0+GY0;
E_WRPHI  = GY0;
E_ZPHIT  = GP0;

// --- exogenous processes
E_ZEPS_C = 0;
E_ZEPS_ETA = 0;
E_ZEPS_ETAM = 0;
E_ZEPS_ETAX = 0;
E_ZEPS_EX = 0;
E_ZEPS_G = 0;
E_ZEPS_IG = 0;
E_ZEPS_L = 0;
E_ZEPS_M = 0;
E_ZEPS_PPI = 0;
E_ZEPS_RPREME = 0;
E_ZEPS_RPREMK = 0;
E_ZEPS_TR = 0;
E_ZEPS_W = 0;

// --- A1E is pinned down so that capacity utilisation equals UCAP0
A1E      = (1-TAUE)*(1-ALPHAE)*exp(E_LYKPPI)/UCAP0;

// --- energy block, pandemic shocks, observed counterparts
E_PHIEN  = GP0;
E_ECSN   = ECSN0;
E_EPSN   = EPSN0;
E_EMSN   = EMSN0;
E_PROFE  = 0;
E_PROFX  = 0;
E_ACCRES = 0;
E_ZEPS_ETAEN = 0;
E_ZEPS_PC = 0;
E_ZFS    = 0;
E_ZLH    = 0;
E_FSLC   = 0;
E_ZTRLC  = 0;
O_LPMP   = (1-WEMO)*E_LPMP+WEMO*E_LPEMP;
O_LPXP   = (1-WEXO)*E_LPXP+WEXO*E_LPEMP;
O_PHIEN  = E_PHIEN+DGPEN;

end;


// 8. Include EXACTLY ONE shocks file for the selected country
@#include SHOCKS_FILE

// 9. Generate LaTeX documentation for PDF compilation
write_latex_original_model;
write_latex_static_model;
write_latex_dynamic_model;

// 10. Steady state, Blanchard-Kahn check, and stochastic simulation
steady;
check;
stoch_simul(order=1, irf=40, nograph) E_GY E_GC E_GI E_PHI E_PHIC E_PHIEN E_INOM E_R E_LYGAP E_LL E_WRPHI E_TBYN E_LER E_LPEMP E_EMSN E_PROFE;
