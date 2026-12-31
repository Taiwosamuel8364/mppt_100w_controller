#!/usr/bin/env python3
"""Design data for the 100 W MPPT controller schematic (phase 5).

Connectivity transcribed from:
  phase1_power_stage.md, phase2_protection.md, phase3_control.md
Symbols/footprints per phase4_kicad_libs.md.
Pin numbers follow the verified symbols in libraries/MPPT_local.kicad_sym and
the installed KiCad 10 stock libraries.
"""
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
CPOL_F12 = "Capacitor_SMD:CP_Elec_10x12.6"


def comp(ref, value, sym, fp, pins, block, **kw):
    d = dict(ref=ref, value=value, sym=sym, fp=fp, pins=pins, block=block,
             dnp=False, in_bom=True, on_board=True)
    d.update(kw)
    return d


def R(ref, val, n1, n2, block, fp=R0603, **kw):
    return comp(ref, val, "Device:R", fp, {1: n1, 2: n2}, block, **kw)


def C(ref, val, n1, n2, block, fp=C0603, **kw):
    return comp(ref, val, "Device:C", fp, {1: n1, 2: n2}, block, **kw)


def CP(ref, val, n1, n2, block, fp=CPOL_F12, **kw):
    return comp(ref, val, "Device:C_Polarized", fp, {1: n1, 2: n2}, block, **kw)


def L(ref, val, n1, n2, block, fp, **kw):
    return comp(ref, val, "Device:L", fp, {1: n1, 2: n2}, block, **kw)


def LED(ref, val, nk, na, block, **kw):
    return comp(ref, val, "Device:LED", "LED_SMD:LED_0603_1608Metric",
                {1: nk, 2: na}, block, **kw)


def D_fast(ref, val, k, a, block, **kw):
    # Diode:BAV21 pin 1 = K, pin 2 = A
    return comp(ref, val, "Diode:BAV21", "Diode_SMD:D_SOD-123", {1: k, 2: a}, block, **kw)


def D_schw(ref, na, nk, com, block, **kw):
    # Diode:BAT54S pin 1 = A, pin 2 = K, pin 3 = COM
    return comp(ref, "BAT54S,215", "Diode:BAT54S", "Package_TO_SOT_SMD:SOT-23",
                {1: na, 2: nk, 3: com}, block, **kw)


def nmos(ref, val, g, s, d, block, sym="Transistor_FET:2N7002", fp="Package_TO_SOT_SMD:SOT-23", **kw):
    return comp(ref, val, sym, fp, {1: g, 2: s, 3: d}, block, **kw)


def powerfet(ref, val, g, s, d, block, sym, fp, **kw):
    # CSD18540Q5B / BSC070N10NS5: pins 1-3 S (2,3 hidden stacked), 4 G, 5 D
    return comp(ref, val, sym, fp, {1: s, 2: s, 3: s, 4: g, 5: d}, block, **kw)


def lm74700(ref, vcap, en, cathode, gate, anode, block):
    return comp(ref, "LM74700QDBVRQ1", "Power_Management:LM74700",
                "Package_TO_SOT_SMD:SOT-23-6",
                {1: vcap, 2: "GND", 3: en, 4: cathode, 5: gate, 6: anode}, block)


B1 = "power"
B2 = "protection"
B3 = "aux"
B4 = "mcu"

GROUPS = []


def group(block, title, comps):
    GROUPS.append(dict(block=block, title=title, comps=comps))


# =====================================================================
# BLOCK 1 - POWER STAGE
# =====================================================================
group(B1, "Main buck power path (U1, Q1/Q2, L1)", [
    comp("U1", "LM5116MHX/NOPB", "MPPT_local:LM5116",
         "Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm",
         {1: "BUCK_VIN", 2: "UVLO", 3: "RT", 4: "LM5116_EN", 5: "RAMP", 6: "GND",
          7: "SS", 8: "LM_FB", 9: "COMP", 10: "VOUT", 11: "DEMB", 12: "Q2_SRC",
          13: "GND", 14: "GND", 15: "LO", 16: "VCC", 17: "VCCX_5V", 18: "HB",
          19: "HO", 20: "SW", 21: "GND"}, B1),
    powerfet("Q1", "CSD18540Q5B", "Q1_G", "BUCK_VIN", "SW", B1,
             "Transistor_FET:CSD18540Q5B", "Package_TO_SOT_SMD:TDSON-8-1"),
    powerfet("Q2", "CSD18540Q5B", "Q2_G", "Q2_SRC", "SW", B1,
             "Transistor_FET:CSD18540Q5B", "Package_TO_SOT_SMD:TDSON-8-1"),
    L("L1", "15 uH", "SW", "VOUT", B1, "Inductor_SMD:L_Coilcraft_XAL1510-153"),
    comp("R_CS_IN", "WSL36375L000FEA (5 mOhm)", "MPPT_local:WSL3637",
         "MPPT_local:WSL3637_4Terminal",
         {1: "PV_PROT", 2: "PV_PROT", 3: "BUCK_VIN", 4: "BUCK_VIN"}, B1),
    comp("R_CS_OUT", "WSL36377L000FEA (7 mOhm)", "MPPT_local:WSL3637",
         "MPPT_local:WSL3637_4Terminal",
         {1: "Q2_SRC", 2: "Q2_SRC", 3: "GND", 4: "GND"}, B1),
    comp("D_BST", "BAV21W-7-F", "Diode:BAV21", "Diode_SMD:D_SOD-123",
         {1: "HB", 2: "VCC"}, B1),
    C("C_BST", "1 uF 25 V X7R", "HB", "SW", B1),
    C("C_VCC", "1 uF 25 V X7R", "VCC", "GND", B1),
    R("R_HO", "2.2 Ohm 1%", "HO", "Q1_G", B1),
    R("R_LO", "2.2 Ohm 1%", "LO", "Q2_G", B1),
    R("R_SNUB", "2.2 Ohm 1 W (DNP)", "SW", "SNUB", B1, fp="Resistor_SMD:R_1206_3216Metric", dnp=True),
    C("C_SNUB", "1.0 nF 100 V C0G (DNP)", "SNUB", "GND", B1, dnp=True),
])

group(B1, "Input / output capacitor banks", [
    comp("CIN_C1", "10 uF 50 V X7R", "Device:C", C1210, {1: "BUCK_VIN", 2: "GND"}, B1),
    comp("CIN_C2", "10 uF 50 V X7R", "Device:C", C1210, {1: "BUCK_VIN", 2: "GND"}, B1),
    comp("CIN_C3", "10 uF 50 V X7R", "Device:C", C1210, {1: "BUCK_VIN", 2: "GND"}, B1),
    comp("CIN_C4", "10 uF 50 V X7R", "Device:C", C1210, {1: "BUCK_VIN", 2: "GND"}, B1),
    CP("CIN_B1", "100 uF 50 V polymer", "BUCK_VIN", "GND", B1),
    CP("CIN_B2", "100 uF 50 V polymer", "BUCK_VIN", "GND", B1),
    comp("COUT_C1", "10 uF 25 V X7R", "Device:C", C1210, {1: "VOUT", 2: "GND"}, B1),
    comp("COUT_C2", "10 uF 25 V X7R", "Device:C", C1210, {1: "VOUT", 2: "GND"}, B1),
    comp("COUT_C3", "10 uF 25 V X7R", "Device:C", C1210, {1: "VOUT", 2: "GND"}, B1),
    comp("COUT_C4", "10 uF 25 V X7R", "Device:C", C1210, {1: "VOUT", 2: "GND"}, B1),
    CP("COUT_B1", "330 uF 25 V polymer", "VOUT", "GND", B1),
    CP("COUT_B2", "330 uF 25 V polymer", "VOUT", "GND", B1),
])

group(B1, "U1 timing, feedback and compensation", [
    R("R_RT", "22.1 kOhm 1%", "RT", "GND", B1),
    C("C_RAMP", "1.0 nF 50 V C0G", "RAMP", "GND", B1),
    R("R_FB1", "110 kOhm 0.1%", "VOUT", "LM_FB", B1),
    R("R_FB2", "10.2 kOhm 0.1%", "LM_FB", "GND", B1),
    R("R_DEMB", "10 kOhm 1%", "DEMB", "GND", B1),
    C("C_SS", "0.1 uF 16 V X7R", "SS", "GND", B1),
    R("R_COMP", "180 kOhm 1%", "COMP", "COMP_C", B1),
    C("C_COMP", "6.8 nF 16 V X7R", "COMP_C", "LM_FB", B1),
    C("C_HF", "10 pF 50 V C0G", "COMP", "LM_FB", B1),
])

group(B1, "U1 UVLO and enable (default off)", [
    R("R_UV1", "124 kOhm 1%", "BUCK_VIN", "UVLO", B1),
    R("R_UV2", "10 kOhm 1%", "UVLO", "GND", B1),
    C("C_UVLO", "1.0 uF 16 V X7R", "UVLO", "GND", B1),
    D_fast("D4", "BAV21W-7-F", "BUCK_VIN", "UVLO", B1),
    R("R_UVLO1", "10 kOhm 1%", "UVLO", "UVLO_MON", B1),
    C("C_UVLO1", "10 nF 50 V C0G", "UVLO_MON", "GND", B1),
    R("R_EN1", "100 kOhm 1%", "5V_AUX", "LM5116_EN", B1),
    R("R_EN2", "100 kOhm 1%", "5V_AUX", "LM_EN_G", B1),
    nmos("Q7", "2N7002LT1G", "LM_EN_G", "GND", "LM5116_EN", B1),
    R("R_EN3", "1.0 kOhm 1%", "LM_EN_N", "LM_EN_G", B4),
])

# =====================================================================
# BLOCK 2 - INPUT & BATTERY PROTECTION
# =====================================================================
group(B2, "Solar input: TVS and ideal diode (U2, Q3)", [
    comp("J1", "PV_IN connector (TBD)", "Connector_Generic:Conn_01x02", "",
         {1: "PV_IN", 2: "GND"}, B2),
    comp("D1", "5.0SMDJ30CA", "Device:D_TVS", "Diode_SMD:D_SMC",
         {1: "PV_IN", 2: "GND"}, B2),
    C("C_IN1", "22 nF 50 V X7R", "PV_IN", "GND", B2),
    C("C_IN2", "0.1 uF 25 V X7R", "U2_VCAP", "PV_IN", B2),
    lm74700("U2", "U2_VCAP", "PV_IN", "PV_PROT", "Q3_GATE", "PV_IN", B2),
    powerfet("Q3", "BSC070N10NS5ATMA1", "Q3_GATE", "PV_IN", "PV_PROT", B2,
             "Transistor_FET:BSC070N10NS5", "Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm"),
])

group(B2, "Battery fuse, reverse-polarity P-FET (Q5)", [
    comp("J2", "BAT_OUT connector (TBD)", "Connector_Generic:Conn_01x02", "",
         {1: "BAT_OUT", 2: "GND"}, B2),
    comp("XF1", "178.6164.0001 fuse holder", "Connector_Generic:Conn_01x02",
         "Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165",
         {1: "BAT_OUT", 2: "BAT_F"}, B2),
    comp("F1", "0287010.PXCN 10 A ATO", "Device:Fuse", "",
         {1: "BAT_OUT", 2: "BAT_F"}, B2, on_board=False),
    comp("Q5", "IPD90P04P4L04ATMA2", "Transistor_FET:Q_PMOS_GDS",
         "Package_TO_SOT_SMD:TO-252-3_TabPin2",
         {1: "Q5_G", 2: "BAT_F", 3: "BAT_PROT"}, B2),
    comp("D2", "BZX84-C12,215", "Diode:BZX84Cxx", "Package_TO_SOT_SMD:SOT-23",
         {1: "Q5_G", 2: None, 3: "BAT_PROT"}, B2),
    R("R5", "100 kOhm 1%", "BAT_PROT", "Q5_G", B2),
    R("R6", "100 kOhm 1%", "BAT_OUT", "BR_SENSE", B2),
    R("R7", "100 kOhm 1%", "BR_SENSE", "GND", B2),
    nmos("Q6", "2N7002LT1G", "BR_SENSE", "GND", "Q5_G", B2),
])

group(B2, "Output OV/OC disconnect eFuse (U3)", [
    comp("U3", "TPS259830ONRGER", "MPPT_local:TPS25983", "MPPT_local:VQFN-24_RGE0024M",
         {1: "VOUT", 2: "VOUT", 3: "VOUT", 4: "GND", 5: "GND", 6: "EF_EN",
          7: "EF_ITIMER", 8: "EF_ILIM", 9: "EF_IMON", 10: "EF_RETRY", 11: "EF_NRETRY",
          12: "EF_OV", 13: "EF_PG", 14: "GND", 15: "EF_DVDT", 16: "VOUT",
          17: "EF_OUT", 18: "EF_OUT", 19: "EF_OUT", 20: "EF_OUT", 21: "EF_OUT",
          22: "EF_OUT", 23: "EF_OUT", 24: "EF_OUT", 25: "VOUT", 26: "GND"}, B2),
    R("R_OV1", "1.10 MOhm 1%", "VOUT", "EF_EN", B2),
    R("R_OV2", "68.1 kOhm 1%", "EF_EN", "EF_OV", B2),
    R("R_OV3", "90.9 kOhm 1%", "EF_OV", "GND", B2),
    R("R_ILIM", "121 Ohm 1%", "EF_ILIM", "GND", B2),
    R("R_IMON", "1.00 kOhm 1%", "EF_IMON", "GND", B2),
    C("C_ITIMER", "4.7 nF 16 V X7R", "EF_ITIMER", "GND", B2),
    C("C_RETRY", "2.2 nF 16 V X7R", "EF_RETRY", "GND", B2),
    C("C_NRETRY", "4.7 nF 16 V X7R", "EF_NRETRY", "GND", B2),
    C("C_DVDT", "4.7 nF 50 V X7R", "EF_DVDT", "GND", B2),
    C("C_EFIN", "0.1 uF 25 V X7R", "VOUT", "GND", B2),
    C("C_EFOUT", "0.1 uF 25 V X7R", "EF_OUT", "GND", B2),
    nmos("Q8", "2N7002LT1G", "EF_DIS_G", "GND", "EF_EN", B2),
    R("R_EF1", "1.0 kOhm 1%", "EF_DIS", "EF_DIS_G", B2),
    R("R_EF2", "100 kOhm 1%", "EF_DIS_G", "GND", B2),
])

group(B2, "Output reverse-current ideal diode (U4, Q4)", [
    C("C_OUT1", "22 nF 50 V X7R", "EF_OUT", "GND", B2),
    C("C_OUT2", "0.1 uF 25 V X7R", "U4_VCAP", "EF_OUT", B2),
    lm74700("U4", "U4_VCAP", "EF_OUT", "BAT_PROT", "Q4_GATE", "EF_OUT", B2),
    powerfet("Q4", "CSD18540Q5B", "Q4_GATE", "EF_OUT", "BAT_PROT", B2,
             "Transistor_FET:CSD18540Q5B", "Package_TO_SOT_SMD:TDSON-8-1"),
])

# =====================================================================
# BLOCK 3 - AUXILIARY POWER & SENSING
# =====================================================================
group(B3, "5V_AUX buck (U8 LM5164)", [
    comp("U8", "LM5164DDAR", "Regulator_Switching:LM5164DDA",
         "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.71x3.4mm",
         {1: "GND", 2: "BUCK_VIN", 3: "AUX_EN", 4: "AUX_RON", 5: "AUX_FB",
          6: "AUX_PG", 7: "AUX_BST", 8: "AUX_SW", 9: "GND"}, B3),
    comp("C_AIN1", "2.2 uF 100 V X7R", "Device:C", C1210, {1: "BUCK_VIN", 2: "GND"}, B3),
    comp("C_AIN2", "2.2 uF 100 V X7R", "Device:C", C1210, {1: "BUCK_VIN", 2: "GND"}, B3),
    R("R_AUV1", "1.00 MOhm 1%", "BUCK_VIN", "AUX_EN", B3),
    R("R_AUV2", "100 kOhm 1%", "AUX_EN", "GND", B3),
    C("C_AUV", "10 nF 50 V C0G", "AUX_EN", "GND", B3),
    R("R_ARON", "42.2 kOhm 1%", "AUX_RON", "GND", B3),
    R("R_AFB1", "453 kOhm 0.1%", "5V_AUX", "AUX_FB", B3),
    R("R_AFB2", "140 kOhm 0.1%", "AUX_FB", "GND", B3),
    R("R_ARA", "453 kOhm 1%", "AUX_SW", "AUX_RAMP", B3),
    C("C_ACA", "1000 pF 50 V C0G", "AUX_RAMP", "5V_AUX", B3),
    C("C_ACB", "56 pF 50 V C0G", "AUX_RAMP", "AUX_FB", B3),
    C("C_ABST", "2.2 nF 50 V X7R", "AUX_BST", "AUX_SW", B3),
    L("L2", "68 uH", "AUX_SW", "5V_AUX", B3, "Inductor_SMD:L_Coilcraft_MSS1246T-XXX"),
    comp("C_AOUT1", "22 uF 25 V X7R", "Device:C", C1210, {1: "5V_AUX", 2: "GND"}, B3),
    comp("C_AOUT2", "22 uF 25 V X7R", "Device:C", C1210, {1: "5V_AUX", 2: "GND"}, B3),
    C("C_AOUT3", "100 nF 16 V X7R", "5V_AUX", "GND", B3),
    R("R_PG_AUX", "100 kOhm 1%", "AUX_PG", "3V3", B3),
])

group(B3, "3.3 V LDO, 3.000 V reference, ferrite filters", [
    comp("U9", "TPS7A2033PDBVR", "Regulator_Linear:TPS7A20xxxDBV",
         "Package_TO_SOT_SMD:SOT-23-5",
         {1: "5V_AUX", 2: "GND", 3: "5V_AUX", 4: None, 5: "3V3"}, B3),
    C("C_LDO1", "1.0 uF 16 V X7R", "5V_AUX", "GND", B3),
    C("C_LDO2", "1.0 uF 16 V X7R", "3V3", "GND", B3),
    C("C_LDO3", "4.7 uF 10 V X7R", "3V3", "GND", B3),
    comp("U10", "REF3030AIDBZR", "Reference_Voltage:REF3030",
         "Package_TO_SOT_SMD:SOT-23-3",
         {1: "5V_AUX", 2: "VREF_3V0", 3: "GND"}, B3),
    C("C_REF1", "0.1 uF 16 V X7R", "5V_AUX", "GND", B3),
    C("C_REF2", "1.0 uF 16 V X7R", "VREF_3V0", "GND", B3),
    comp("FB1", "600 Ohm @100 MHz (BLM18AG601SN1D, verify)", "Device:FerriteBead",
         "Inductor_SMD:L_0603_1608Metric", {1: "5V_AUX", 2: "VCCX_5V"}, B3),
    C("C_VCCX1", "10 uF 10 V X7R", "VCCX_5V", "GND", B3),
    C("C_VCCX2", "100 nF 16 V X7R", "VCCX_5V", "GND", B3),
    comp("FB2", "120 Ohm @100 MHz (BLM18AG121SN1D, verify)", "Device:FerriteBead",
         "Inductor_SMD:L_0603_1608Metric", {1: "3V3", 2: "3V3_A"}, B3),
    C("C_VDDA1", "1.0 uF 16 V X7R", "3V3_A", "GND", B3),
    C("C_VDDA2", "100 nF 16 V X7R", "3V3_A", "GND", B3),
])

group(B3, "Panel current sense (U6 INA240A2)", [
    comp("U6", "INA240A2PWR", "Amplifier_Current:INA240A2PW",
         "Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
         {1: "GND", 2: "PV_PROT", 3: "BUCK_VIN", 4: "GND", 5: "3V3_A",
          6: "GND", 7: "GND", 8: "IPV_AMP"}, B3),
    C("C_U6", "100 nF 16 V X7R", "3V3_A", "GND", B3),
    R("R_IPV1", "1.0 kOhm 1%", "IPV_AMP", "I_PV_SENSE", B3),
    C("C_IPV1", "100 nF 16 V X7R", "I_PV_SENSE", "GND", B3),
    comp("D9", "BAT54S,215", "Diode:BAT54S", "Package_TO_SOT_SMD:SOT-23",
         {1: "GND", 2: "3V3_A", 3: "I_PV_SENSE"}, B3),
    R("R_IMON1", "10 kOhm 1%", "EF_IMON", "I_BAT_SENSE", B3),
    C("C_IMON1", "100 nF 16 V X7R", "I_BAT_SENSE", "GND", B3),
    comp("D10", "BAT54S,215", "Diode:BAT54S", "Package_TO_SOT_SMD:SOT-23",
         {1: "GND", 2: "3V3_A", 3: "I_BAT_SENSE"}, B3),
])

group(B3, "PV voltage sense divider (PA0)", [
    R("R_PV1", "150 kOhm 0.1%", "PV_PROT", "PV_DIV", B3),
    R("R_PV2", "10.0 kOhm 0.1%", "PV_DIV", "GND", B3),
    R("R_PV3", "1.0 kOhm 1%", "PV_DIV", "PV_SENSE", B3),
    C("C_PV", "10 nF 50 V C0G", "PV_SENSE", "GND", B3),
    comp("D5", "BAT54S,215", "Diode:BAT54S", "Package_TO_SOT_SMD:SOT-23",
         {1: "GND", 2: "3V3_A", 3: "PV_SENSE"}, B3),
])

group(B3, "BAT_PROT voltage sense divider (PA1)", [
    R("R_BAT1", "100 kOhm 0.1%", "BAT_PROT", "BAT_DIV", B3),
    R("R_BAT2", "20.0 kOhm 0.1%", "BAT_DIV", "GND", B3),
    R("R_BAT3", "1.0 kOhm 1%", "BAT_DIV", "BAT_SENSE", B3),
    C("C_BAT", "10 nF 50 V C0G", "BAT_SENSE", "GND", B3),
    comp("D6", "BAT54S,215", "Diode:BAT54S", "Package_TO_SOT_SMD:SOT-23",
         {1: "GND", 2: "3V3_A", 3: "BAT_SENSE"}, B3),
])

group(B3, "BAT_OUT voltage sense divider (PA6)", [
    R("R_BO1", "499 kOhm 0.1%", "BAT_OUT", "BO_DIV", B3),
    R("R_BO2", "100 kOhm 0.1%", "BO_DIV", "GND", B3),
    R("R_BO3", "1.0 kOhm 1%", "BO_DIV", "BATOUT_SENSE", B3),
    C("C_BO", "10 nF 50 V C0G", "BATOUT_SENSE", "GND", B3),
    comp("D7", "BAT54S,215", "Diode:BAT54S", "Package_TO_SOT_SMD:SOT-23",
         {1: "GND", 2: "3V3_A", 3: "BATOUT_SENSE"}, B3),
])

group(B3, "Battery NTC temperature sense (J3, PA7)", [
    R("R_NTC1", "15.0 kOhm 1%", "VREF_3V0", "NTC_DIV", B3),
    comp("NTC", "103AT-2 (10 kOhm B3435, off-board probe)", "Device:Thermistor_NTC", "",
         {1: "NTC_DIV", 2: "GND"}, B3, on_board=False),
    R("R_NTC2", "1.0 kOhm 1%", "NTC_DIV", "TEMP_SENSE", B3),
    C("C_NTC", "10 nF 50 V C0G", "TEMP_SENSE", "GND", B3),
    comp("D8", "BAT54S,215", "Diode:BAT54S", "Package_TO_SOT_SMD:SOT-23",
         {1: "GND", 2: "3V3_A", 3: "TEMP_SENSE"}, B3),
])

# =====================================================================
# BLOCK 4 - MCU & MPPT CONTROL
# =====================================================================
group(B4, "MCU STM32G431CBT6 (U11)", [
    comp("U11", "STM32G431CBT6", "MCU_ST_STM32G4:STM32G431CBTx",
         "Package_QFP:LQFP-48_7x7mm_P0.5mm",
         {1: "3V3", 2: None, 3: None, 4: None, 5: None, 6: None, 7: "NRST",
          8: "PV_SENSE", 9: "BAT_SENSE", 10: "I_PV_SENSE", 11: "I_BAT_SENSE",
          12: "DAC_FB", 13: None, 14: "BATOUT_SENSE", 15: "TEMP_SENSE",
          16: "UVLO_MON", 17: None, 18: None, 19: "GND", 20: "VREF_3V0",
          21: "3V3_A", 22: "PWM_FB_ALT", 23: "GND", 24: "3V3", 25: None,
          26: None, 27: None, 28: None, 29: None, 30: "EF_PG", 31: "DBG_TX",
          32: "DBG_RX", 33: None, 34: None, 35: "GND", 36: "3V3", 37: "SWDIO",
          38: "SWCLK", 39: "LED_FAULT", 40: None, 41: None, 42: "EF_DIS",
          43: "AUX_PG", 44: "LM_EN_N", 45: "BOOT0", 46: "LED_CHG", 47: "GND",
          48: "3V3"}, B4),
    R("R_NRST", "10 kOhm 1%", "3V3", "NRST", B4),
    C("C_NRST", "100 nF 16 V X7R", "NRST", "GND", B4),
    R("R_BOOT0", "100 kOhm 1%", "BOOT0", "GND", B4),
    C("C_VDD1", "100 nF 16 V X7R", "3V3", "GND", B4),
    C("C_VDD2", "100 nF 16 V X7R", "3V3", "GND", B4),
    C("C_VDD3", "100 nF 16 V X7R", "3V3", "GND", B4),
    C("C_VDD4", "100 nF 16 V X7R", "3V3", "GND", B4),
    C("C_VDD_BULK", "4.7 uF 10 V X7R", "3V3", "GND", B4),
    C("C_VREF1", "1.0 uF 16 V X7R", "VREF_3V0", "GND", B4),
    C("C_VREF2", "100 nF 16 V X7R", "VREF_3V0", "GND", B4),
])

group(B4, "MPPT / CC-CV feedback injection (PA4 DAC)", [
    R("R_DAC", "10 kOhm 1%", "DAC_FB", "DAC_F", B4),
    C("C_DAC", "100 nF 16 V X7R", "DAC_F", "GND", B4),
    comp("D3", "BAT54,215", "Diode:BAT54W", "Package_TO_SOT_SMD:SOT-23",
         {1: "DAC_F", 2: None, 3: "FB_INJ"}, B4),
    R("R_INJ", "40.2 kOhm 1%", "FB_INJ", "LM_FB", B4),
    R("R_PWM_ALT", "1.0 kOhm (DNP)", "PWM_FB_ALT", "DAC_F", B4, dnp=True),
])

group(B4, "Status LEDs and protection status pulls", [
    R("R_LED_PWR", "1.2 kOhm 1%", "5V_AUX", "LED_PWR", B4),
    LED("LED1", "Green LED (PWR)", "GND", "LED_PWR", B4),
    R("R_LED_CHG", "1.0 kOhm 1%", "LED_CHG", "LED_CHG_A", B4),
    LED("LED2", "Green LED (CHG)", "GND", "LED_CHG_A", B4),
    R("R_LED_FAULT", "1.0 kOhm 1%", "LED_FAULT", "LED_FAULT_A", B4),
    LED("LED3", "Red LED (FAULT)", "GND", "LED_FAULT_A", B4),
    R("R_PG_EF", "100 kOhm 1%", "EF_PG", "3V3", B4),
])

group(B4, "Debug / programming connectors", [
    comp("J3", "NTC probe", "Connector_Generic:Conn_01x02",
         "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         {1: "NTC_DIV", 2: "GND"}, B4),
    comp("J4", "SWD", "Connector_Generic:Conn_01x05",
         "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
         {1: "3V3", 2: "SWDIO", 3: "SWCLK", 4: "NRST", 5: "GND"}, B4),
    comp("J5", "UART debug", "Connector_Generic:Conn_01x03",
         "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
         {1: "DBG_TX", 2: "DBG_RX", 3: "GND"}, B4),
])

ALL_COMPONENTS = []
for g in GROUPS:
    for c in g["comps"]:
        ALL_COMPONENTS.append(c)

BLOCKS = {
    B1: dict(title="1.  POWER STAGE", subtitle="LM5116 synchronous buck, 18-30 V in, 12 V / 14.4 V out, 8 A"),
    B2: dict(title="2.  INPUT & BATTERY PROTECTION", subtitle="Ideal diodes, TVS, fuse, reverse-battery FET, eFuse"),
    B3: dict(title="3.  AUXILIARY POWER & SENSING", subtitle="5V_AUX / 3V3 / 3V0 VREF, dividers, current and NTC sense"),
    B4: dict(title="4.  MCU & MPPT CONTROL", subtitle="STM32G431, DAC feedback injection, status, debug"),
}
