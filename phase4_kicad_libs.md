# PHASE 4 - KICAD PROJECT SETUP AND LIBRARY MAPPING
100 W MPPT solar charge controller - LM5116 buck, 18-30 V in, 12 V nominal / 14.4 V max out, 8 A max

Scope: project setup + complete BOM symbol/footprint audit against installed KiCad libraries.
NO schematic connectivity, NO project-local symbols/footprints, NO ERC of a real circuit was generated.

## 1. PROJECT SETUP

- KiCad CLI: `kicad-cli` 10.0.9 (reported by `kicad-cli --version`).
- Project files created in this directory:
  - `/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_pro`
  - `/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_sch` (blank placeholder sheet, title block only, no components/nets)
- Prepared empty directory: `/home/testuser/projects/mppt_100w_controller/libraries/` for project-local generated `.kicad_sym` / `.pretty` libraries (nothing generated yet).
- Placeholder-sheet validation only: `kicad-cli sch erc --format json -o verification/project_setup_erc.json mppt_100w_controller.kicad_sch` -> 0 violations on the empty sheet (4 default-ignored checks listed in the report); `kicad-cli sch export svg` -> `verification/project_setup_svg/mppt_100w_controller.svg`. This confirms the project opens; it is NOT circuit ERC.
- Not created: `.kicad_pcb`, footprints, netlist, power symbols, project-local `sym-lib-table` / `fp-lib-table` (deferred until library generation/schematic stage; KiCad 10 keeps global lib tables in user config).

## 2. INSTALLED LIBRARY SEARCH SCOPE

- Symbols searched: `/usr/share/kicad/symbols` - 223 symbol libraries, 46,946 top-level symbol names.
- Footprints searched: `/usr/share/kicad/footprints` - 155 libraries, 15,472 footprints.
- `kicad_library_find` exact lookups run for LM5116 / LM5116MHX, LM74700, TPS25983, STM32G431CBTx, LM5164, TPS7A20, REF3030, INA240, BAT54S. Additional symbol/footprint names were scanned directly in the installed libraries and candidate pin/pad maps were read from the `.kicad_sym` / `.kicad_mod` files.
- Datasheet checks used for footprint decisions: TI SLVSHH5C (TPS25983, RGE0024M land pattern), TI SNVS499I (LM5116, PWP0020A), TI SNVSAU4D (LM5164, DDA0008B), TI SLPS488B (CSD18540Q5B), Infineon BSC070N10NS5 Rev 2.3 (PG-TDSON-8 Figure 3), Vishay Doc 30099 (WSL3637), KEMET A4071_A767, Panasonic SVPF F12 land pattern, Littelfuse FLR PCB holder.

## 3. BOM SUMMARY

- BOM line items collected from phase 1, phase 2 and phase 3: **143** grouped lines (unique reference/group entries).
- Total physical components counted (sum of QTY, including DNP parts and off-board fuse/NTC): **163**.
- Phase 3 additions that fill phase-1 gaps are included: U1 support (R_COMP/C_COMP/C_HF, C_UVLO, D4, R_EN1/2/3, C_UVLO1, R_DAC/C_DAC/R_INJ, etc.), U8/U9/U10 aux power, U6 current amp, dividers/clamps and connectors J3/J4/J5.
- Recommended test points (12, phase 3 section 9.4) are NOT in the BOM tables and are listed separately in section 6; they are optional.
- DNP parts: R_SNUB, C_SNUB, R_PWM_ALT. Off-board / non-PCB: F1 (fuse inserted in XF1), NTC probe (cabled to J3). J1/J2 are unselected connectors.

Status legend:
- **EXACT**: installed symbol/footprint matches the part and verified pin/pad map.
- **GENERIC**: installed generic symbol or family symbol with verified pin/pad map; exact MPN goes in Value.
- **CANDIDATE**: installed footprint exists with matching package/pad numbering but geometry differs from the vendor drawing; verify or generate exact footprint.
- **MISSING**: no usable installed symbol/footprint - must be generated into project-local libraries.
- **TBD / CONFLICT**: unresolved user decision (connector choice, BAT54 package conflict).
- **OFF-BOARD / N/A**: no PCB footprint by design.

## 4. COMPLETE SYMBOL / FOOTPRINT MAPPING TABLE


### Phase 1 - power stage

| # | Ref | Qty | MPN / Value | Package (as specified) | KiCad symbol | Sym status | KiCad footprint | FP status | Notes / evidence |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | U1 | 1 | LM5116MHX/NOPB | HTSSOP-20 (PWP) | MISSING - generate project-local symbol | MISSING | Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm | CANDIDATE | No LM5116 symbol in KiCad 10 stock libs (LM5118MH/LM5106/LM5109 are different parts). Symbol must be 20 pins + EP pin 21 per SNVS499I Table 4-1: 1 VIN, 2 UVLO, 3 RT/SYNC, 4 EN, 5 RAMP, 6 AGND, 7 SS, 8 FB, 9 COMP, 10 VOUT, 11 DEMB, 12 CS, 13 CSG, 14 PGND, 15 LO, 16 VCC, 17 VCCX, 18 HB, 19 HO, 20 SW, EP. Footprint candidate: 0.65mm pitch, EP metal 3.4x6.5mm matches TI PWP0020A; differs in signal pad length (1.45 vs TI 1.50mm) and EP mask (fully exposed vs TI solder-mask opening 3.15x4.35mm). Generate exact PWP0020A footprint if strict TI geometry is required. |
| 2 | Q1, Q2 | 2 | CSD18540Q5B | SON 5x6 (TI VSON-CLIP 8) | Transistor_FET:CSD18540Q5B | EXACT | Package_TO_SOT_SMD:TDSON-8-1 | CANDIDATE | Symbol pins 1-3 S (2,3 hidden stacked), 4 G, 5 D (pins 5-8 merged). TDSON-8-1 pad numbers 1-5 match the symbol and footprint is the symbol default, but geometry is not TI's recommended land pattern (TI drain 4.44x4.52mm, signal pads 1.10x0.71mm vs TDSON-8-1 4.55x4.41mm and 0.85x0.50mm). VSONP-8-1EP_5x6_P1.27mm exists but pads are numbered 1/1/1/2/3 (incompatible with this symbol). Recommend generating an exact Q5B footprint from SLPS488B section 7.2. |
| 3 | L1 | 1 | XAL1510-153MED | 16.2x15.2 mm (Coilcraft XAL1510) | Device:L | GENERIC | Inductor_SMD:L_Coilcraft_XAL1510-153 | EXACT | Inductor symbol pins 1,2; footprint is Coilcraft part-specific XAL1510-153 (15.4x16.4x10.0mm in KiCad description, pads 3.18x13.2mm at +/-5.3mm). |
| 4 | R_CS_IN | 1 | WSL36375L000FEA | 3637 (4-terminal Kelvin) | Device:R_Shunt | GENERIC | MISSING - generate project-local footprint | MISSING | No 3637/WSL footprint in installed libs. Generate 4-pad Kelvin footprint per Vishay Doc 30099 (E1/E2 voltage sense, I1/I2 current). Device:R_Shunt has 4 unnamed pins (1 top, 2 right-upper, 3 right-lower, 4 bottom); proposed mapping pin1=I1, pin2=E1, pin3=E2, pin4=I2 - verify/rename or generate a named WSL3637 symbol. Phase 3: E1 = PV_PROT end, E2 = BUCK_VIN end. |
| 5 | R_CS_OUT | 1 | WSL36377L000FEA | 3637 (4-terminal Kelvin) | Device:R_Shunt | GENERIC | MISSING - generate project-local footprint | MISSING | Same 4-terminal 3637 footprint as R_CS_IN. Device:R_Shunt generic symbol; confirm E1/E2 pin assignment to LM5116 CS/CSG Kelvin pair (phase 1: CS/CSG Kelvin-connected to R_CS_OUT). |
| 6 | CIN_C | 4 | GRM32ER71H106KA12L (10uF 50V X7R) | 1210 | Device:C | GENERIC | Capacitor_SMD:C_1210_3225Metric | EXACT | 4x input ceramic bank. |
| 7 | CIN_B | 2 | A767MU107M1HLAE027 (100uF 50V polymer) | 10x12.6 mm | Device:C_Polarized | GENERIC | Capacitor_SMD:CP_Elec_10x12.6 | CANDIDATE | KEMET A767 dia 10 landing pad: gap 4.5mm, each pad 4.4x2.2mm, pad spacing 8.9mm. CP_Elec_10x12.6 is the Panasonic F12 land pattern (pads 4.4x1.9mm, spacing 8.7mm). Close but not exact; recommend generating exact KEMET A767 footprint. Observe polarity marking (negative band). |
| 8 | COUT_C | 4 | GRM32DR71E106KA12L (10uF 25V X7R) | 1210 | Device:C | GENERIC | Capacitor_SMD:C_1210_3225Metric | EXACT | 4x output ceramic bank. |
| 9 | COUT_B | 2 | 25SVPF330M (330uF 25V polymer) | 10x12.6/12.7 mm (Panasonic F12) | Device:C_Polarized | GENERIC | Capacitor_SMD:CP_Elec_10x12.6 | EXACT | KiCad footprint description explicitly says Panasonic F12 10.0x12.6mm; Panasonic SVPF F12 land pattern: gap 4.3mm, pads 4.4x1.9mm, pad spacing 8.7mm - matches. Observe polarity (cathode marking). |
| 10 | D_BST | 1 | BAV21W-7-F | SOD-123 | Diode:BAV21 | GENERIC | Diode_SMD:D_SOD-123 | EXACT | Pins 1 K, 2 A. Symbol default footprint is THT DO-35; override to SOD-123. |
| 11 | C_BST | 1 | 1uF 25V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | HB-SW bootstrap capacitor. |
| 12 | C_VCC | 1 | 1uF 25V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VCC-PGND decoupling. |
| 13 | R_HO, R_LO | 2 | 2.2 Ohm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | HO and LO gate resistors. |
| 14 | R_RT | 1 | 22.1 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Sets 150 kHz. |
| 15 | C_RAMP | 1 | 1.0 nF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | RAMP-AGND. |
| 16 | R_FB1 | 1 | 110 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Feedback upper VOUT-FB. |
| 17 | R_FB2 | 1 | 10.2 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Feedback lower FB-AGND. |
| 18 | R_UV1 | 1 | 124 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | UVLO upper. |
| 19 | R_UV2 | 1 | 10 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | UVLO lower. |
| 20 | R_DEMB | 1 | 10 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | DEMB-AGND. |
| 21 | C_SS | 1 | 0.1 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | SS-AGND. |
| 22 | R_SNUB | 1 | 2.2 Ohm 1W | 1206 | Device:R | GENERIC | Resistor_SMD:R_1206_3216Metric | EXACT | Optional SW snubber, DNP until ringing measured. |
| 23 | C_SNUB | 1 | 1.0 nF 100V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | Optional SW snubber, DNP. |

### Phase 2 - protection

| # | Ref | Qty | MPN / Value | Package (as specified) | KiCad symbol | Sym status | KiCad footprint | FP status | Notes / evidence |
|---:|---|---:|---|---|---|---|---|---|---|
| 24 | U2 | 1 | LM74700QDBVRQ1 | SOT-23-6 (DBV) | Power_Management:LM74700 | EXACT | Package_TO_SOT_SMD:SOT-23-6 | EXACT | Symbol pins match SNOSD17G DBV-6: 1 VCAP, 2 GND, 3 EN, 4 CATHODE, 5 GATE, 6 ANODE. Value LM74700QDBVRQ1. |
| 25 | Q3 | 1 | BSC070N10NS5ATMA1 | PG-TDSON-8 (SuperSO8 5x6) | Transistor_FET:BSC070N10NS5 | EXACT | Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm or Package_TO_SOT_SMD:TDSON-8-1 | CANDIDATE | Symbol pins 1-3 S, 4 G, 5 D (5-8 merged). Neither installed footprint matches Infineon Figure 3 recommended boardpads (central pad 3.325x4.455mm; perimeter pads 1.27x0.8/0.925mm). Infineon_PG-TDSON-8 has 1.2x0.65mm pads and 4.5x4.7mm center; TDSON-8-1 has 0.85x0.5mm and 4.55x4.41mm. Generate exact PG-TDSON-8 footprint recommended. |
| 26 | D1 | 1 | 5.0SMDJ30CA | DO-214AB (SMC) | Device:D_TVS | GENERIC | Diode_SMD:D_SMC | EXACT | Bidirectional TVS; D_TVS pins A1/A2 are non-polar. D_SMC = DO-214AB. |
| 27 | C_IN1 | 1 | 22 nF 50V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U2 ANODE bypass (datasheet max 22 nF). |
| 28 | C_IN2 | 1 | 0.1 uF 25V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U2 VCAP-ANODE charge-pump cap. |
| 29 | U3 | 1 | TPS259830ONRGER | VQFN-24 (RGE, 4x4 mm, dual exposed pads) | MISSING - generate project-local symbol | MISSING | MISSING - generate project-local footprint | MISSING | No TPS25983 symbol or dual-pad RGE0024M footprint installed. Generate symbol per SLVSHH5C Table 5-1: 1,2,3,16 + Pad 1 (pin 25) = IN; 4,5,14 + Pad 2 (pin 26) = GND; 6 EN/UVLO; 7 ITIMER; 8 ILIM; 9 IMON; 10 RETRY_DLY; 11 NRETRY; 12 OVLO; 13 PG; 15 dVdt/BGATE; 17-24 OUT. Generate footprint per RGE0024M: 24 perimeter pads 0.575x0.24mm P0.5mm, opposite span 3.825mm; two center pads: pad 25 (IN) 2.7x1.45mm and pad 26 (GND) 2.7x0.85mm, gap 0.15mm. Installed Texas_RGE0024C/H have only one EP and wrong pad sizes - not usable. |
| 30 | U4 | 1 | LM74700QDBVRQ1 | SOT-23-6 (DBV) | Power_Management:LM74700 | EXACT | Package_TO_SOT_SMD:SOT-23-6 | EXACT | Same symbol/footprint as U2 (output ideal diode). |
| 31 | Q4 | 1 | CSD18540Q5B | SON 5x6 (TI VSON-CLIP 8) | Transistor_FET:CSD18540Q5B | EXACT | Package_TO_SOT_SMD:TDSON-8-1 | CANDIDATE | Same part/symbol/footprint candidate as Q1/Q2; generate exact Q5B footprint recommended. |
| 32 | R_OV1 | 1 | 1.10 MOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U3 UVLO/OVLO divider top VOUT-EF_EN. |
| 33 | R_OV2 | 1 | 68.1 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | EF_EN-EF_OV. |
| 34 | R_OV3 | 1 | 90.9 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | EF_OV-GND. |
| 35 | R_ILIM | 1 | 121 Ohm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U3 pin 8 ILIM to GND. |
| 36 | R_IMON | 1 | 1.00 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U3 pin 9 IMON to GND (0.243 V/A). |
| 37 | C_ITIMER | 1 | 4.7 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U3 pin 7 to GND. |
| 38 | C_RETRY | 1 | 2.2 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U3 pin 10 to GND. |
| 39 | C_NRETRY | 1 | 4.7 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U3 pin 11 to GND. |
| 40 | C_DVDT | 1 | 4.7 nF 50V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U3 pin 15 to GND. |
| 41 | C_EFIN | 1 | 0.1 uF 25V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VOUT-GND. |
| 42 | C_EFOUT | 1 | 0.1 uF 25V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | EF_OUT-GND. |
| 43 | C_OUT1 | 1 | 22 nF 50V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U4 ANODE bypass. |
| 44 | C_OUT2 | 1 | 0.1 uF 25V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U4 VCAP-ANODE. |
| 45 | F1 | 1 | 0287010.PXCN | ATO blade fuse 10A 32VDC | Device:Fuse | GENERIC | N/A - no PCB footprint (inserted in XF1) | OFF-BOARD | Blade fuse is inserted in holder XF1, not soldered to the board. Fuse:Fuse_Blade_ATO_directSolder exists but is the direct-solder footprint, not used with this holder. |
| 46 | XF1 | 1 | 178.6164.0001 | ATO-FLR PCB fuse holder (THT) | Connector_Generic:Conn_01x02 | GENERIC | Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165 | CANDIDATE | Installed footprint is FLR PCB holder named for 178.6165: 4 through-hole pins per terminal (pads numbered 1x4 and 2x4), 2.2mm holes, 9.3mm pitch, 2.4mm mounting hole. Verify 178.6164.0001 mechanical drawing (FLR PCB family, 20x6mm, 4 pins each). Note: Littelfuse lists 178.6164.0001 as 80V FLR variant, so phase 2 statement that this is the 32V holder needs recheck. |
| 47 | Q5 | 1 | IPD90P04P4L04ATMA2 | PG-TO252-3 (DPAK) | Transistor_FET:Q_PMOS_GDS | GENERIC | Package_TO_SOT_SMD:TO-252-3_TabPin2 | EXACT | No IPD90P04 symbol installed. Q_PMOS_GDS pins 1 G, 2 D, 3 S map to PG-TO252-3 (pin 2 = tab/drain) and match phase 2 (G=1, D=2/tab, S=3). Set Value IPD90P04P4L04ATMA2. Generate exact symbol only if a custom pin-name/part-specific symbol is required. |
| 48 | D2 | 1 | BZX84-C12,215 | SOT-23 | Diode:BZX84Cxx | GENERIC | Package_TO_SOT_SMD:SOT-23 | EXACT | Pins 1 A, 2 NC (hidden), 3 K matches phase 2. Set Value BZX84-C12,215. |
| 49 | R5 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Q5 gate-source pull-up. |
| 50 | R6 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BAT_OUT to BR_SENSE. |
| 51 | R7 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BR_SENSE to GND. |
| 52 | Q6 | 1 | 2N7002LT1G | SOT-23 | Transistor_FET:2N7002 | EXACT | Package_TO_SOT_SMD:SOT-23 | EXACT | Pins 1 G, 2 S, 3 D match onsemi 2N7002L Style 21. Set Value 2N7002LT1G. |
| 53 | J1, J2 | 2 | connector TBD | TBD | Connector_Generic:Conn_01x02 | GENERIC (placeholder) | TBD - user selection required | TBD | Phase 2 explicitly leaves PV input / battery output terminals unselected. Generic 2-pin placeholder only; footprint and exact symbol must wait for connector decision (e.g. 2-pin terminal block or wire-to-board header). Do not select silently. |

### Phase 3 - control / MCU / interface

| # | Ref | Qty | MPN / Value | Package (as specified) | KiCad symbol | Sym status | KiCad footprint | FP status | Notes / evidence |
|---:|---|---:|---|---|---|---|---|---|---|
| 54 | U11 | 1 | STM32G431CBT6 | LQFP48 | MCU_ST_STM32G4:STM32G431CBTx | EXACT | Package_QFP:LQFP-48_7x7mm_P0.5mm | EXACT | 48 pins match DS12589 Figure 8/Table 12. Note: pins 35 and 47 are hidden stacked passive VSS pins duplicating pin 23; ensure all VSS connections are made. Pin names are port names (pin 45 PB8 = BOOT0 alt, pin 7 PG10 = NRST). |
| 55 | Q7 | 1 | 2N7002LT1G | SOT-23 | Transistor_FET:2N7002 | EXACT | Package_TO_SOT_SMD:SOT-23 | EXACT | LM5116 EN pull-down; pins 1 G, 2 S, 3 D. |
| 56 | Q8 | 1 | 2N7002LT1G | SOT-23 | Transistor_FET:2N7002 | EXACT | Package_TO_SOT_SMD:SOT-23 | EXACT | eFuse EN pull-down; pins 1 G, 2 S, 3 D. |
| 57 | D3 | 1 | BAT54,215 (BOM also says SOD-323) | CONFLICT: SOT-23 vs SOD-323 | Diode:BAT54W (SOT-23 route) or Device:D_Schottky (SOD-323 route) | CONFLICT - USER DECISION | Package_TO_SOT_SMD:SOT-23 (SOT-23 route) or Diode_SMD:D_SOD-323 (SOD-323 route) | CONFLICT - USER DECISION | Nexperia BAT54,215 is SOT-23 (pin 1 A, 2 NC, 3 K), not SOD-323. Options: (a) keep MPN BAT54,215 -> Diode:BAT54W symbol (same 1 A/2 NC/3 K map; override its default SOT-323 footprint) or generate Diode:BAT54, with SOT-23 footprint; (b) keep SOD-323 -> orderable must change to a SOD-323 single diode (e.g. BAT54HGW, pin 1 K, 2 A) -> Device:D_Schottky + D_SOD-323. Electrical connection is anode DAC_F, cathode FB_INJ. Needs user confirmation before generation. |
| 58 | D4 | 1 | BAV21W-7-F | SOD-123 | Diode:BAV21 | GENERIC | Diode_SMD:D_SOD-123 | EXACT | Pins 1 K, 2 A; override THT default footprint. UVLO discharge diode (anode UVLO, cathode BUCK_VIN). |
| 59 | LED1 | 1 | green LED, high efficiency | 0603 | Device:LED | GENERIC | LED_SMD:LED_0603_1608Metric | EXACT | Pins 1 K, 2 A; confirm LED footprint polarity (pad 1 cathode) at schematic stage. LED_PWR. |
| 60 | LED2 | 1 | green LED, high efficiency | 0603 | Device:LED | GENERIC | LED_SMD:LED_0603_1608Metric | EXACT | LED_CHG. |
| 61 | LED3 | 1 | red LED, high efficiency | 0603 | Device:LED | GENERIC | LED_SMD:LED_0603_1608Metric | EXACT | LED_FAULT. |
| 62 | R_COMP | 1 | 180 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | COMP-FB error-amp zero resistor. |
| 63 | C_COMP | 1 | 6.8 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | In series with R_COMP. |
| 64 | C_HF | 1 | 10 pF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | COMP-FB HF pole. |
| 65 | C_UVLO | 1 | 1.0 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | LM5116 UVLO filter/hiccup timing. |
| 66 | R_EN1 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | 5V_AUX to LM5116_EN pull-up. |
| 67 | R_EN2 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Q7 gate pull-up. |
| 68 | R_EN3 | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | PB7 to Q7 gate. |
| 69 | R_EF1 | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | PB5 to Q8 gate. |
| 70 | R_EF2 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Q8 gate pull-down. |
| 71 | R_DAC | 1 | 10 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | DAC RC filter resistor. |
| 72 | C_DAC | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | DAC RC filter capacitor. |
| 73 | R_INJ | 1 | 40.2 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | FB injection resistor. |
| 74 | R_PWM_ALT | 1 | 1.0 kOhm (DNP) | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Optional PWM backup to DAC_F, DNP. |
| 75 | R_UVLO1 | 1 | 10 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | UVLO monitor series. |
| 76 | C_UVLO1 | 1 | 10 nF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | UVLO monitor filter. |
| 77 | R_PG_EF | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U3 PG pull-up to 3V3. |
| 78 | R_PG_AUX | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U8 PGOOD pull-up to 3V3. |
| 79 | R_LED_PWR | 1 | 1.2 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | LED_PWR series. |
| 80 | R_LED_CHG | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | LED_CHG series. |
| 81 | R_LED_FAULT | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | LED_FAULT series. |
| 82 | R_NRST | 1 | 10 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | NRST pull-up. |
| 83 | C_NRST | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | NRST filter. |
| 84 | R_BOOT0 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BOOT0 pull-down. |
| 85 | C_VDD1..C_VDD3 | 3 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VDD decoupling pins 24/36/48. |
| 86 | C_VDD4 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VBAT decoupling. |
| 87 | C_VDD_BULK | 1 | 4.7 uF 10V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | 3V3 bulk. |
| 88 | C_VDDA1 | 1 | 1.0 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VDDA decoupling. |
| 89 | C_VDDA2 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VDDA decoupling. |
| 90 | C_VREF1 | 1 | 1.0 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VREF+ decoupling. |
| 91 | C_VREF2 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VREF+ decoupling. |
| 92 | FB1 | 1 | 600 Ohm @100MHz, >=500 mA (e.g. BLM18AG601SN1D, verify) | 0603 | Device:FerriteBead | GENERIC | Inductor_SMD:L_0603_1608Metric | EXACT | 5V_AUX to VCCX_5V bead. No dedicated 0603 ferrite footprint installed; KiCad standard uses L_0603_1608Metric. Confirm exact Murata PN before BOM release. |
| 93 | FB2 | 1 | 120 Ohm @100MHz, >=500 mA (e.g. BLM18AG121SN1D, verify) | 0603 | Device:FerriteBead | GENERIC | Inductor_SMD:L_0603_1608Metric | EXACT | 3V3 to 3V3_A bead. Confirm exact Murata PN before BOM release. |
| 94 | C_VCCX1 | 1 | 10 uF 10V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VCCX_5V bulk. |
| 95 | C_VCCX2 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | VCCX_5V local. |
| 96 | J3 | 1 | 2-pin header | 2.54 mm THT | Connector_Generic:Conn_01x02 | GENERIC | Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical | GENERIC (default) | NTC probe connector. Header pitch/angle not specified in phase 3; 2.54mm vertical pin header assumed. |
| 97 | J4 | 1 | 5-pin header (SWD) | 2.54 mm THT | Connector_Generic:Conn_01x05 | GENERIC | Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical | GENERIC (default) | SWD debug header; pin order 1 3V3, 2 SWDIO, 3 SWCLK, 4 NRST, 5 GND. Header style assumed. |
| 98 | J5 | 1 | 3-pin header (UART) | 2.54 mm THT | Connector_Generic:Conn_01x03 | GENERIC | Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical | GENERIC (default) | Debug UART header; pin order 1 DBG_TX, 2 DBG_RX, 3 GND. Header style assumed. |

### Phase 3 - sensing

| # | Ref | Qty | MPN / Value | Package (as specified) | KiCad symbol | Sym status | KiCad footprint | FP status | Notes / evidence |
|---:|---|---:|---|---|---|---|---|---|---|
| 99 | U6 | 1 | INA240A2PWR | TSSOP-8 (PW) | Amplifier_Current:INA240A2PW | EXACT | Package_SO:TSSOP-8_4.4x3mm_P0.65mm | EXACT | Pin numbers match SBOS662C PW: 1 NC (symbol has hidden passive pin named GND), 2 IN+ (symbol '+'), 3 IN- (symbol '-'), 4 GND, 5 VS (symbol 'V+'), 6 REF2, 7 REF1, 8 OUT. Phase 3 ties pin 1 to GND; make that connection explicit in schematic. Symbol default footprint matches PW. |
| 100 | C_U6 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U6 VS decoupling. |
| 101 | R_IPV1 | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | I_PV output filter R. |
| 102 | C_IPV1 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | I_PV output filter C. |
| 103 | R_IMON1 | 1 | 10 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | IMON filter R (TI requires >=10 kOhm). |
| 104 | C_IMON1 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | IMON filter C. |
| 105 | R_PV1 | 1 | 150 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | PV divider top. |
| 106 | R_PV2 | 1 | 10.0 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | PV divider bottom. |
| 107 | R_PV3 | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | PV ADC series. |
| 108 | C_PV | 1 | 10 nF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | PV ADC filter. |
| 109 | R_BAT1 | 1 | 100 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BAT_PROT divider top. |
| 110 | R_BAT2 | 1 | 20.0 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BAT_PROT divider bottom. |
| 111 | R_BAT3 | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BAT_PROT ADC series. |
| 112 | C_BAT | 1 | 10 nF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | BAT_PROT ADC filter. |
| 113 | R_BO1 | 1 | 499 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BAT_OUT divider top. |
| 114 | R_BO2 | 1 | 100 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BAT_OUT divider bottom. |
| 115 | R_BO3 | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | BAT_OUT ADC series. |
| 116 | C_BO | 1 | 10 nF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | BAT_OUT ADC filter. |
| 117 | R_NTC1 | 1 | 15.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | NTC pull-up from VREF_3V0. |
| 118 | R_NTC2 | 1 | 1.0 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | NTC ADC series. |
| 119 | C_NTC | 1 | 10 nF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | NTC ADC filter. |
| 120 | D5..D10 | 6 | BAT54S,215 | SOT-23 | Diode:BAT54S | EXACT | Package_TO_SOT_SMD:SOT-23 | EXACT | KiCad pins 1 A, 2 K, 3 COM = datasheet pin 1 A1, 2 K2, 3 K1/A2. Clamp connection: pin 3 to signal, pin 1 to GND, pin 2 to 3V3_A. Check symbol description mentions SOT-323 but its default footprint is SOT-23; keep SOT-23. |
| 121 | NTC | 1 | 103AT-2 (10 kOhm, B3435) | bead cable probe | Device:Thermistor_NTC | GENERIC | N/A - off-board probe | OFF-BOARD | Semitec 103AT-2 is a cabled bead probe connected through J3 (NTC_DIV, GND); it is not soldered to the PCB. Keep in BOM as off-board item; no PCB footprint. |

### Phase 3 - auxiliary power

| # | Ref | Qty | MPN / Value | Package (as specified) | KiCad symbol | Sym status | KiCad footprint | FP status | Notes / evidence |
|---:|---|---:|---|---|---|---|---|---|---|
| 122 | U8 | 1 | LM5164DDAR | SO-8 DDA (SO PowerPAD-8) | Regulator_Switching:LM5164DDA | EXACT | Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.71x3.4mm | EXACT | Symbol pins 1 GND, 2 VIN, 3 EN/UVLO, 4 RON, 5 FB, 6 PGOOD, 7 BST, 8 SW, 9 EP match SNVSAU4D. IMPORTANT: override symbol default footprint (HSOP-8 EP2.41x3.1) with the SOIC-8-1EP footprint; its KiCad description is based on TI DDA0008B land pattern (EP metal 2.95x4.9, mask 2.71x3.4), matching the datasheet. |
| 123 | U9 | 1 | TPS7A2033PDBVR | SOT-23-5 (DBV) | Regulator_Linear:TPS7A20xxxDBV | GENERIC (family symbol) | Package_TO_SOT_SMD:SOT-23-5 | EXACT | Family symbol (extends LP5907MFX-1.2) with pins 1 IN, 2 GND, 3 EN, 4 NC (hidden), 5 OUT matching SBVS338H DBV. Set Value TPS7A2033PDBVR. |
| 124 | U10 | 1 | REF3030AIDBZR | SOT-23-3 (DBZ) | Reference_Voltage:REF3030 | EXACT | Package_TO_SOT_SMD:SOT-23-3 | EXACT | Pins 1 IN, 2 OUT, 3 GND match SBVS032. Symbol default footprint is SOT-23; use SOT-23-3 for DBZ package. |
| 125 | L2 | 1 | MSS1246T-683MLB (68 uH) | Coilcraft MSS1246T (SMD) | Device:L | GENERIC | Inductor_SMD:L_Coilcraft_MSS1246T-XXX | EXACT | Series footprint MSS1246T-XXX exists; verify pad geometry against MSS1246T-683MLB drawing (12.5x12.5mm class). |
| 126 | C_AIN1, C_AIN2 | 2 | 2.2 uF 100V X7R | 1210 | Device:C | GENERIC | Capacitor_SMD:C_1210_3225Metric | EXACT | U8 input (BUCK_VIN). |
| 127 | C_AOUT1, C_AOUT2 | 2 | 22 uF 25V X7R | 1210 | Device:C | GENERIC | Capacitor_SMD:C_1210_3225Metric | EXACT | U8 output (5V_AUX). Ceramic, non-polarized. |
| 128 | C_AOUT3 | 1 | 100 nF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U8 output HF. |
| 129 | C_ABST | 1 | 2.2 nF 50V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U8 bootstrap (must stay 2.2 nF per datasheet). |
| 130 | R_ARON | 1 | 42.2 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U8 on-time (301 kHz). |
| 131 | R_AFB1 | 1 | 453 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U8 feedback top. |
| 132 | R_AFB2 | 1 | 140 kOhm 0.1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U8 feedback bottom. |
| 133 | R_ARA | 1 | 453 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | Type-3 ripple resistor. |
| 134 | C_ACA | 1 | 1000 pF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | Type-3 ripple capacitor. |
| 135 | C_ACB | 1 | 56 pF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | Type-3 coupling capacitor. |
| 136 | R_AUV1 | 1 | 1.00 MOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U8 EN/UVLO divider top. |
| 137 | R_AUV2 | 1 | 100 kOhm 1% | 0603 | Device:R | GENERIC | Resistor_SMD:R_0603_1608Metric | EXACT | U8 EN/UVLO divider bottom. |
| 138 | C_AUV | 1 | 10 nF 50V C0G | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U8 EN filter. |
| 139 | C_LDO1 | 1 | 1.0 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U9 input. |
| 140 | C_LDO2 | 1 | 1.0 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U9 output. |
| 141 | C_LDO3 | 1 | 4.7 uF 10V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U9 output bulk. |
| 142 | C_REF1 | 1 | 0.1 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U10 input. |
| 143 | C_REF2 | 1 | 1.0 uF 16V X7R | 0603 | Device:C | GENERIC | Capacitor_SMD:C_0603_1608Metric | EXACT | U10 output. |

## 5. MISSING SYMBOLS / FOOTPRINTS TO GENERATE

### 5.1 Must generate (no usable installed equivalent)

1. **U1 LM5116MHX/NOPB - symbol** (project-local, e.g. `MPPT_local:LM5116`): 20 pins + exposed pad pin 21. Pin map per SNVS499I Table 4-1: 1 VIN, 2 UVLO, 3 RT/SYNC, 4 EN, 5 RAMP, 6 AGND, 7 SS, 8 FB, 9 COMP, 10 VOUT, 11 DEMB, 12 CS, 13 CSG, 14 PGND, 15 LO, 16 VCC, 17 VCCX, 18 HB, 19 HO, 20 SW, EP (21) to GND/PGND per phase 1. Note GND/AGND/PGND/EP net strategy from phase 1/3.
2. **U3 TPS259830ONRGER - symbol and footprint** (`MPPT_local:TPS25983` + `MPPT_local:VQFN-24_RGE0024M`): symbol pins per SLVSHH5C Table 5-1 (1,2,3,16 + pad 25 = IN; 4,5,14 + pad 26 = GND; 6 EN/UVLO; 7 ITIMER; 8 ILIM; 9 IMON; 10 RETRY_DLY; 11 NRETRY; 12 OVLO; 13 PG; 15 dVdt/BGATE; 17-24 OUT). Footprint per RGE0024M land pattern: 24 pads 0.575x0.24mm, P0.5mm, opposite pad-center span 3.825mm; exposed pad 25 = 2.7x1.45mm (IN), exposed pad 26 = 2.7x0.85mm (GND), 0.15mm gap centered on package centerline; optional 0.2mm thermal vias. Installed Texas_RGE0024C/H and generic VQFN-24 footprints have a single EP and cannot map both Pad 1 (IN) and Pad 2 (GND).
3. **R_CS_IN, R_CS_OUT WSL36375L000FEA / WSL36377L000FEA - 4-terminal 3637 footprint** (`MPPT_local:WSL3637_4Terminal`): 4 pads (I1, I2 current; E1, E2 Kelvin sense) per Vishay Doc 30099. No 3637/WSL footprint in installed libraries. Symbol: `Device:R_Shunt` (4-pin generic) or generate a named `WSL3637` symbol with pins I1, E1, E2, I2. Proposed generic pin mapping: pin1=I1, pin2=E1, pin3=E2, pin4=I2 (confirm before schematic).

### 5.2 Vendor land pattern missing - candidate exists but not exact (generate exact recommended)

1. **Q1, Q2, Q4 CSD18540Q5B - footprint** (`MPPT_local:CSD18540Q5B_Q5B`): TI SLPS488B section 7.2 recommended pattern: drain/thermal pad 4.44x4.52mm; 4 signal pads 1.10x0.71mm, pitch 1.27mm; pad numbering 1-3 S, 4 G, 5 D (5 = merged drain 5-8). Installed candidate `Package_TO_SOT_SMD:TDSON-8-1` (pads 0.85x0.50mm, drain 4.55x4.41mm) has the right numbering but different geometry. `Package_SON:VSONP-8-1EP_5x6_P1.27mm` is based on a TI 5x6 part but its pads are numbered 1/1/1/2/3 (incompatible with the 1-5 symbol).
2. **Q3 BSC070N10NS5ATMA1 - footprint** (`MPPT_local:PG-TDSON-8_SuperSO8`): Infineon datasheet Rev 2.3 Figure 3 recommended boardpads: central drain pad 3.325x4.455mm; four perimeter pads 1.27x0.8/0.925mm class, pitch 1.27mm; pad 5 = merged drain 5-8. Installed candidates `Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm` (pads 1.2x0.65mm, center 4.5x4.7mm, 12 vias) and `Package_TO_SOT_SMD:TDSON-8-1` (pads 0.85x0.50mm, center 4.55x4.41mm) are not exact.
3. **CIN_B A767MU107M1HLAE027 - footprint** (`MPPT_local:CP_Elec_10x12.6_A767`): KEMET A4071_A767 diameter 10 landing: gap A=4.5mm, pad B=4.4mm x C=2.2mm, pad-center spacing 8.9mm, total span 13.3mm. Installed `Capacitor_SMD:CP_Elec_10x12.6` (Panasonic F12) has 4.4x1.9mm pads at 8.7mm spacing - close but not exact. (COUT_B 25SVPF330M matches CP_Elec_10x12.6 exactly.)
4. **U1 LM5116 PWP0020A - optional exact footprint**: installed `Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm` matches EP metal 3.4x6.5mm and 0.65mm pitch, but TI land pattern uses 1.5x0.45mm signal pads (vs 1.45x0.45mm) and solder-mask-defined EP opening 3.15x4.35mm (installed exposes full 3.4x6.5mm). Candidate is usable only if those differences are accepted; otherwise generate exact PWP0020A footprint.

### 5.3 Missing generic-equivalent decisions / open items

- **D3 BAT54,215 package conflict (USER DECISION)**: phase 3 lists MPN `BAT54,215` (Nexperia SOT-23: pin 1 A, 2 NC, 3 K) but package `SOD-323`. Choose: (a) SOT-23 route - `Diode:BAT54W` symbol (pins match, override default SOT-323 footprint) or generated `Diode:BAT54`, with `Package_TO_SOT_SMD:SOT-23`; or (b) SOD-323 route - change orderable to a SOD-323 single diode (e.g. BAT54HGW; pin 1 K, 2 A), symbol `Device:D_Schottky`, footprint `Diode_SMD:D_SOD-323`. Electrical role: anode DAC_F, cathode FB_INJ.
- **J1, J2 power terminals (USER DECISION)**: phase 2 leaves the PV input / battery output connectors TBD. Generic `Connector_Generic:Conn_01x02` placeholder only; exact symbol/footprint must wait for terminal block/connector selection.
- **XF1 fuse holder**: installed `Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165` matches the FLR PCB family (4 pins per terminal, 9.3mm pitch, 2.4mm mounting hole). Verify against the 178.6164.0001 drawing; Littelfuse search results list 178.6164.0001 as the 80V FLR variant, so phase 2's '32 V holder' statement should be rechecked.
- **F1 blade fuse**: no PCB footprint; inserted in XF1. Keep as mechanical/off-board BOM item.
- **NTC 103AT-2**: cabled probe on J3; no PCB footprint. `Device:Thermistor_NTC` generic symbol for the divider leg if represented on-sheet.
- **Q5 IPD90P04P4L04ATMA2**: mapped to generic `Transistor_FET:Q_PMOS_GDS` (1 G, 2 D, 3 S) + `TO-252-3_TabPin2`; generate a part-specific symbol only if desired for BOM/description fidelity.
- **U9 TPS7A2033PDBVR**: mapped to family symbol `Regulator_Linear:TPS7A20xxxDBV`; pin map matches, set Value to exact MPN.
- **FB1/FB2 ferrite beads**: exact Murata PNs still marked 'verify' in phase 3 (BLM18AG601SN1D / BLM18AG121SN1D); symbol/footprint generic 0603 are available.
- **J3/J4/J5 headers**: pin count and function fixed, but pitch/angle/part number not specified; 2.54mm vertical pin headers assumed as generic placeholders.
- **U1 pinout notes**: phase 1 says VCCX is tied to ground if unused, but phase 3 uses VCCX_5V from 5V_AUX via FB1; use phase 3 connection. U1 pin 10 VOUT must connect to VOUT net (phase 3 section 8.2).

## 6. OPTIONAL TEST POINTS (recommended in phase 3 section 9.4, not in BOM tables)

| Ref | Qty | KiCad symbol | KiCad footprint | Notes |
|---|---:|---|---|---|
| TP_VOUT | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_FB (LM_FB) | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_COMP | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_SW (AUX_SW) | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_5V_AUX | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_3V3 | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_VREF | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_IPV (IPV_AMP) | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_IMON (I_BAT_SENSE) | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_GND | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_PV_SENSE | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |
| TP_TEMP | 1 | Connector:TestPoint | TestPoint:TestPoint_Pad_D1.0mm | Optional; confirm inclusion with user; not counted in BOM total. |

## 7. VERIFICATION STATUS / NOT DONE

- Done: installed library symbol/footprint existence scan; pin-name/number audit for used symbols; pad-number audit for selected footprints; datasheet land-pattern comparison for the critical packages listed above; blank project file creation and kicad-cli parse/ERC/SVG check.
- NOT done: schematic generation, netlist export, real ERC, pin-to-net verification, footprint geometry generation, 3D model check, electrical simulation, layout, DRC. No project-local libraries exist yet.
- The mapping is a plan, not a finished library set: CANDIDATE footprints and all MISSING items require action before schematic generation.

