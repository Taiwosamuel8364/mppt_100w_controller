#!/usr/bin/env python3
"""Phase 3 calculations: 100 W MPPT controller (control, sensing, auxiliary power).

Inputs are from phase1_power_stage.md, phase2_protection.md and the
manufacturer datasheets cited in phase3_control.md. All results are estimates,
not measured or SPICE-verified values.
"""
import math

VREF = 3.0          # external ADC/DAC reference, REF3030 (3.0 V +/-0.2 %)
N_ADC = 12
LSB = VREF / (2 ** N_ADC)
VFB = 1.215         # LM5116 FB reference
RFB_UP, RFB_LO = 110e3, 10.2e3   # phase-1 R_FB1 (upper) / R_FB2 (lower)

print("=" * 78)
print("1. VOLTAGE SENSE DIVIDERS (0.1 %, 0603)")
print("=" * 78)

def divider(name, rtop, rbot, vlist, vnom, rser=1_000, cfilt=10e-9):
    ratio = (rtop + rbot) / rbot
    rth = rtop * rbot / (rtop + rbot)
    print(f"\n{name}: Rtop={rtop/1e3:.1f} k, Rbot={rbot/1e3:.1f} k  ratio={ratio:.3f}:1")
    print(f"  Thevenin = {rth/1e3:.2f} k, divider current @ {vnom} V = {vnom/(rtop+rbot)*1e6:.1f} uA, "
          f"P @ {vnom} V = {vnom**2/(rtop+rbot)*1e3:.2f} mW")
    for v in vlist:
        print(f"  VIN={v:5.2f} V -> VADC={v/ratio:5.3f} V  ({v/ratio/LSB:6.1f} LSB, {v/ratio/VREF*100:5.1f} % FS)")
    print(f"  LSB referred to input = {LSB*ratio*1e3:.2f} mV/LSB")
    fc = 1 / (2 * math.pi * (rth + rser) * cfilt)
    print(f"  RC filter: {rser/1e3:.1f} k + {cfilt*1e9:.0f} nF -> fc = {fc:.0f} Hz")
    return ratio

r_pv = divider("PV_PROT sense (PA0, ADC1_IN1)", 150e3, 10.0e3, [18, 24, 30, 48.4], 30.0)
r_bat = divider("BAT_PROT sense (PA1, ADC1_IN2)", 100e3, 20.0e3, [10.0, 12.0, 14.32, 14.4, 16.76, 18.0], 14.4)
r_bout = divider("BAT_OUT sense (PA6, ADC2_IN3)", 499e3, 100e3, [10.0, 12.0, 14.4, 16.76, 18.0], 14.4)
print(f"\nBAT_OUT divider dark current at 14.4 V: {14.4/599e3*1e6:.1f} uA (phase-2 battery dark current ~200 uA)")

print("\n" + "=" * 78)
print("2. CURRENT SENSE")
print("=" * 78)
r_in, gain = 5e-3, 50.0
print(f"Panel current: R_CS_IN={r_in*1e3:.0f} mOhm, INA240A2 gain={gain:.0f} V/V -> {r_in*gain:.3f} V/A")
for i in [0.5, 2, 3.43, 4.27, 5.67, 6.54, 8.0, 12.0]:
    print(f"  I={i:5.2f} A -> {i*r_in*gain:5.3f} V ({i*r_in*gain/LSB:6.0f} LSB); shunt drop {i*r_in*1e3:5.1f} mV")
print(f"  ADC full scale = {VREF/(r_in*gain):.2f} A; LSB = {LSB/(r_in*gain)*1e3:.2f} mA")
print(f"  INA240 offset 25 uV max -> {25e-6*gain*1e3:.2f} mV at output -> {25e-6/r_in*1e3:.1f} mA input-referred; gain error 0.2 % max")
r_imon, g_imon = 1_000.0, 243e-6
print(f"\nBattery current: TPS25983 IMON, R_IMON={r_imon:.0f} Ohm, gain={g_imon*r_imon:.4f} V/A")
for i in [1, 4, 8, 10.6, 12.18, 12.35, 13.4]:
    print(f"  I={i:5.2f} A -> {i*g_imon*r_imon:5.3f} V")
print(f"  ADC full scale = {VREF/(g_imon*r_imon):.2f} A; LSB = {LSB/(g_imon*r_imon)*1e3:.2f} mA")
print("  IMON recommended max 3.3 V (VIN>5 V) -> 13.6 A; ADC clips at 12.35 A; eFuse ILIM min 10.6 A after 2.2 ms")
print(f"  Phase-1 R_CS_OUT peak sense 9.66 A x 7 mOhm = {9.66*7e-3*1e3:.1f} mV (used only by LM5116 CS/CSG)")

print("\n" + "=" * 78)
print("3. NTC THERMISTOR (10 k, B=3435, 15 k pull-up from VREF 3.0 V)")
print("=" * 78)
R25, B, Rpu, T0 = 10e3, 3435.0, 15e3, 298.15
rntc = lambda tc: R25 * math.exp(B * (1 / (tc + 273.15) - 1 / T0))
vntc = lambda tc: VREF * rntc(tc) / (Rpu + rntc(tc))
for tc in [-20, -10, 0, 25, 40, 50, 60, 70]:
    r, v = rntc(tc), vntc(tc)
    print(f"  T={tc:4d} C  Rntc={r/1e3:7.2f} k  V={v:5.3f} V  ({v/LSB:5.0f} LSB)  P_ntc={v*v/r*1e3:5.2f} mW")
for tc in [0, 25, 50]:
    d = vntc(tc + 0.5) - vntc(tc - 0.5)
    print(f"  dV/dT at {tc} C = {d*1e3:.2f} mV/C -> {abs(LSB/d):.3f} C/LSB")
print(f"  Divider current @ 25 C = {(VREF/(Rpu+R25))*1e6:.0f} uA, self-heating in NTC = {vntc(25)**2/R25*1e3:.2f} mW")

print("\n" + "=" * 78)
print("4. LM5116 FB INJECTION (DAC1_OUT1 -> 10k/100nF -> BAT54 -> R_INJ -> FB)")
print("=" * 78)
VOUT_SET = VFB * (1 + RFB_UP / RFB_LO)
print(f"Hardware setpoint (no injection): {VOUT_SET:.3f} V")
DAC_MIN, DAC_MAX = 0.2, 2.8   # STM32G4 buffered DAC: 0.2 V .. VREF+ - 0.2 V
R_INJ, Vf = 40.2e3, 0.30
print(f"Buffered DAC range 0.2..{DAC_MAX} V; R_INJ={R_INJ/1e3:.1f} kOhm; diode drop Vf={Vf:.2f} V (estimate)")
print("\n V_DAC   I_inj(uA)   VOUT_set(V)")
for vd in [0.2, 1.5, 1.52, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8]:
    i = max(0.0, vd - Vf - VFB) / R_INJ
    print(f" {vd:5.2f}   {i*1e6:8.2f}    {VOUT_SET - RFB_UP*i:8.3f}")
imax = max(0.0, DAC_MAX - Vf - VFB) / R_INJ
print(f"\nMax injection at V_DAC={DAC_MAX} V: {imax*1e6:.2f} uA -> VOUT_min = {VOUT_SET - RFB_UP*imax:.3f} V")
print(f"VOUT_min must stay above U3 UVLO worst-case max 9.94 V -> margin {VOUT_SET - RFB_UP*imax - 9.94:.2f} V")
print(f"V_DAC for 14.32 V: {VFB+Vf:.2f} V; for 12.0 V: {VFB+Vf+(VOUT_SET-12.0)/RFB_UP*R_INJ:.3f} V; "
      f"for 10.8 V: {VFB+Vf+(VOUT_SET-10.8)/RFB_UP*R_INJ:.3f} V")
print(f"DAC LSB {LSB*1e3:.3f} mV -> dVOUT = {LSB*RFB_UP/R_INJ*1e3:.2f} mV/LSB")
for req in [25, 35, 45, 70]:
    print(f"  Clamped-battery region, R_eq={req} mOhm: {LSB*RFB_UP/R_INJ/req*1e6:.0f} mA per DAC LSB; "
          f"0.1 V setpoint = {0.1/req*1e3:.1f} A")
print(f"DAC filter: 10 k + 100 nF -> fc = {1/(2*math.pi*10e3*100e-9):.0f} Hz, tau = {10e3*100e-9*1e3:.1f} ms")

print("\n" + "=" * 78)
print("5. LM5116 ERROR-AMP COMPENSATION (type II: R_COMP + C_COMP in series, C_HF in parallel, COMP-FB)")
print("=" * 78)
COUT, RS, A, fsw, IL = 680e-6, 7e-3, 10.0, 150e3, 8.0
print("EA gain (mid-band) = R_COMP / R_FB1(upper, 110 k)")
print("G_MOD(s) = (R_eq/(A*RS)) / (1 + s*R_eq*COUT);  RHP zero = VOUT/(2*pi*Iout*L)")
RCOMP, CCOMP, CHF = 180e3, 6.8e-9, 10e-12
fz = 1 / (2 * math.pi * RCOMP * CCOMP)
frhp = 14.4 / (2 * math.pi * IL * 15e-6)
print(f"\nInitial values: R_COMP={RCOMP/1e3:.0f} k, C_COMP={CCOMP*1e9:.1f} nF, C_HF={CHF*1e12:.0f} pF -> fZEA={fz:.1f} Hz, fP2={fz*CCOMP/CHF/1e3:.1f} kHz")
print(f"RHP zero at 8 A = {frhp/1e3:.1f} kHz; ESR zero ~ {1/(2*math.pi*7e-3*COUT)/1e3:.0f} kHz")
print("\n R_eq(mOhm)  fP_mod(Hz)   fc(Hz)   PM(deg)")
def loop(mOhm):
    Req = mOhm * 1e-3
    fp = 1 / (2 * math.pi * Req * COUT)
    best = None
    prev = None
    for k in range(1, 200000):
        f = 10 ** (k / 20000 * 6 - 1)   # 0.1 Hz .. 1 MHz
        # modulator
        gm = (Req / (A * RS)) / complex(1, f / fp)
        # EA: (R_COMP/R_FB_UP) * (1 + fz/(j f)) * 1/(1 + j f/fp2)
        fp2 = fz * CCOMP / CHF
        gea = (RCOMP / RFB_UP) * (1 + fz / complex(0, f)) / complex(1, f / fp2)
        # include RHP zero (1 - s/wz)
        grhp = (1 - complex(0, f / frhp))
        T = gm * gea * grhp
        if prev and abs(T) <= 1 and abs(prev[1]) > 1:
            # interpolate log
            f0, T0 = prev
            w = (math.log10(abs(T0)) - 0) / (math.log10(abs(T0)) - math.log10(abs(T)))
            fc = f0 * (f / f0) ** w
            Tfc = T0 * (f / f0) ** w if False else T0
            ph = math.degrees(math.atan2(-(gm.imag), gm.real) if False else 0)
            # phase at fc from linear interpolation of unwrapped phase is messy; compute at f
            ph = math.degrees(math.atan2(T.imag, T.real))
            return f, fp, (180 + ph)
        prev = (f, T)
    return None, fp, None
for req in [1800, 200, 80, 50, 25]:
    fc, fp, pm = loop(req)
    print(f" {req:9d}  {fp:9.0f}   {fc:7.0f}   {pm:6.1f}")
print("  (1.8 Ohm = resistive full-load bench case; 25-80 mOhm = battery + cable + battery internal resistance)")
print("  Tune R_COMP/C_COMP on the real battery and cable; values are placeholders until loop measurement.")
print(f"  Divider current 14.32 V / 120.2 k = {14.32/120.2e3*1e6:.0f} uA; R_FB1||R_FB2 = {RFB_UP*RFB_LO/(RFB_UP+RFB_LO)/1e3:.2f} k")

print("\n" + "=" * 78)
print("6. AUXILIARY POWER BUDGET")
print("=" * 78)
i_mcu, i_ina, i_led, i_misc = 27e-3, 2.6e-3, 2 * 1.3e-3, 0.5e-3
# MCU 27 mA: 170 MHz run ~25.5 mA typ (DS12589 Table 21) + ADC/DAC/peripherals allowance
i_3v3 = i_mcu + i_ina + i_led + i_misc
qg5, qg74 = 20e-9, 35e-9
i_gate, i_gate74 = 2 * qg5 * fsw, 2 * qg74 * fsw
i_vcc_bias = 4.5e-3   # VCCX=5 V: IBIAS drops 5-7 mA -> 1.2-1.7 mA; ~4-5 mA of VCC bias now drawn from VCCX
i_vccx = i_gate + i_vcc_bias
i_ldo = i_3v3 + 50e-6
i_5v = i_ldo + i_vccx + 1.3e-3
print(f"3V3: MCU {i_mcu*1e3:.0f} + INA240 {i_ina*1e3:.1f} + LEDs {i_led*1e3:.1f} + misc {i_misc*1e3:.1f} = {i_3v3*1e3:.1f} mA")
print(f"Gate drive @ VCC=5 V: 2 x 20 nC x 150 kHz = {i_gate*1e3:.2f} mA (phase-1 estimate @7.4 V: {i_gate74*1e3:.2f} mA)")
print(f"VCCX load = gate drive {i_gate*1e3:.2f} + VCC bias ~{i_vcc_bias*1e3:.1f} = {i_vccx*1e3:.1f} mA")
print(f"5V_AUX: LDO {i_ldo*1e3:.1f} + VCCX {i_vccx*1e3:.1f} + PWR LED 1.3 = {i_5v*1e3:.1f} mA -> {5.08*i_5v*1e3:.0f} mW")
print(f"3V3 LDO dissipation = {(5.08-3.3)*i_3v3*1e3:.0f} mW; 5V rail power delivered = {5.08*i_5v*1e3:.0f} mW")
p_p1 = 30 * (6e-3 + i_gate74)
p_vccx = 30 * 1.7e-3 + 5.08 * i_vccx / 0.85
print(f"LM5116 bias+gate from 30 V VIN without VCCX (phase 1): {p_p1*1e3:.0f} mW")
print(f"With VCCX=5V_AUX: VIN bias {30*1.7e-3*1e3:.0f} mW + VCCX load via aux @85% {5.08*i_vccx/0.85*1e3:.0f} mW = {p_vccx*1e3:.0f} mW")
print(f"LM5116-only saving: {(p_p1-p_vccx)*1e3:.0f} mW ({100*(p_p1-p_vccx)/115.2:.2f} %-pt of 115.2 W)")
aux_from_pv = 5.08 * i_5v / 0.85
new_total = 30 * 1.7e-3 + aux_from_pv
print(f"Net system vs phase-1 estimate (adds MCU/sense/LED load): {(p_p1-new_total)*1e3:.0f} mW "
      f"({100*(p_p1-new_total)/115.2:.2f} %-pt); aux rail draws ~{aux_from_pv*1e3:.0f} mW from PV")
# 12 V alternative
i_gate10 = 2 * 41e-9 * fsw
p_12 = 30 * 1.7e-3 + (12.0 * (i_gate10 + i_vcc_bias)) / 0.85
print(f"Optional 12 V rail alternative: gate drive {i_gate10*1e3:.1f} mA, {p_12*1e3:.0f} mW from PV (worse than 5 V by ~{(p_12-p_vccx)*1e3:.0f} mW) + extra converter")
# LM5164
VOUT_AUX = 1.2 * (1 + 453e3 / 140e3)
RRON = 5.15 * 2500 / 300.0
print(f"\nLM5164 aux: RFB1=453k/RFB2=140k -> VOUT={VOUT_AUX:.3f} V; R_RON for 300 kHz using 5.0 V: {5.0*2500/300:.1f} k (E96 42.2 k)")
print(f"  Worst-case VOUT min (ref 1.181 V, 0.1 % R): {1.181*(1+453*0.999/(140*1.001)):.3f} V; "
      f"VCC after VCCX switch @10 mA: {1.181*(1+453*0.999/(140*1.001)) - 6.2*0.010:.2f} V (UVLO max 4.7 V)")
fsw_aux = 5.083 * 2500 / 42.2 * 1e3   # Hz, datasheet eq. 1 with R_RON = 42.2 kOhm
for vin in [18, 24, 30]:
    d = 5.083 / vin
    ton = d / fsw_aux
    di = 5.083 / (fsw_aux * 68e-6) * (1 - d)
    rip = ton * (vin - 5.083) / (453e3 * 1e-9)
    print(f"  VIN={vin} V: fSW={fsw_aux/1e3:.1f} kHz, D={d:.3f}, tON={ton*1e6:.2f} us, dIL={di*1e3:.0f} mA, type-3 FB ripple={rip*1e3:.1f} mV")
print(f"  CA_min = {10/(300e3*(453e3*140e3/(453e3+140e3)))*1e12:.0f} pF (use 1000 pF), RA=453 k, CB >= {75e-6/(3*453e3)*1e12:.0f} pF (use 56 pF)")
print(f"  EN/UVLO divider 1.00 M / 100 k: rising {1.5*11:.1f} V, falling {1.4*11:.1f} V, divider current @30 V {30/1.1e6*1e6:.0f} uA")
print(f"  Aux draw from PV ~ {5.08*i_5v/0.85*1e3:.0f} mW (85 % assumed); LDO loss {((5.08-3.3)*i_3v3)*1e3:.0f} mW")

print("\n" + "=" * 78)
print("7. LM5116 UVLO / EN / HICCUP / SOFT-START")
print("=" * 78)
RUV1, RUV2, CU = 124e3, 10e3, 1e-6   # C_UVLO = 1.0 uF, datasheet: CFT >= 1 uF for sustained short-circuit protection
rth = RUV1 * RUV2 / (RUV1 + RUV2)
for vin in [18, 30]:
    veq = vin * RUV2 / (RUV1 + RUV2) + 5e-6 * rth
    toff = rth * CU * math.log((veq - 0.2) / (veq - VFB))
    print(f"  VIN={vin} V: UVLO node={veq:.3f} V; hiccup off-time with C_UVLO=1.0 uF ~ {toff*1e3:.2f} ms (tau={rth*CU*1e3:.2f} ms)")
print(f"  UVLO pulldown: pin = {((30*RUV2/(RUV1+RUV2)+5e-6*rth)*210/(rth+210))*1e3:.0f} mV (< 200 mV)")
vin_rise = (VFB - 5e-6 * rth) * (RUV1 + RUV2) / RUV2
print(f"  VIN UVLO rising ~ {vin_rise:.2f} V, falling ~ {vin_rise-0.1*(RUV1+RUV2)/RUV2:.2f} V")
print(f"  EN pull-up 100 k to 5V_AUX: EN = {5.08-1e-6*100e3:.2f} V (>3.3 V required)")
print(f"  Soft-start C_SS=0.1 uF, 11 uA -> {1.215*0.1e-6/11e-6*1e3:.1f} ms")

print("\n" + "=" * 78)
print("8. ADC RESOLUTION SUMMARY (12-bit, VREF 3.0 V, LSB 0.732 mV)")
print("=" * 78)
print(f"  PV_PROT       : {LSB*r_pv*1e3:.2f} mV/LSB")
print(f"  BAT_PROT      : {LSB*r_bat*1e3:.2f} mV/LSB")
print(f"  BAT_OUT       : {LSB*r_bout*1e3:.2f} mV/LSB")
print(f"  I_PV (INA240) : {LSB/(r_in*gain)*1e3:.2f} mA/LSB")
print(f"  I_BAT (IMON)  : {LSB/(g_imon*r_imon)*1e3:.2f} mA/LSB")
print(f"  NTC @25 C     : {LSB/abs(vntc(24.5)-vntc(25.5)):.3f} C/LSB")
print("\nDONE")
