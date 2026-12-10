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
