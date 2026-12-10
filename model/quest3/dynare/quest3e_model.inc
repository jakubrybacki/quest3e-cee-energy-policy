model;

exp(E_LUCYN) = exp(E_ZEPS_C)*(exp(E_LCNLCSN)*((1+E_ZFS/exp(E_LCNLCSN))-HABE*(1+E_ZFS(-1)/exp(E_LCNLCSN(-1)))/(1+E_GCNLC-GY0)))^(-SIGC)*
    (1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(1-SIGC);                       //   1: EUC

exp(E_LUCLCYN) = (exp(E_LCLCSN)+E_FSLC)^(-SIGC)*
    (1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(1-SIGC);                       //   2: EUCLC

E_VL = exp(E_ZEPS_C)*(exp(E_LCNLCSN)*((1+E_ZFS/exp(E_LCNLCSN))-HABE*(1+E_ZFS(-1)/exp(E_LCNLCSN(-1)))/(1+E_GCNLC-GY0)))^(1-SIGC)
    *(1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(-SIGC)
    *KAPPAE*OMEGE*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^(KAPPAE-1)*exp(E_ZEPS_L)*exp(-CORRFLAG*E_ZLH);                        //   3: EVL

E_VLLC = (exp(E_LCLCSN)+E_FSLC)^(1-SIGC)
    *(1-OMEGE*exp(E_ZEPS_L)*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^KAPPAE)^(-SIGC)
    *KAPPAE*OMEGE*(exp(E_LL-CORRFLAG*E_ZLH)-HABLE*exp(E_LL(-1)-CORRFLAG*E_ZLH(-1)))^(KAPPAE-1)*exp(E_ZEPS_L)*exp(-CORRFLAG*E_ZLH);                        //   4: EVL

1/BETAE-1 = E_GUC(1) + E_INOM - E_PHIC(1);                                                         //   5: EC

E_LUCYN-E_LUCYN(-1) = E_GUC + SIGC*(E_GY-GY0 - E_PHIC + E_PHI);                                    //   6: ELAM

(1+TVAT)*(exp(E_LCLCSN)+E_FSLC) = (1-E_TW-SSC)*E_WS + E_TRW*E_WS + E_ZTRLC - E_TAXYN;                       //   7: CLC

E_WS = exp(E_LL-E_LYWR);                                                                           //   8: WS

exp(E_LCSN)=SLCFLAG*SLC*exp(E_LCLCSN)+(1-SLCFLAG*SLC)*exp(E_LCNLCSN);                              //   9: EC

//(1+TVAT)*((1-SLC)*E_VL+SLC*E_VLLC )/((1-SLC)*exp(E_LUCYN)+SLC*exp(E_LUCLCYN)) =
(1+TVAT)*(((1-SLC)*E_VL+SLC*E_VLLC )/((1-SLC)*exp(E_LUCYN)+SLC*exp(E_LUCLCYN)))^(1-WRLAG)*((1-E_TW-SSC)/(1+TVAT)*(THETAE-1)/THETAE/exp(E_LYWR(-1))/(1+E_GY-GY0))^WRLAG =
   ((THETAE-1)/THETAE/exp(E_LYWR)*(1-E_TW-SSC)+GAMIFLAG*GAMWE/THETAE/exp(E_LYWR)*((E_WPHI-GP0-GY0)-(1-SFWE)*(E_PHI(-1)-GP0)))-
   BETAE*GAMIFLAG*GAMWE/THETAE/exp(E_LYWR)*((E_WPHI(1)-GP0-GY0)-(1-SFWE)*(E_PHI-GP0));             //  10: EW

(1+E_ZEPS_W)/(exp(E_LYWR)) = E_ETA*ALPHAE/exp(E_LL-E_ZLH)*(1+E_LOL) - 1/(exp(E_LYWR))*GAMLE*(E_LL-E_LL(-1)) +
           1/(exp(E_LYWR(+1)))*(1+E_GY(+1)-GY0)*GAMLE/(1+E_R)*(E_LL(+1)-E_LL);                     //  11: EL

GAMIE*(exp(E_LIK)-(DELTAE +GPOP0+GY0+GPCPI0)) + GAMI2E*(E_GI-GY0-GPCPI0)
        - GAMI2E/(1+E_INOM)*(E_GI(+1)-GY0-GPCPI0) = E_Q-1;                                         //  12: ENU

E_ETA*(1-TP)*(1-ALPHAE)*(exp(E_LYKPPI)) =
    E_Q-(1-E_R-DELTAE-RPREMK-E_ZEPS_RPREMK-E_PHIPI(+1)+GPCPI0)*E_Q(1) +
    (A1E*(E_UCAP-UCAP0)+A2E*(E_UCAP-UCAP0)^2)*(1-TP);                                              //  13: ERK

(E_ETA*(1-ALPHAE)*(exp(E_LYKPPI) ) ) =
        (A1E+2*A2E*(E_UCAP-UCAP0))*E_UCAP;                                                         //  14: EK

E_ETA = 1 - (TAUE+E_ZEPS_ETA) -
     GAMIFLAG*GAMPE*(BETAE*(SFPE*E_PHI(1)+(1-SFPE)*E_PHI(-1)-GP0)- (E_PHI-GP0));                   //  15: EETA

E_MRY = (1+E_INOM)^(-ZETE);                                                                        //  16: EM

E_GK-(GY0+GPCPI0) = exp(E_LIK) -(DELTAE +GPOP0+GY0+GPCPI0);                                        //  17: EI

E_GKG-(GY0+GPCPI0)= exp(E_LIKG)-(DELTAGE+GPOP0+GY0+GPCPI0);                                        //  18: EIG

E_LISN = -E_LYKPPI+E_LIK+GY0+GPCPI0-E_GK;                                                          //  19: ISN

E_GY = (1-ALPHAE)*(E_GK+E_GUCAP) +  ALPHAE*(E_GTFP + (E_GL-E_ZLH+E_ZLH(-1))*(1+LOL)) + E_GKG*(1-ALPHAGE);            //  20: EY

E_R = E_INOM-E_PHI(1);                                                                             //  21: EINOM

E_LYGAP = (1-ALPHAE)*(log(E_UCAP)-log(E_UCAP0))+ALPHAE*(E_LL-E_LL0);                               //  22: EYGAP

E_LL0 = RHOL0*E_LL0(-1) + (1-RHOL0)*E_LL;                                                          //  23: L0

E_UCAP0 = RHOUCAP0*E_UCAP0(-1) + (1-RHOUCAP0)*E_UCAP;                                              //  24: UCAP0

(1-MUFLAG)*(E_INOM - (ILAGE*E_INOM(-1)+(1-ILAGE)*((1/BETAE-1) + E_ZPHIT + TINFE*(E_PHIC-E_ZPHIT) + TYE1*E_LYGAP(-1))
              + TYE2*(E_LYGAP-E_LYGAP(-1)) + E_ZEPS_M))
  + MUFLAG*(E_INOM - (E_INOMW - RPREME*E_BWRY)) = 0;                                               //  25: ETAYLOR

exp(E_LPDP) = (SE*exp(E_LPZP)^(1-SIGIME)+(1-SE)*(exp(E_LPMP))^(1-SIGIME))^(1/(1-SIGIME));                                 //  26: EPCP

exp(E_LPMP) =
  (1 + E_ZEPS_ETAM + GAMIFLAG*GAMPME*( BETAE*(SFPME*E_PHIM(1)+(1-SFPME)*E_PHIM(-1)-GP0) -E_PHIM+GP0))*
   exp(E_LER)^ALPHAX;                                                                              //  27: EPX

exp(E_LPXP) = exp(E_LPZP)*
  (1 + E_ZEPS_ETAX + GAMIFLAG*GAMPXE*( BETAE*(SFPXE*E_PHIX(1)+(1-SFPXE)*E_PHIX(-1)-GP0) -E_PHIX+GP0));   //  28: EPX

1 + E_PROFE + CORRFLAG*E_PROFX = exp(E_LCSN)+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN)+E_TBYN;                                       //  29: EQ

E_TBYN = exp(E_LEXYN)-exp(E_LIMYN)-E_EMSN + E_ZEPS_EX;                                                    //  30: TB

//exp(E_LIMYN) = (1-SE)*(exp(E_LPCP-E_LPMP))^(SIGIME-1)*(exp(E_LCSN)+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN));  //  31: IM

//exp(E_LEXYN) = (1-SE)*exp(E_LER*(ALPHAX*SE)-E_LPXP)^SIGEXE*exp(E_LPXP)*exp(E_LYWY)^ALPHAX;               //  32: EX

exp(E_LIMYN) = (1-SE)*(exp(RHOPCPM*(E_LPDP(-1)-E_LPMP(-1)) + (1-RHOPCPM)*(E_LPDP-E_LPMP)))^SIGIME*
     exp(E_LPMP-E_LPDP)*(exp(E_LCSN)-E_ECSN+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN));                        //  31: IM

exp(E_LEXYN) = EXSCALE*(1-SE)*
    exp(RHOPWPX*(E_LER(-1)*(ALPHAX*SE)-E_LPXP(-1))+(1-RHOPWPX)*(E_LER*(ALPHAX*SE)-E_LPXP))^SIGEXE*
    exp(E_LPXP)*exp(E_LYWY)^ALPHAX;                                                                //  32: EX

(1-MUFLAG)*(E_INOM - (E_INOMW + E_GE(+1) - RPREME*E_BWRY + E_ZEPS_RPREME))
  + MUFLAG*(E_GE - E_ZEPS_RPREME) = 0;                                                             //  33: EE

E_BWRY = (1+E_INOM-E_PHI(+1)-E_GY-GPOP0)*E_BWRY(-1) + E_TBYN;                                      //  34: ECA

exp(E_LBGYN) = (1+CORRFLAG*(E_INOM(-1)-E_PHI)+(1-CORRFLAG)*E_R-E_GY-GPOP0)*exp(E_LBGYN(-1))+exp(E_LGSN) + exp(E_LIGSN) + E_TRW*exp(E_LL-E_LYWR) + SLCFLAG*SLC*E_ZTRLC
     -(E_TW+SSC)*E_WS -TP*(1-E_WS+CORRFLAG*(E_PROFE+E_PROFX)) -TVAT*exp(E_LCSN)-E_TAXYN;                                     //  35: BG

E_GG-GY0 = GSLAG*(E_GG(-1)-GY0) + GFLAG*GVECM*(E_LGSN(-1)-log(GSN)) +
    GFLAG*G1E*(E_LYGAP-E_LYGAP(-1)) + GFLAG*GEXOFLAG*E_ZEPS_G + (1-GFLAG)*(E_ZEPS_G-E_ZEPS_G(-1)); //  36: G

E_GIG-GY0-GPCPI0 = IGSLAG*(E_GIG(-1)-GY0-GPCPI0) + IGFLAG*IGVECM*(E_LIGSN(-1)-log(IGSN)) +
    IGFLAG*IG1E*(E_LYGAP-E_LYGAP(-1)) + IGFLAG*IGEXOFLAG*E_ZEPS_IG + (1-IGFLAG)*(E_ZEPS_IG-E_ZEPS_IG(-1)); // 37: IG

E_GIG-E_GI = E_LIGSN-E_LISN-E_LIGSN(-1)+E_LISN(-1);                                                //  38: IGSN

E_TRW = TRSN + TRFLAG*(TR1E*(1-exp(E_LL)-(1-L0)))  + E_ZEPS_TR;                                    //  39: ETRS

E_TAXYN-E_TAXYN(-1) = BGADJ1*(exp(E_LBGYN(-1))-BGTAR)+BGADJ2*(exp(E_LBGYN)-exp(E_LBGYN(-1)));      //  40: TAX

E_TW=TW0*(1+TW1*TWFLAG*E_LYGAP);                                                                   //  41: TW

E_TRYN = E_TRW*exp(E_LL-E_LYWR) + SLCFLAG*SLC*E_ZTRLC;                                             //  42: TRYN

E_TRTAXYN = E_TRW*exp(E_LL-E_LYWR) + SLCFLAG*SLC*E_ZTRLC - E_TAXYN;                                //  43: TRTAXYN

E_WSW = (1-E_TW-SSC)*E_WS;                                                                         //  44: WSW

E_INOMW = (1-RII)*E_EX_INOMW + RII*E_INOMW(-1)
        + RIP*(E_PHIW(-1)-GPW0) + RIX*(E_GYW(-1)-GYW0) + E_EPS_INOMW;                              //  45 INOMW (VAR)

E_PHIW-GPW0  = RPI*(E_INOMW(-1) - E_EX_INOMW)
        + RPP*(E_PHIW(-1)-GPW0) + RPX*(E_GYW(-1)-GYW0) + E_EPS_PW;                                 //  46: PHIW (VAR)

E_GYW-GYW0    = RXI*(E_INOMW(-1) - E_EX_INOMW)
        + RXP*(E_PHIW(-1)-GPW0) + RXX*(E_GYW(-1)-GYW0) + RXY*(E_LYWY(-1)-LYWY0) + E_EPS_YW;        //  47: GYW (VECM)

E_LYWY-E_LYWY(-1)=E_GYW-E_GY;                                                                      //  48: YWY

// EXOGENOUS

(E_GTFP -GTFP0) = E_EPS_Y;                                                                         // 49: ETFP

E_LOL-LOL = RHOLOL*(E_LOL(-1)-LOL)+E_EPS_LOL;                                                      // 49b: E_LOL

E_PHIPI = GPCPI0 + E_ZEPS_PPI - (E_LPZP-E_LPZP(-1));                                                                     // 50: PHIPI

E_ZEPS_C = RHOCE*E_ZEPS_C(-1)+E_EPS_C;                                                             // 51: E_ZEPS_C

E_ZEPS_ETA = RHOETA*E_ZEPS_ETA(-1)+E_EPS_ETA;                                                      // 52: E_ZEPS_ETA

E_ZEPS_ETAM = RHOETAM*E_ZEPS_ETAM(-1)+E_EPS_ETAM;                                                  // 53: E_ZEPS_ETAM

E_ZEPS_ETAX = RHOETAX*E_ZEPS_ETAX(-1)+E_EPS_ETAX;                                                  // 54: E_ZEPS_ETAX

E_ZEPS_EX = RHOEXE*E_ZEPS_EX(-1)+E_EPS_EX;                                                         // 55: E_ZEPS_EX

E_ZEPS_G = RHOGE*E_ZEPS_G(-1) + E_EPS_G;                                                           // 56: ZEPS_G

E_ZEPS_IG = RHOIG*E_ZEPS_IG(-1) + IGEXOFLAG*E_EPS_IG;                                              // 57: ZEPS_IG

E_ZEPS_L = RHOLE*E_ZEPS_L(-1)+E_EPS_L;                                                             // 58: E_ZEPS_L

E_ZEPS_M = E_EPS_M;                                                                                // 59: E_ZEPS_M

E_ZEPS_PPI = RHOPPI1*E_ZEPS_PPI(-1)+RHOPPI2*E_ZEPS_PPI(-2)+RHOPPI3*E_ZEPS_PPI(-3)+RHOPPI4*E_ZEPS_PPI(-4)+E_EPS_PPI;  //  60: ZEPS_PPI

E_ZEPS_RPREME = RHORPE*E_ZEPS_RPREME(-1)+E_EPS_RPREME;                                             //  61: E_ZEPS_RPREME

E_ZEPS_RPREMK = RHORPK*E_ZEPS_RPREMK(-1)+E_EPS_RPREMK;                                             //  62: E_ZEPS_RPREMK

E_ZEPS_W = E_EPS_W;                                                                                //  63: E_ZEPS_W

E_ZEPS_TR = RHOTR*E_ZEPS_TR(-1)+TREXOFLAG*E_EPS_TR;                                                //  64: ZEPS_TR

E_ZTRLC = RHOTR*E_ZTRLC(-1) + E_EPS_TRLC;                                                          //  64b: ZTRLC

E_ZPHIT-GP0 = 0; //INFLAGE*(E_ZPHIT(-1)-GP0); // + E_EPS_INF;                                      //  65: ZPHIT

// IDENTITIES

E_GC-E_GY+E_PHIC-E_PHI = E_LCSN-E_LCSN(-1);                                                        //  66: GC

E_GCLC-E_GY+E_PHIC-E_PHI = E_LCLCSN-E_LCLCSN(-1);                                                  //  67: GC

E_GCNLC-E_GY+E_PHIC-E_PHI = E_LCNLCSN-E_LCNLCSN(-1);                                               //  68: GC

E_GE + E_PHIW-E_PHI = E_LER-E_LER(-1);                                                             //  69: GE

E_GEX-E_GY+E_PHIX-E_PHI = E_LEXYN-E_LEXYN(-1);                                                     //  70: GEX

E_GG-E_GY+E_LPDP-E_LPDP(-1) = E_LGSN-E_LGSN(-1);                                                        //  71: GG

E_GI - E_GK(-1) = E_LIK - E_LIK(-1);                                                               //  72: GI

E_GIG-E_GKG(-1) = E_LIKG-E_LIKG(-1);                                                               //  73: GIG

E_GIM-E_GY+E_PHIM-E_PHI = E_LIMYN-E_LIMYN(-1);                                                     //  74: GIM

(E_GY - E_GK + E_PHIPI) = E_LYKPPI - E_LYKPPI(-1);                                                 //  75: GK

E_GL = E_LL - E_LL(-1);                                                                            //  76: GL

E_GTAX-E_GY-E_PHI = log(E_TAXYN)-log(E_TAXYN(-1));                                                 //  77: GTAX

E_GTFPUCAP = (1-ALPHAE)*E_GUCAP+ALPHAE*E_GTFP;                                                     //  78: E_GTFPUCAP

E_GTR-E_GL-E_WRPHI=log(E_TRW)-log(E_TRW(-1));                                                      //  79: GTR

E_GUCAP = log(E_UCAP)-log(E_UCAP(-1));                                                             //  80: GUCAP

E_GWRY=-E_LYWR+E_LYWR(-1);                                                                         //  81: GWRY

E_GY - E_GYPOT = E_LYGAP-E_LYGAP(-1);                                                              //  82: GYPOT

E_BGYN = exp(E_LBGYN);                                                                             //  83: BGYN

E_DBGYN = E_BGYN-E_BGYN(-1);                                                                       //  84: DBGYN

E_CLCSN = exp(E_LCLCSN);                                                                           //  85: CLCSN

E_GSN = exp(E_LGSN);                                                                               //  86: GSN

E_LTRYN = log(E_TRYN);                                                                             //  87: log(TRYN)

E_PHIC-E_PHI = E_LPCP-E_LPCP(-1);                                                                  //  88: PHIC

E_PHIM-E_PHI = E_LPMP-E_LPMP(-1);                                                                  //  89: PHIM

E_PHIX-E_PHI = E_LPXP-E_LPXP(-1);                                                                  //  90: PHIX

-E_WPHI + E_GY + E_PHI = E_LYWR - E_LYWR(-1);                                                      //  91: YWR

E_WPHI = E_WRPHI+E_PHI;                                                                            //  92: EWPHI

E_GYL = E_GY+GPOP0;                                                                                //  93: GYL

E_GCL = E_GC+GPOP0;                                                                                //  94: GCL

E_GIL = E_GI+GPOP0;                                                                                //  95: GIL

E_GGL = E_GG+GPOP0;                                                                                //  96: GGL

E_GEXL = E_GEX+GPOP0+DGEX;                                                                         //  97: GEXL

E_GIML = E_GIM+GPOP0+DGIM;                                                                         //  98: GIML

E_PHIML = E_PHIM + DGPM;                                                                           //  99: PHIML

E_PHIXL = E_PHIX + DGPX;                                                                           //  100: PHIXL

E_LCY = E_LCSN - E_LPCP;

E_LGY = E_LGSN - E_LPDP;

E_LWS = E_LL-E_LYWR;

// ============================================================================
// Energy block
// ============================================================================

// E1: gross-output price (CES of value added and energy; firms buy energy at the retailers' marginal cost)
exp((1-SIGEN)*E_LPZP) = (1-SEP) + SEP*exp((1-SIGEN)*E_LMCEN);

// E2: consumer price (CES of the non-energy final good and energy, with a wedge)
exp((1-SIGEN)*(E_LPCP-E_ZEPS_PC)) = (1-SCE)*exp((1-SIGEN)*E_LPDP) + SCE*exp((1-SIGEN)*E_LPEP);

// E3: retail energy price paid by households, same form as equation 27
exp(E_LPEP) =
  (1 + E_ZEPS_ETAEN + GAMIFLAG*GAMPEN*( BETAE*(SFPEN*E_PHIEN(1)+(1-SFPEN)*E_PHIEN(-1)-GP0) -E_PHIEN+GP0))*
   exp(E_LMCEN);

// E4: retail energy inflation
E_PHIEN-E_PHI = E_LPEP-E_LPEP(-1);

// E5: marginal cost of energy retailers: imported commodity and gross output in fixed proportions
exp(E_LMCEN) = ALPHAEN*exp(E_LPEMP) + (1-ALPHAEN)*exp(E_LPZP);

// E6: import price of energy = real exchange rate times the world real energy price
E_LPEMP = E_LER + E_ZPEW;

// E7: world real energy price, AR(2) with two real roots
E_ZPEW = (RHOPEW1+RHOPEW2)*E_ZPEW(-1) - RHOPEW1*RHOPEW2*E_ZPEW(-2) + E_EPS_PEW;

// E8: energy consumed by households, nominal share
E_ECSN = SCE*exp((1-SIGEN)*(E_LPEP-E_LPCP+E_ZEPS_PC))*exp(E_LCSN);

// E9: energy used by firms, nominal share (cost of energy over value added)
E_EPSN = SEP/(1-SEP)*exp((1-SIGEN)*E_LMCEN);

// E10: energy imports at the border price: ALPHAEN units of the commodity per unit of energy sold to
//      households (at the retail price) and to firms (at marginal cost)
E_EMSN = ALPHAEN*exp(E_LPEMP)*(E_ECSN*exp(-E_LPEP)+E_EPSN*exp(-E_LMCEN));

// E11: profit of energy retailers: the margin on sales to households
E_PROFE = E_ECSN*(1-exp(E_LMCEN-E_LPEP));

// E11b: margin of exporters, who buy gross output at PZ and sell at the sticky export price PX
E_PROFX = exp(E_LEXYN)*(1-exp(E_LPZP-E_LPXP));

// E12: accounting check: demand for gross output minus supply, identically zero
E_ACCRES = exp(E_LCSN)-E_ECSN+exp(E_LISN)+exp(E_LIGSN)+exp(E_LGSN)-exp(E_LIMYN)+exp(E_LEXYN)-CORRFLAG*E_PROFX+E_ZEPS_EX
     + (1-ALPHAEN)*exp(E_LPZP)*(E_ECSN*exp(-E_LPEP)+E_EPSN*exp(-E_LMCEN)) - (1+E_EPSN);

// E13, E14: exogenous processes
E_ZEPS_ETAEN = RHOETAEN*E_ZEPS_ETAEN(-1)+E_EPS_ETAEN;
E_ZEPS_PC = RHOPC*E_ZEPS_PC(-1)+E_EPS_PC;

// ============================================================================
// Pandemic shocks (white noise, active only in the pandemic window)
// ============================================================================

E_ZFS = E_EPS_FS;
E_ZLH = E_EPS_LH;
// liquidity-constrained households save now and spend in quarters t+2 to t+7
E_FSLC = E_ZFS - (E_ZFS(-2)+E_ZFS(-3)+E_ZFS(-4)+E_ZFS(-5)+E_ZFS(-6)+E_ZFS(-7))/6;

// ============================================================================
// Observed counterparts
// ============================================================================

// the import and export deflators of the national accounts contain energy products
O_LPMP  = (1-WEMO)*E_LPMP + WEMO*E_LPEMP;
O_LPXP  = (1-WEXO)*E_LPXP + WEXO*E_LPEMP;
// HICP energy drifts relative to the border price (taxes, network charges)
O_PHIEN = E_PHIEN + DGPEN;

end;
