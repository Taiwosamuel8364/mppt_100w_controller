# PHASE 3 — CONTROL, SENSING AND AUXILIARY POWER SCHEMATIC SPECIFICATION
100 W MPPT solar charge controller — LM5116 buck, 18–30 V in, 12 V nominal / 14.4 V max out, 8 A max

Scope: schematic-level specification only. No KiCad files, no symbol/footprint
generation, no ERC, no SPICE, no layout, no bench measurement.
Context: phase1_power_stage.md and phase2_protection.md (same directory).
Arithmetic: every calculated number below is produced by phase3_calculations.py
(same directory). Values are estimates; datasheet facts are cited in section 13.

Status of evidence:
- Pin names/numbers, thresholds, pin functions and ratings were taken from the
  manufacturer datasheets listed in section 13 (LM5116 SNVS499I, INA240 SBOS662C,
  STM32G431 DS12589 Rev 6, LM5164 SNVSAU4D, TPS7A20 SBVS338H, REF3030 SBVS032,
  TPS25983 SLVSHH5C, CSD18540Q5B SLPS488B, WSL3637 Doc 30099, BAT54S, 2N7002L).
- Resistor/capacitor values, thresholds, ranges and the power budget were calculated
  in this phase and are estimates, not measured or simulated results.
- Specialist guidance applied: embedded-hardware-engineer (power tree, interface
  boundaries, testability) and power-electronics-engineer (gate-drive bias budget,
  shunt location, loop compensation, COT ripple injection).
- Nothing in this document has been verified in KiCad, ERC, SPICE or on hardware.

--------------------------------------------------------------------------------
## 1. REQUIREMENTS COVERED

(1) Auxiliary rail: wide-input step-down from PV (18–30 V) to 5 V and 3.3 V for MCU,
    current-sense amplifier and logic; optional external bias to offload the LM5116
    VCC LDO (10.5 mA gate-drive estimate vs. 15 mA minimum VCC current limit).
(2) Precision resistor dividers scaling PV_PROT and BAT_PROT (plus BAT_OUT) into the
    MCU ADC range, with RC filtering and clamp protection.
(3) High-side current-sense amplifier (INA240A2, 50 V/V, common mode -4 to 80 V)
    Kelvin-connected to R_CS_IN; battery/output current from TPS25983 IMON.
(4) MPPT and CC/CV control interface: MCU adjusts the LM5116 FB node by DAC current
    injection; digital outer loops for CV, CC and MPPT.
(5) Battery NTC temperature sensing, Phase-2 protection enable/status interface,
    status LEDs.
(6) Complete MCU pin-and-net mapping table (section 10).

--------------------------------------------------------------------------------
## 2. ENGINEERING ASSUMPTIONS (explicit; not user requirements)

- MCU: STM32G431CBT6, LQFP48, 170 MHz Cortex-M4F, 2 x 12-bit ADC, 2 buffered DAC
  channels (PA4, PA5), 128 KB flash. Selected because the design needs ADC + a clean
  analog control output; the DAC is preferred over filtered PWM for the FB injection.
- ADC/DAC full scale: external 3.0 V reference (REF3030). VDDA = 3.3 V. This gives
  defined scaling and 0.2 % reference accuracy; the 3.3 V LDO alone would add 1.5 %.
- Auxiliary rail is powered from the PV side only. The board is dead at night; the
  MCU loses power at night and reboots at sunrise. Nothing except the BAT_OUT sense
  divider (24 uA) is added to the Phase-2 battery dark current (~200 uA).
- Battery profiles are firmware parameters. Defaults assumed: 12 V lead-acid
  (6 cells), absorption/CV 14.30 V at 25 °C with -18 mV/°C above 25 °C, float
  13.50 V, charge inhibit below 0 °C and above 50 °C. LiFePO4 4S profile optional:
  CV 14.0 V, no temperature coefficient, inhibit below 0 °C. These values are the
  author's proposal and must be confirmed by the user.
- Ambient inside the enclosure -20 to +60 °C (same as Phase 2). Loops are digital and
  run at a 1 ms tick; MPPT perturbation period 100–500 ms.
- The LM5116 inner loop is tuned for the battery-clamped load, not only a resistor;
  section 8.3 gives initial values that must be confirmed on the bench.
- Panel: 100 W-class, Voc <= 30 V, Isc <= 8 A, Vmp typically 17–18 V at 25 °C.

--------------------------------------------------------------------------------
## 3. NET DEFINITIONS

New nets (all other power-path nets are defined in Phase 1 / Phase 2):

Net            Meaning                                              Source
-------------  ---------------------------------------------------  --------------------------
BUCK_VIN       Phase-1 input-capacitor node, after R_CS_IN         phase 1 (R_CS_IN load side)
5V_AUX         Auxiliary 5 V rail, 5.08 V nominal                  U8 LM5164 output
3V3            Digital/analog 3.3 V rail                           U9 TPS7A20 output
3V3_A          Filtered 3.3 V analog supply (VDDA, INA240 VS)      FB2 from 3V3
VREF_3V0       Precision 3.0 V ADC/DAC reference and NTC supply    U10 REF3030 output
VCCX_5V        Filtered 5V_AUX feeding LM5116 VCCX                 FB1 from 5V_AUX
PV_DIV         PV sense divider tap                                 R_PV1 / R_PV2
PV_SENSE       Filtered PV sense at MCU                             R_PV3 / C_PV
BAT_DIV        BAT_PROT sense divider tap                           R_BAT1 / R_BAT2
BAT_SENSE      Filtered BAT_PROT sense at MCU                       R_BAT3 / C_BAT
BO_DIV         BAT_OUT sense divider tap                            R_BO1 / R_BO2
BATOUT_SENSE   Filtered BAT_OUT sense at MCU                        R_BO3 / C_BO
NTC_DIV        NTC divider tap (J3 pin 1)                           R_NTC1 / NTC
TEMP_SENSE     Filtered NTC sense at MCU                            R_NTC2 / C_NTC
R_CS_IN_E1     Kelvin sense at PV_PROT end of R_CS_IN              R_CS_IN E1
R_CS_IN_E2     Kelvin sense at BUCK_VIN end of R_CS_IN             R_CS_IN E2
IPV_AMP        INA240A2 output before RC filter                      U6 pin 8
I_PV_SENSE     Filtered panel-current signal at MCU                 R_IPV1 / C_IPV1
I_BAT_SENSE    Filtered TPS25983 IMON signal at MCU                 R_IMON1 / C_IMON1
UVLO_MON       Filtered LM5116 UVLO pin monitor at MCU              R_UVLO1 / C_UVLO1
LM_FB          LM5116 FB node (divider, compensation, injection)    U1 pin 8
DAC_FB         MCU DAC output                                        U11 pin 12 (PA4)
DAC_F          DAC RC-filtered node                                  R_DAC / C_DAC
FB_INJ         Injection diode cathode                              D3 K / R_INJ
LM5116_EN      LM5116 EN pin (high = run)                            U1 pin 4 / Q7 D
LM_EN_G        Q7 gate                                              R_EN2 / R_EN3 / Q7 G
LM_EN_N        MCU enable output (low = run, Hi-Z/high = off)        U11 pin 44 (PB7)
EF_DIS         MCU eFuse disconnect output (high = disconnect)       U11 pin 42 (PB5)
EF_DIS_G       Q8 gate                                              R_EF1 / R_EF2 / Q8 G
EF_PG          TPS25983 PG (open-drain, pulled up to 3V3)           U3 pin 13
AUX_PG         LM5164 PGOOD (open-drain, pulled up to 3V3)          U8 pin 6
LED_CHG        Charge LED drive                                     U11 pin 46 (PB9)
LED_FAULT      Fault LED drive                                      U11 pin 39 (PA15)
SWDIO/SWCLK    Debug data/clock                                      U11 pins 37/38
NRST           MCU reset                                            U11 pin 7
BOOT0          MCU boot select                                      U11 pin 45
DBG_TX/DBG_RX  USART1 debug                                         U11 pins 31/32
AUX_SW/BST     LM5164 switch node / bootstrap                        U8 pins 8/7
AUX_RAMP       LM5164 Type-3 ripple node                            R_ARA / C_ACA / C_ACB
AUX_FB         LM5164 feedback node                                 R_AFB1 / R_AFB2 / C_ACB
AUX_EN         LM5164 EN/UVLO node                                  R_AUV1 / R_AUV2
AUX_RON        LM5164 on-time node                                  R_ARON
PWM_FB_ALT     Optional PWM backup at MCU                           U11 pin 22 (PB10)

--------------------------------------------------------------------------------
## 4. ARCHITECTURE OVERVIEW

  PV_PROT ──┬── R_CS_IN (5 mOhm) ──► BUCK_VIN ──► phase-1 buck (U1 LM5116) ──► VOUT
            │                          │  │
            │                          │  └──► U8 LM5164 ──► 5V_AUX ──┬──► FB1 ──► VCCX_5V ──► U1 VCCX
            │                          │                           │
            │                          │                           ├──► U9 TPS7A20 ──► 3V3 ──┬──► U11 VDD
            │                          │                           │                       ├──► FB2 ──► 3V3_A ──► U11 VDDA, U6 VS
            │                          │                           └──► U10 REF3030 ──► VREF_3V0 ──► U11 VREF+, NTC pull-up
            │                          │
            │                          └── (R_CS_IN Kelvin E1/E2) ──► U6 INA240A2 ──► I_PV_SENSE (PA2)
            │
            └──► R_PV1/R_PV2 ──► PV_SENSE (PA0)

  BAT_PROT ──► R_BAT1/R_BAT2 ──► BAT_SENSE (PA1)          BAT_OUT ──► R_BO1/R_BO2 ──► BATOUT_SENSE (PA6)
  EF_IMON (U3 pin 9) ──► R_IMON1/C_IMON1 ──► I_BAT_SENSE (PA3)     NTC (J3) ──► TEMP_SENSE (PA7)
  U3 PG ──► EF_PG (PA8)      U8 PGOOD ──► AUX_PG (PB6)     U1 UVLO ──► UVLO_MON (PB0)

  U11 PA4 (DAC1_OUT1) ──► R_DAC 10k ──► C_DAC 100n ──► D3 BAT54 ──► R_INJ 40.2k ──► LM5116 FB
  U11 PB7 ──► R_EN3 ──► Q7 ──► U1 EN (R_EN1 pull-up to 5V_AUX; R_EN2 pull-up on Q7 gate)
  U11 PB5 ──► R_EF1 ──► Q8 ──► U3 pin 6 EF_EN (R_EF2 pull-down on Q8 gate)
  U11 PB9 / PA15 ──► LED_CHG / LED_FAULT       5V_AUX ──► R_LED_PWR ──► LED_PWR

Adjacent-block dependencies: Phase 1 U1 support components (COMP, UVLO capacitor, VOUT
pin, VCCX, EN) are specified here because they are part of the control loop. Phase 2
U3 pin 13 (PG, previously NC) is now used, and Q8 is added on EF_EN.

--------------------------------------------------------------------------------
## 5. AUXILIARY POWER

### 5.1 Power tree and load budget

  5V_AUX (5.08 V) ──┬─ U9 TPS7A20 3.3 V LDO ── 3V3 (32.7 mA)
                    ├─ FB1 ── VCCX_5V ── U1 VCCX (10.5 mA: 6.0 mA gate drive + ~4.5 mA VCC bias)
                    └─ LED_PWR (1.3 mA)
  Total 5V_AUX load ~44.5 mA = 226 mW. At an assumed 85 % LM5164 efficiency the rail
  draws ~266 mW from PV (0.23 % of 115.2 W).

  3V3 loads: U11 MCU 27 mA (170 MHz run ~25.5 mA typ, DS12589 Table 21, + ADC/DAC
  allowance), U6 INA240 2.6 mA max, LED_CHG/LED_FAULT 2.6 mA, misc 0.5 mA = 32.7 mA.

  Why the 5V_AUX rail is tapped for VCCX instead of adding a 10–12 V rail:
  - LM5116 VCCX turns the internal LDO off when VCCX > 4.5 V typ (4.3–4.7 V) and
    connects VCCX to VCC through a switch (3.8–6.2 Ohm). VCCX is recommended 4.75–15 V.
    With 5.08 V nominal (4.995 V worst case), VCC = 4.93 V minimum, above the 4.7 V
    VCC UVLO maximum and the 4.5 V SS-hold threshold. The maximum oscillator frequency
    with VCCX < 6 V is 750 kHz; 150 kHz is used.
  - Datasheet evidence: IBIAS falls from 5–7 mA (VCCX = 0 V) to 1.2–1.7 mA (VCCX = 5 V)
    at VIN = 48 V; the gate-drive current is then supplied from VCCX and may exceed the
    15 mA internal LDO limit (DS section 7.2.2.11).
  - Gate charge at 4.5 V is 20 nC typ / 26 nC max (CSD18540Q5B), so at VCC = 5 V
    the gate-drive current is 2 x 20 nC x 150 kHz = 6.0 mA, versus 10.5 mA in the
    Phase-1 7.4 V estimate. Qg at 10 V is 41 nC -> 12.3 mA, which would make a 12 V rail
    worse: 12 V x (12.3 + 4.5) mA / 0.85 = 237 mW from PV versus 63 mW at 5 V, for only
    ~0.02–0.07 W lower FET conduction loss (hot RDS(on) estimate). A separate 12 V converter would also add cost
    and board area. 5V_AUX is therefore the baseline; a 12 V rail is recorded as a
    rejected option, not a placeholder.
  - Trade-off: at VGS = 4.5–5 V, RDS(on) is 2.6 mOhm typ / 3.3 mOhm max versus
    1.8/2.2 mOhm at 10 V, so Q1/Q2 conduction rises by roughly 0.07 W (estimate
    using a 1.35 hot factor). Net system effect vs. the Phase-1 estimate: the LM5116
    VIN draw falls from 495 mW to 51 mW, the aux rail draws 266 mW from PV including
    the MCU/sense load, so the net saving is ~178 mW (+0.15 percentage points of
    115.2 W) while removing the 15 mA LDO margin risk. All estimates.

### 5.2 U8 — 5V_AUX buck, LM5164DDAR (SO PowerPAD-8 DDA)

  Pin  Name      Net        Connection
  ---  --------  ---------  ------------------------------------------------------------
  1    GND       GND        GND; exposed pad (EP) to GND
  2    VIN       BUCK_VIN   C_AIN1, C_AIN2 2.2 uF 100 V X7R 1210 to GND (local)
  3    EN/UVLO   AUX_EN     R_AUV1 1.00 MOhm BUCK_VIN-AUX_EN; R_AUV2 100 kOhm AUX_EN-GND;
                            C_AUV 10 nF AUX_EN-GND
  4    RON       AUX_RON    R_ARON 42.2 kOhm AUX_RON-GND
  5    FB        AUX_FB     R_AFB1 453 kOhm 0.1 % 5V_AUX-AUX_FB; R_AFB2 140 kOhm 0.1 %
                            AUX_FB-GND; C_ACB 56 pF AUX_RAMP-AUX_FB
  6    PGOOD     AUX_PG     R_PG_AUX 100 kOhm AUX_PG-3V3 (open-drain)
  7    BST       AUX_BST    C_ABST 2.2 nF 50 V X7R AUX_BST-AUX_SW
  8    SW        AUX_SW     L2 68 uH AUX_SW-5V_AUX; R_ARA 453 kOhm AUX_SW-AUX_RAMP;
                            C_ACA 1000 pF C0G AUX_RAMP-5V_AUX
  EP   -         GND        GND

  Output: C_AOUT1, C_AOUT2 22 uF 25 V X7R 1210 5V_AUX-GND; C_AOUT3 100 nF.

  Design values (LM5164 datasheet equations, calculated in phase3_calculations.py):
  - VOUT = 1.2 V x (1 + 453/140) = 5.083 V; worst case 4.995 V (VFB min 1.181 V, 0.1 % R).
  - R_RON = VOUT x 2500 / fSW: 42.2 kOhm gives fSW ~301 kHz (tON 0.94/0.70/0.56 us at
    18/24/30 V; the 50 ns minimum on-time is not approached).
  - L2 = 68 uH (Coilcraft MSS1246T-683MLB, 170 mOhm, 1.8 A - the datasheet example
    part); dIL = 178/196/206 mA at 18/24/30 V. Output current 45 mA, so the converter
    runs in DEM / pulse-skipping at light load, which is the intended low-Iq mode.
  - COT stability needs >= 20 mV in-phase FB ripple. Type-3 network: CA >= 10/(fSW x
    (R_AFB1||R_AFB2)) = 312 pF -> C_ACA 1000 pF; RAxCA selected for ~27–31 mV at FB
    across 18–30 V (calc: 26.7/29.4/30.9 mV); C_ACB 56 pF (>= 75 us/(3 x 453 kOhm)).
    C_ABST must stay 2.2 nF: the LM5164 datasheet warns that a larger bootstrap
    capacitor stresses the internal VCC regulator and can damage the device.
  - EN/UVLO divider: 1.5 V rising x 11 = 16.5 V, 1.4 V falling x 11 = 15.4 V. Divider
    current 27 uA at 30 V. The rail is up before the 18 V minimum input is reached.
  - Input is BUCK_VIN, NOT PV_PROT: U2 (LM74700) has an absolute maximum of 22 nF from
    ANODE to GND (Phase 2 C_IN1), so the 4.4 uF LM5164 input capacitors must not sit on
    PV_PROT. BUCK_VIN already carries the Phase-1 input bank.
    Consequence: the ~9–15 mA aux input current flows through R_CS_IN and is included
    in the panel-current reading. This is physically correct for MPPT (the panel also
    supplies the aux rail) and is a 0.23 % offset at full power; firmware may subtract
    an estimate for display. The PV voltage sense remains on PV_PROT.
  - Loss estimate: not computed in detail (no LM5164 loss model); 85 % efficiency is
    an assumption (0.23 % of rated power). The LM5164 Iq is 10.5 uA typ.

### 5.3 U9 — 3V3 LDO, TPS7A2033PDBVR (SOT-23-5 DBV)

  Pin 1 IN  -> 5V_AUX ; C_LDO1 1 uF 16 V X7R 5V_AUX-GND
  Pin 2 GND -> GND
  Pin 3 EN  -> 5V_AUX (always on)
  Pin 4 NC  -> no connect
  Pin 5 OUT -> 3V3 ; C_LDO2 1 uF + C_LDO3 4.7 uF 3V3-GND
  300 mA, 1.6–6 V input, +/-1.5 % max, 7 uVrms noise, 6.5 uA Iq, stable with 1 uF min.
  Dissipation (5.08 - 3.3) V x 32.7 mA = 58 mW. Input 5.08 V is within 1.6–6.0 V.

### 5.4 U10 — 3.000 V reference, REF3030AIDBZR (SOT-23-3 DBZ)

  Pin 1 IN  -> 5V_AUX ; C_REF1 0.1 uF 5V_AUX-GND
  Pin 2 OUT -> VREF_3V0 ; C_REF2 1 uF VREF_3V0-GND (stable 0.1–22 uF)
  Pin 3 GND -> GND
  3.000 V +/-0.2 %, 50 ppm/°C max, 42 uA Iq, sources 25 mA. Feeds U11 VREF+ (pin 20),
  U11 DAC reference (internally from VREF+) and the NTC pull-up (~120 uA).
  Load check: 25 mA rating >> ~0.2 mA total. Input minimum VREF + 50 mV; 5.08 V ok.

### 5.5 Filters

  FB1: 5V_AUX -> VCCX_5V. Ferrite bead, 600 Ohm @ 100 MHz, >= 500 mA, 0603
       (e.g. Murata BLM18AG601SN1D; verify). C_VCCX1 10 uF + C_VCCX2 100 nF at VCCX_5V.
       Isolates LM5116 gate-drive pulses (6 mA average, ampere peaks supplied by
       Phase-1 C_VCC 1 uF).
  FB2: 3V3 -> 3V3_A. Ferrite bead, 120 Ohm @ 100 MHz, >= 500 mA, 0603
       (e.g. Murata BLM18AG121SN1D; verify). C_VDDA1 1 uF + C_VDDA2 100 nF at 3V3_A.
       Supplies U11 VDDA (pin 21) and U6 VS (pin 5).

### 5.6 Sequencing

  BUCK_VIN rises past 16.5 V -> U8 starts (3 ms internal soft-start) -> 5V_AUX ->
  U9 3V3 -> U11 boots. The LM5116 is held off because Q7's gate is pulled to 5V_AUX
  (R_EN2) while PB7 is high-impedance in reset, so EN is low. Firmware configures the
  DAC to a safe code, then drives LM_EN_N low to release the LM5116. At night BUCK_VIN
  falls below 15.4 V, U8 stops, all rails collapse; the only battery load is the
  BAT_OUT divider (24 uA) plus the Phase-2 network (~200 uA). There is no battery-
  powered state and no RTC; a cold boot at sunrise is expected.

--------------------------------------------------------------------------------
## 6. VOLTAGE SENSING

### 6.1 Dividers (0.1 %, 0603), RC filter and clamp

  Divider values are chosen so that the maximum normal voltage stays below the 3.0 V
  ADC full scale and the TVS-clamped PV surge (48.4 V) stays below the MCU 4.0 V
  absolute maximum on TT_a pins, even before the clamp conducts.

  PV_PROT (PA0, ADC1_IN1):
    R_PV1 150 kOhm 0.1 % PV_PROT-PV_DIV ; R_PV2 10.0 kOhm 0.1 % PV_DIV-GND
    R_PV3 1.0 kOhm PV_DIV-PV_SENSE ; C_PV 10 nF C0G PV_SENSE-GND
    D5 BAT54S: pin 3 (K1/A2) at PV_SENSE, pin 1 (A1) GND, pin 2 (K2) 3V3_A
    Ratio 16.0:1. 18 V -> 1.125 V; 24 V -> 1.500 V; 30 V -> 1.875 V;
    48.4 V (TVS clamp) -> 3.025 V (no clamp conduction, ADC saturated).
    LSB 11.72 mV. Rth 9.38 kOhm, 1 k + 10 nF fc = 1.53 kHz. 188 uA / 5.6 mW at 30 V.

  BAT_PROT (PA1, ADC1_IN2):
    R_BAT1 100 kOhm 0.1 % BAT_PROT-BAT_DIV ; R_BAT2 20.0 kOhm 0.1 % BAT_DIV-GND
    R_BAT3 1.0 kOhm BAT_DIV-BAT_SENSE ; C_BAT 10 nF C0G BAT_SENSE-GND
    D6 BAT54S: pin 3 at BAT_SENSE, pin 1 GND, pin 2 3V3_A
    Ratio 6.0:1. 10 V -> 1.667 V; 12 V -> 2.000 V; 14.4 V -> 2.400 V;
    16.76 V (U3 OVLO typ) -> 2.793 V; 18 V -> 3.000 V. LSB 4.39 mV.
    Rth 16.67 kOhm, 1 k + 10 nF fc = 901 Hz. 120 uA / 1.7 mW at 14.4 V.

  BAT_OUT (PA6, ADC2_IN3):
    R_BO1 499 kOhm 0.1 % BAT_OUT-BO_DIV ; R_BO2 100 kOhm 0.1 % BO_DIV-GND
    R_BO3 1.0 kOhm BO_DIV-BATOUT_SENSE ; C_BO 10 nF C0G BATOUT_SENSE-GND
    D7 BAT54S: pin 3 at BATOUT_SENSE, pin 1 GND, pin 2 3V3_A
    Ratio 5.99:1. 14.4 V -> 2.404 V; 16.76 V -> 2.798 V; 18 V -> 3.005 V.
    LSB 4.39 mV. Rth 83.3 kOhm, 1 k + 10 nF fc = 189 Hz.
    Dark current 24 uA at 14.4 V (adds 12 % to the Phase-2 ~200 uA battery dark
    current). Reverse battery (-14.4 V) drives BO_DIV to -2.40 V; the series path
    (R_BO1 + R_BO3) limits the clamp current to ~23 uA, and the ADC pin sits at
    about -Vf of the BAT54S (~-0.2 to -0.25 V at 25 C; maybe -0.3 V at -20 C), i.e.
    at the TT_a -0.3 V absolute-maximum limit. Reverse battery is an abnormal
    condition; if strict margin at cold is required, raise the divider to
    1.00 MOhm/200 kOhm (12 uA) or add 10 kOhm in series with the clamp GND leg
    (pin 1 of D7). Verify on the bench with a reversed battery.
    Why BAT_OUT and not only BAT_PROT: Phase 2 requires CV sensing to include the
    Q5 + F1 drop (~97 mV at 8 A). BAT_OUT is the true battery terminal.

  Filter design: the 1 kOhm series resistor and 10 nF form the ADC reservoir; the
  BAT_OUT 83 kOhm source needs an ADC sampling time >= 2.5 us (tau = 83 k x 5 pF =
  0.42 us; >= 6 tau). All other sources are below 17 kOhm.

  Clamp notes: TT_a pins are rated -0.3 to 4.0 V absolute maximum (DS12589 Table 14),
  while the ADC conversion range is 0 to VREF+ (3.0 V). Clamping to 3V3_A (3.3 V) plus
  a BAT54S drop (~0.3 V) gives ~3.6 V at the pin during a fault, inside 4.0 V. The
  clamp only conducts for faults above the TVS clamp level. It is not a precision
  clamp and does not affect normal readings (VDDA - Vpin >= 0.3 V for normal
  signals; 0.275 V at PV 48.4 V, where the pin reaches 3.025 V and the diode is
  still reverse-biased and off).

### 6.2 ADC reference and resolution

  12-bit, VREF+ = 3.000 V -> LSB = 0.732 mV (0–4095). 16x oversampling in firmware
  adds 2 bits (14-bit effective, noise-limited).
  PV_PROT 11.72 mV/LSB; BAT_PROT and BAT_OUT 4.39 mV/LSB; NTC 0.026 °C/LSB at 25 °C.

--------------------------------------------------------------------------------
## 7. CURRENT SENSING

### 7.1 Panel current — U6 INA240A2PWR (TSSOP-8 PW) across R_CS_IN

  R_CS_IN (Phase 1 WSL36375L000FEA, 5 mOhm 1 %, 4-terminal) carries the average
  panel current plus the aux input current (section 5.2). Use the WSL3637 E1/E2
  sense terminals (E1 = PV_PROT/current-entry end, E2 = BUCK_VIN end; the datasheet
  names the terminals E1/E2 and I1/I2, there are no pin numbers).

  Pin  Name  Net          Connection
  ---  ----  -----------  ------------------------------------------------------------
  1    NC    GND          reserved; ground or float (ground used)
  2    IN+   R_CS_IN_E1   Kelvin trace to R_CS_IN E1 (supply side, PV_PROT)
  3    IN-   R_CS_IN_E2   Kelvin trace to R_CS_IN E2 (load side, BUCK_VIN)
  4    GND   GND          analog ground star
  5    VS    3V3_A        C_U6 100 nF 3V3_A-GND
  6    REF2  GND          unidirectional, 0 V reference
  7    REF1  GND          unidirectional, 0 V reference
  8    OUT   IPV_AMP      R_IPV1 1.0 kOhm IPV_AMP-I_PV_SENSE; C_IPV1 100 nF
                          I_PV_SENSE-GND; D9 BAT54S pin 3 at I_PV_SENSE, pin 1 GND,
                          pin 2 3V3_A

  Scaling: 5 mOhm x 50 V/V = 0.25 V/A. 6.54 A -> 1.635 V; 8 A -> 2.000 V; ADC full
  scale 12.0 A; LSB 2.93 mA. INA240 offset 25 uV max = 5.0 mA input-referred; gain
  error 0.2 % max. Common mode -4 to 80 V covers 30 V and the 48.4 V TVS clamp;
  the negative clamp is blocked from this node by Q3 (PV_PROT stays positive).
  Supply 2.7–5.5 V (3.3 V used); Iq 1.8 mA typ, 2.6 mA max over temperature.

  Kelvin rules (important):
  - Do NOT add series resistors in IN+/IN-: input bias current is 90 uA typ; a 10 Ohm
    imbalance would add ~0.9 mV (1.8 % at 6.5 A). Route a matched differential pair
    directly from E1/E2 to pins 2/3, away from the switch node and input-capacitor
    ripple currents.
  - The output RC (1 kOhm + 100 nF, fc 1.59 kHz) isolates the 100 nF from the INA240
    output (max capacitive load 1 nF without series R). The clamp sees only the
    filtered node.
  - Offset calibration: with the LM5116 disabled and the panel dark (or via a known
    zero-current state), record the ADC code as the zero-current offset.

### 7.2 Battery / output current — TPS25983 IMON (U3 pin 9, Phase 2)

  Phase 2 R_IMON 1.00 kOhm gives 243 uA/A x 1.00 kOhm = 0.243 V/A (TPS25983 Rev C
  gain 243 uA/A typ, 235.29–249.63 uA/A).
  8 A -> 1.944 V; 10.6 A (ILIM min) -> 2.576 V; 12.18 A (ILIM typ) -> 2.960 V;
  ADC full scale 12.35 A; LSB 3.01 mA; recommended VIMON(max) is 3.3 V for VIN > 5 V.
  Add: R_IMON1 10 kOhm IMON pin-I_BAT_SENSE; C_IMON1 100 nF I_BAT_SENSE-GND;
  D10 BAT54S pin 3 at I_BAT_SENSE, pin 1 GND, pin 2 3V3_A. (TI recommends >= 10 kOhm
  series R on IMON; fc = 159 Hz.) Existing Phase-2 R_IMON stays at 1.00 kOhm.

  Why not R_CS_OUT: it is the LM5116 low-side source shunt. It carries inductor
  current only during the Q2 on-time, so its average is (1-D) x IL x 7 mOhm (a
  duty-dependent value, 0–67.6 mV peak). Recovering battery current would require
  sampling synchronised to the LM5116 switching phase (no sync output; RT/SYNC could
  be driven, but it adds a clock and phase uncertainty) or correcting for (1-D) with
  a switching-ripple-contaminated signal. The TPS25983 IMON output is already a
  continuous, ground-referenced average of the exact battery charge current (U3 is
  in series between VOUT and Q4), so it is used for CC/CV and MPPT bookkeeping.
  R_CS_OUT remains dedicated to the LM5116 CS/CSG Kelvin inputs (Phase 1).

  Caveats: IMON measures U3 current, i.e. battery charge current, not the load
  current drawn directly from the battery terminals (Phase-2 assumption: the load is
  on the battery, not behind this board). IMON = 0 whenever Q4 is off (VOUT below
  BAT_PROT), which is the expected signal during an MPPT scan below battery voltage.
  Gain spread is ~±3 % plus 1 % R_IMON; calibrate against a bench ammeter for
  best CC accuracy.

--------------------------------------------------------------------------------
## 8. MPPT AND CC/CV CONTROL INTERFACE

### 8.1 Concept

  The LM5116 is a fixed-reference voltage-mode buck controller: FB = 1.215 V,
  R_FB1 110 kOhm (VOUT-FB), R_FB2 10.2 kOhm (FB-GND) give a hardware setpoint of
  14.318 V. The MCU shifts the FB node downwards only, by injecting a controlled
  current into FB through a diode:

    PA4 (DAC1_OUT1) -> R_DAC 10 kOhm -> DAC_F -> C_DAC 100 nF to GND
      -> D3 BAT54 (anode DAC_F, cathode FB_INJ) -> R_INJ 40.2 kOhm -> LM_FB

  KCL at FB (FB is the error-amp inverting input, bias current 15 nA typ/500 nA max):
    I_inj = max(0, (V_DAC_F - Vf - 1.215 V) / R_INJ)
    VOUT_set = 14.318 V - R_FB1 x I_inj
  With Vf ~ 0.30 V at <= 40 uA (BAT54, estimate - verify on bench):
    V_DAC 1.52 V -> 14.32 V ; 1.80 V -> 13.54 V ; 2.00 V -> 12.99 V ;
    2.36 V -> 12.00 V ; 2.60 V -> 11.35 V ; 2.80 V -> 10.80 V.
  DAC range: buffered output 0.2 V to VREF+ - 0.2 V = 2.8 V (DS12589 DAC VDAC_OUT).
  VOUT_set range 10.80 to 14.318 V; 2.00 mV per DAC LSB (12-bit, 0.732 mV LSB).
  VOUT_min 10.80 V stays 0.86 V above the U3 UVLO worst-case maximum (9.94 V), so
  an MPPT scan that unloads the output never drops the eFuse UVLO.

  Fail-safe direction: the diode can only pull VOUT down. DAC at 0 V, Hi-Z (reset)
  or an open diode gives the hardware clamp 14.318 V (<= 14.4 V requirement). A DAC
  stuck at 2.8 V gives 10.80 V (under-charge, not over-charge). This is why a
  passive injection is acceptable without a series safety clamp.

  RC filter: 10 kOhm + 100 nF = 159 Hz (tau 1 ms). This sets the DAC update bandwidth;
  the digital outer loops must stay well below it (target <= 20 Hz crossover). The
  10 kOhm also isolates the DAC buffer from the 100 nF (buffered DAC CL max 50 pF
  without series R). The diode is after the RC so the filter sees no load.

  In the clamped-battery region (Q4 conducting, VOUT = BAT_PROT + ~42 mV) the LM5116
  loop behaves as a voltage-controlled current source: the setpoint sits above the
  battery by I x R_eq (R_eq = inductor DCR, FETs, shunt, wiring, battery internal
  resistance, ~25–80 mOhm), so 0.1 V of setpoint corresponds to roughly 1.3–4.0 A.
  The 2 mV DAC step is 29–80 mA of current change. The outer CC loop integrates
  slowly and tolerates this; see 8.3 for loop tuning.

  Optional filtered-PWM backup: R_PWM_ALT (DNP, 1.0 kOhm) from PB10 (TIM2_CH3) to
  DAC_F. If populated instead of the DAC, limit duty to keep the filtered voltage
  <= 2.80 V (the RC does not clamp); 0–100 % would reach 3.3 V and command VOUT ~
  9.4 V, below the U3 UVLO limit.

### 8.2 LM5116 support additions (Phase 1 BOM gaps / control items)

  U1 pin 10 VOUT -> VOUT net (output monitor for the emulated ramp; Phase 1 BOM
    lists no part for it but the pin must be tied to the converter output).
  U1 pin 17 VCCX -> VCCX_5V (section 5.1).
  U1 pin 16 VCC -> C_VCC 1 uF (Phase 1), plus C_VCCX1/C_VCCX2 at VCCX_5V.
  U1 pin 4 EN -> LM5116_EN: R_EN1 100 kOhm 5V_AUX-LM5116_EN; Q7 2N7002LT1G
    (pin 1 G = LM_EN_G, pin 2 S = GND, pin 3 D = LM5116_EN); R_EN2 100 kOhm
    5V_AUX-LM_EN_G; R_EN3 1.0 kOhm LM_EN_N(PB7)-LM_EN_G.
    Truth table: PB7 Hi-Z or high (3.3 V) -> Q7 on -> EN ~0 V -> LM5116 off.
    PB7 low -> gate ~50 mV -> Q7 off -> EN 4.98 V -> LM5116 runs.
    At reset PB7 is Hi-Z, so the converter cannot start before firmware is ready.
  U1 pin 2 UVLO -> existing R_UV1 124 kOhm (BUCK_VIN-UVLO) / R_UV2 10 kOhm (UVLO-GND).
    Add C_UVLO 1.0 uF UVLO-GND (datasheet: CFT >= 1 uF for sustained short-circuit
    protection) and D4 BAV21W-7-F (anode UVLO, cathode BUCK_VIN) to discharge it on
    input loss (datasheet requires the diode across the top resistor when CFT is used).
    Add monitor: R_UVLO1 10 kOhm UVLO-UVLO_MON; C_UVLO1 10 nF UVLO_MON-GND -> PB0.
    Thresholds: VIN rising 15.66 V, falling 14.32 V (with the 5 uA UVLO pull-up);
    UVLO node 1.39 V at 18 V, 2.29 V at 30 V. Hiccup pulldown check: 51 mV < 200 mV.
    Hiccup off-time ~6.2 ms at 30 V, ~17.8 ms at 18 V; soft-start 0.1 uF = 11.0 ms.
    Note: R_UV2 = 10 kOhm is below the datasheet's conservative RUV2 > 500 x VIN(MAX)
    = 15 kOhm rule, although the 200 mV pulldown requirement is met; 191 kOhm/15.0 kOhm
    is the drop-in alternative if strict rule compliance is preferred.
  U1 pin 9 COMP / pin 8 FB compensation:
    R_COMP 180 kOhm 1 % COMP-FB; C_COMP 6.8 nF 16 V X7R in series with R_COMP;
    C_HF 10 pF C0G COMP-FB (parallel with the R_COMP+C_COMP branch).
  U1 pin 11 DEMB, pins 12/13 CS/CSG, pins 8/9 already have Phase-1 parts; keep
    R_DEMB 10 kOhm, C_RAMP 1 nF, R_FB1 110 k, R_FB2 10.2 k unchanged.

### 8.3 Compensation (initial values, calculated)

  COUT_eff ~ 680 uF (4 x 10 uF ceramic derated + 2 x 330 uF polymer), A = 10,
  RS = 7 mOhm, L = 15 uH, fSW = 150 kHz.
  Error-amp mid-band gain = R_COMP / R_FB1 = 180k/110k = 1.64.
  Zero fZEA = 1/(2*pi*R_COMP*C_COMP) = 130 Hz; HF pole fP2 = 88.4 kHz.
  RHP zero at 8 A = 19.1 kHz; ESR zero ~33 kHz.
  Loop model result (phase3_calculations.py, G_MOD = (R_eq/(A*RS))/(1+s*R_eq*COUT)):
    R_eq 1.8 Ohm (resistive full-load bench): fc 5.7 kHz, PM ~70 deg
    R_eq 200 mOhm: fc 5.6 kHz, PM ~81 deg
    R_eq 80 mOhm (battery + cable estimate): fc 4.8 kHz, PM ~102 deg
    R_eq 50 mOhm: fc 3.0 kHz, PM ~134 deg
    R_eq 25 mOhm: fc 94 Hz, PM ~125 deg (slow but stable; the outer digital loop
    must then be slower than ~10 Hz)
  These are model estimates, not measured. R_COMP/C_COMP/C_HF are tuning placeholders:
  verify with a load step / network analyzer on the real battery and cable before
  freezing the BOM. The RHP zero forbids pushing crossover much above ~6 kHz.

### 8.4 Digital outer loops (firmware specification)

  Tick 1 ms; 16x oversampled ADC on the six control channels (UVLO_MON is sampled
  separately at a lower rate).
  Quantities: V_PV, I_PV, P_PV = V_PV x I_PV; V_BAT = BATOUT_SENSE; I_BAT = I_BAT_SENSE;
  T_BAT from TEMP_SENSE.

  Inner loop (LM5116): holds VOUT = VOUT_set (8.1). The MCU only moves the setpoint.

  CV loop: PI with target V_CV(T) at BAT_OUT; crossover target 5–15 Hz.
  CC loop: PI with target I_CC (default 8.0 A; reduced to the battery's rated
    charge current if lower); crossover target 10–30 Hz.
  MPPT loop: perturb-and-observe on the DAC/VOUT setpoint, period 100–500 ms,
    step 0.3–0.5 V in V_PV; optional incremental-conductance variant.
  Arbitration: V_SET = min(V_CV, V_CC, V_MPPT). Each loop outputs a VOUT setpoint;
    the minimum wins (lowest voltage = lowest power). Integrators are frozen when
    not selected and when the DAC is at either rail (anti-windup).
  DAC code: V_DAC = 1.515 V + (14.318 V - V_SET)/2.736 (feed-forward from 8.1);
    the loops trim around it. Clamp V_DAC code to 0.2–2.80 V.

  Temperature compensation (lead-acid default):
    V_CV(T) = 14.30 V - 0.018 V/°C x max(0, T - 25 °C), clamped to [13.8 V, 14.30 V].
    Downward only: the 14.318 V hardware clamp cannot deliver the cold-temperature
    boost. Charge inhibit T < 0 °C or T > 50 °C.
  Optional LiFePO4 4S profile: V_CV 14.0 V, no temperature coefficient, inhibit T < 0 °C.
  Float stage: 13.50 V (lead-acid) after I_BAT falls below the termination threshold;
  termination and restart thresholds are firmware parameters.

  Operating limits the firmware must enforce (from the power stage):
  - Buck cannot boost: V_PV must stay above the battery + dropout. D_max = 1 - 450 ns
    x 150 kHz = 0.9325; with the 0.16 V protection drop and ~0.15 V conduction drop
    at 8 A, V_PV(min) ~ (V_BAT + 0.31 V)/0.9325, i.e. V_BAT + 1.2 V at 12 V and
    V_BAT + 1.4 V at 14.4 V. Use a floor of V_BAT + 1.6 V (and never below 14.6 V,
    above the 14.32 V UVLO falling threshold).
    If the MPPT optimum lies below the floor (hot panel, low Vmp), hold the floor and
    flag "MPPT limited". This is a real limitation at high panel temperature.
  - V_SET range 10.80–14.318 V; below the battery the ideal diode Q4 blocks and
    I_BAT = 0 (used for scans).
  - CV ceiling: the Phase-1 clamp 14.318 V at VOUT. At 8 A the protection chain
    drops 0.159 V, so BAT_OUT = 14.16 V at 8 A; as current tapers BAT_OUT rises to
    ~14.30 V. The 14.4 V maximum is never exceeded. If 14.4 V at BAT_OUT is required
    at full current, change Phase-1 R_FB2 to 10.0 kOhm (clamp 14.58 V) and re-scale
    R_INJ to ~37.4 kOhm; the fail-safe maximum at BAT_OUT becomes ~14.56 V (still
    below the U3 OVLO minimum 14.93 V). Recorded as an open item, not applied here.
  - Startup: release LM5116 only after the DAC is set; start at 14.30 V (CV) and let
    the CC/MPPT loops take over. Soft-start 11 ms (C_SS).
  - Night: BUCK_VIN collapses and the MCU loses power; no firmware action is needed.
  - Disconnect: to stop charging, drive LM_EN_N high (or Hi-Z) so Q7 pulls EN low
    and the LM5116 stops; wait for I_BAT = 0; then assert EF_DIS. Re-enable in the
    reverse order: release EF_DIS, wait for U3 PG, set the DAC, drive LM_EN_N low.

--------------------------------------------------------------------------------
## 9. TEMPERATURE SENSING AND PERIPHERALS

### 9.1 NTC divider (battery temperature probe, J3)

  J3 pin 1 = NTC_DIV ; J3 pin 2 = GND. Probe: Semitec 103AT-2, 10 kOhm +/-1 % at
  25 °C, B25/85 = 3435 K +/-1 % (or equivalent 10 kOhm B3435).
  R_NTC1 15.0 kOhm 1 % VREF_3V0-NTC_DIV ; NTC NTC_DIV-GND ;
  R_NTC2 1.0 kOhm NTC_DIV-TEMP_SENSE ; C_NTC 10 nF C0G TEMP_SENSE-GND ;
  D8 BAT54S pin 3 at TEMP_SENSE, pin 1 GND, pin 2 3V3_A.

  Reading (from the 3.000 V reference, so it is ratiometric to the ADC reference):
    -20 °C 77.5 kOhm 2.514 V | 0 °C 28.7 kOhm 1.970 V | 25 °C 10.0 kOhm 1.200 V |
    40 °C 5.76 kOhm 0.832 V | 50 °C 4.10 kOhm 0.644 V | 60 °C 2.98 kOhm 0.497 V |
    70 °C 2.21 kOhm 0.385 V.  Span -20 to +70 °C = 2.514 to 0.385 V (fits 0–3.0 V).
  Resolution 0.026 °C/LSB at 25 °C. Divider current 120 uA at 25 °C, self-heating in
  the NTC 0.14 mW (negligible; dissipation constant of the bead is ~2.5 mW/°C).
  Firmware converts with the Beta equation (R_NTC = 15k x V / (3.0 V - V)).
  The cable is a noise pickup: the 1 kOhm/10 nF and clamp are placed at the MCU;
  add a 100 nF from NTC_DIV to GND at J3 if the probe lead is long (>0.5 m).

### 9.2 Protection interface (Phase 2 additions)

  EF_PG (input, PA8): U3 pin 13 (TPS25983 PG, open-drain, active high) -> EF_PG;
    R_PG_EF 100 kOhm EF_PG-3V3. Phase 2 left pin 13 NC; it is now connected.
    PG voltage limit 6 V; 3.3 V pull-up is fine. EXTI8 can flag a falling edge.
  EF_DIS (output, PB5, active high = disconnect): R_EF1 1.0 kOhm PB5-EF_DIS_G;
    R_EF2 100 kOhm EF_DIS_G-GND; Q8 2N7002LT1G (pin 1 G = EF_DIS_G, pin 2 S = GND,
    pin 3 D = EF_EN). With PB5 low/Hi-Z, Q8 is off and the Phase-2 R_OV1/R_OV2/R_OV3
    divider enables U3 normally (EF_EN = 1.82 V at VOUT = 14.4 V). Driving EF_DIS
    high pulls EF_EN to ~0 V and disables U3; this also resets the U3 latch
    (Phase 2: latch resets when VOUT/EN falls). Q8 drain leakage is nA.
  AUX_PG (input, PB6): U8 pin 6 PGOOD -> AUX_PG; R_PG_AUX 100 kOhm AUX_PG-3V3.
  UVLO_MON (ADC, PB0): LM5116 UVLO pin -> R_UVLO1/C_UVLO1 -> UVLO_MON. Normal
    1.39 V (18 V) to 2.29 V (30 V); a hiccup pulls it to 0.2 V for the off-time
    (6–18 ms), which the 100 us RC passes. Firmware counts hiccups and applies a
    retry/back-off policy. UVLO is not a latched fault output.
  LM5116 has no dedicated FAULT pin; the hiccup path above is the only hardware
  fault indicator. Over-temperature and battery faults are firmware-detected.

### 9.3 Status LEDs

  LED_PWR   green: 5V_AUX -> R_LED_PWR 1.2 kOhm -> LED_PWR -> GND (~2.6 mA, hardware).
  LED_CHG   green: PB9 -> R_LED_CHG 1.0 kOhm -> LED_CHG -> GND (~1.3 mA at Vf 2.0 V).
  LED_FAULT red:   PA15 -> R_LED_FAULT 1.0 kOhm -> LED_FAULT -> GND.
  Use high-efficiency LEDs rated for 2 mA. LED pins are active high. PA15 is JTDI
  after reset (input pull-up, ~40 kOhm -> 32 uA, LED off); firmware disables JTAG
  (SWD only) and configures it as a push-pull output.

### 9.4 Connectors and test points

  J3 2-pin: 1 NTC_DIV, 2 GND (battery probe).
  J4 5-pin SWD: 1 3V3, 2 SWDIO (PA13), 3 SWCLK (PA14), 4 NRST, 5 GND.
  J5 3-pin UART: 1 DBG_TX (PA9), 2 DBG_RX (PA10), 3 GND.
  Test points (recommended): TP_VOUT, TP_FB (LM_FB), TP_COMP, TP_SW (AUX_SW),
    TP_5V_AUX, TP_3V3, TP_VREF, TP_IPV (IPV_AMP), TP_IMON (I_BAT_SENSE), TP_GND,
    TP_PV_SENSE, TP_TEMP.

--------------------------------------------------------------------------------
## 10. MCU PIN ASSIGNMENT — U11 STM32G431CBT6 (LQFP48)

### 10.1 Signal interface summary

  Function                     MCU pin   Port  Peripheral     Net              Dir
  ---------------------------  --------  ----  ---------------  ---------------  ---
  PV voltage                   8         PA0   ADC1_IN1         PV_SENSE         AI
  Battery voltage (BAT_PROT)   9         PA1   ADC1_IN2         BAT_SENSE        AI
  Panel current                10        PA2   ADC1_IN3         I_PV_SENSE       AI
  Battery current (IMON)       11        PA3   ADC1_IN4         I_BAT_SENSE      AI
  FB injection setpoint        12        PA4   DAC1_OUT1        DAC_FB           AO
  spare analog/DAC             13        PA5   DAC1_OUT2        SPARE_DAC2       AO
  Battery terminal voltage     14        PA6   ADC2_IN3         BATOUT_SENSE     AI
  Battery temperature          15        PA7   ADC2_IN4         TEMP_SENSE       AI
  LM5116 UVLO / hiccup monitor 16        PB0   ADC1_IN15        UVLO_MON         AI
  spare ADC                    17        PB1   ADC1_IN12        SPARE            AI
  spare ADC                    18        PB2   ADC2_IN12        SPARE            AI
  eFuse power good (U3 PG)     30        PA8   EXTI8            EF_PG            DI
  debug UART TX                31        PA9   USART1_TX        DBG_TX           DO
  debug UART RX                32        PA10  USART1_RX        DBG_RX           DI
  SWD data                     37        PA13  SWDIO            SWDIO            I/O
  SWD clock                    38        PA14  SWCLK            SWCLK            DI
  FAULT LED                    39        PA15  GPIO             LED_FAULT        DO
  eFuse disconnect             42        PB5   GPIO             EF_DIS           DO
  LM5164 power good            43        PB6   EXTI6            AUX_PG           DI
  LM5116 enable (active low)   44        PB7   GPIO             LM_EN_N          DO
  BOOT0                        45        PB8   BOOT0            BOOT0            I
  charge LED                   46        PB9   GPIO             LED_CHG          DO
  optional PWM backup          22        PB10  TIM2_CH3         PWM_FB_ALT       DO
  Reset                        7         PG10  NRST             NRST             I/O
  Reference / analog supply    20, 21    -     VREF+/VDDA       VREF_3V0, 3V3_A  P
  Digital supply               24,36,48  -     VDD              3V3              P
  Ground                       19,23,35,47 -   VSS/VSSA         GND              P
  Backup supply                1         -     VBAT             3V3              P

### 10.2 Full LQFP48 pin map

  Pin  Port           Net            Dir  Function / external connection
  ---  -------------  -------------  ---  --------------------------------------------------
  1    VBAT           3V3            P    backup domain; tied to 3V3; C_VDD4 100 nF
  2    PC13           NC             -    unused (do not load, low drive pin)
  3    PC14-OSC32_IN  NC             -    unused (no 32.768 kHz crystal)
  4    PC15-OSC32_OUT NC             -    unused
  5    PF0-OSC_IN     NC             -    unused (HSI16 + PLL used, no HSE crystal)
  6    PF1-OSC_OUT    NC             -    unused
  7    PG10-NRST      NRST           I/O  R_NRST 10 kOhm to 3V3; C_NRST 100 nF to GND;
                                         optional reset button to GND; J4 pin 4
  8    PA0            PV_SENSE       AI   ADC1_IN1; R_PV3/C_PV; D5 clamp
  9    PA1            BAT_SENSE      AI   ADC1_IN2; R_BAT3/C_BAT; D6 clamp
  10   PA2            I_PV_SENSE     AI   ADC1_IN3; R_IPV1/C_IPV1; D9 clamp
  11   PA3            I_BAT_SENSE    AI   ADC1_IN4; R_IMON1/C_IMON1; D10 clamp
  12   PA4            DAC_FB         AO   DAC1_OUT1 -> R_DAC 10k -> DAC_F
  13   PA5            SPARE_DAC2     AO   DAC1_OUT2; test point only
  14   PA6            BATOUT_SENSE   AI   ADC2_IN3; R_BO3/C_BO; D7 clamp
  15   PA7            TEMP_SENSE     AI   ADC2_IN4; R_NTC2/C_NTC; D8 clamp
  16   PB0            UVLO_MON       AI   ADC1_IN15; R_UVLO1/C_UVLO1
  17   PB1            SPARE          AI   ADC1_IN12; test point only
  18   PB2            SPARE          AI   ADC2_IN12; test point only
  19   VSSA           GND            P    analog ground (tie to GND at the MCU)
  20   VREF+          VREF_3V0       P    U10 OUT; C_VREF1 1 uF + C_VREF2 100 nF
  21   VDDA           3V3_A          P    FB2 output; C_VDDA1 1 uF + C_VDDA2 100 nF
  22   PB10           PWM_FB_ALT     DO   TIM2_CH3; R_PWM_ALT (DNP) 1 kOhm to DAC_F
  23   VSS            GND            P    C_VDD1 100 nF nearby
  24   VDD            3V3            P    C_VDD1 100 nF
  25   PB11           SPARE          I/O  unused
  26   PB12           SPARE          I/O  unused
  27   PB13           SPARE          I/O  unused
  28   PB14           SPARE          I/O  unused
  29   PB15           SPARE          I/O  unused
  30   PA8            EF_PG          DI   U3 pin 13; R_PG_EF 100 kOhm to 3V3; EXTI8
  31   PA9            DBG_TX         DO   USART1_TX -> J5 pin 1
  32   PA10           DBG_RX         DI   USART1_RX -> J5 pin 2
  33   PA11           SPARE          I/O  unused
  34   PA12           SPARE          I/O  unused
  35   VSS            GND            P    C_VDD2 100 nF nearby
  36   VDD            3V3            P    C_VDD2 100 nF
  37   PA13           SWDIO          I/O  J4 pin 2
  38   PA14           SWCLK          DI   J4 pin 3
  39   PA15           LED_FAULT      DO   R_LED_FAULT 1 kOhm -> LED_FAULT -> GND
  40   PB3            SPARE          I/O  JTDO/SWO; leave NC
  41   PB4            SPARE          I/O  NJTRST; leave NC
  42   PB5            EF_DIS         DO   R_EF1 1 kOhm -> Q8 gate (EF_DIS_G)
  43   PB6            AUX_PG         DI   U8 pin 6; R_PG_AUX 100 kOhm to 3V3; EXTI6
  44   PB7            LM_EN_N        DO   R_EN3 1 kOhm -> Q7 gate (LM_EN_G)
  45   PB8-BOOT0      BOOT0          I    R_BOOT0 100 kOhm to GND (flash boot)
  46   PB9            LED_CHG        DO   R_LED_CHG 1 kOhm -> LED_CHG -> GND
  47   VSS            GND            P    C_VDD3 100 nF nearby
  48   VDD            3V3            P    C_VDD3 100 nF

  Unused GPIOs: leave unconnected; firmware configures them as analog or output low.

### 10.3 Power, reset, clock, decoupling

  VDD 24/36/48: 3V3, one 100 nF per pin + C_VDD_BULK 4.7 uF 3V3-GND.
  VDDA 21: 3V3_A via FB2, 1 uF + 100 nF. VSSA 19: GND (star at MCU).
  VREF+ 20: VREF_3V0, 1 uF + 100 nF (C_REF2 at U10 may be shared; keep one 100 nF
  at the pin).
  VBAT 1: tied to 3V3 (no coin cell); 100 nF.
  NRST 7: R_NRST 10 kOhm to 3V3, C_NRST 100 nF to GND; J4 pin 4.
  BOOT0 45: R_BOOT0 100 kOhm to GND.
  Clock: internal HSI16 + PLL, no crystal. Optional HSE 8 MHz footprint on PF0/PF1
  if a more accurate timebase is later wanted (not populated).
  Debug: SWD only (PA13/PA14, NRST); JTAG uses PA15/PB3/PB4, which are freed for
  the LED and left NC.

--------------------------------------------------------------------------------
## 11. COMPLETE PHASE-3 BOM (new parts only)

### 11.1 Control, MCU and interface

REF        MPN / VALUE                  PKG          QTY  FUNCTION
---------  ---------------------------  -----------  ---  ---------------------------------
U11        STM32G431CBT6                LQFP48       1    MCU (ADC, DAC, control)
Q7         2N7002LT1G                   SOT-23       1    LM5116 EN pull-down (default off)
Q8         2N7002LT1G                   SOT-23       1    eFuse EN pull-down (default on)
D3         BAT54,215                    SOD-323      1    FB injection diode (fail-safe)
D4         BAV21W-7-F                   SOD-123      1    UVLO capacitor discharge diode
LED1       green LED, high efficiency  0603         1    LED_PWR
LED2       green LED, high efficiency  0603         1    LED_CHG
LED3       red LED, high efficiency    0603         1    LED_FAULT
R_COMP     180 kOhm 1 %                0603         1    LM5116 error-amp zero (COMP-FB)
C_COMP     6.8 nF 16 V X7R             0603         1    LM5116 error-amp zero
C_HF       10 pF 50 V C0G              0603         1    LM5116 error-amp HF pole
C_UVLO     1.0 uF 16 V X7R             0603         1    LM5116 UVLO filter / hiccup time
R_EN1      100 kOhm 1 %                0603         1    LM5116 EN pull-up to 5V_AUX
R_EN2      100 kOhm 1 %                0603         1    Q7 gate pull-up (default off)
R_EN3      1.0 kOhm 1 %                0603         1    PB7 to Q7 gate series
R_EF1      1.0 kOhm 1 %                0603         1    PB5 to Q8 gate series
R_EF2      100 kOhm 1 %                0603         1    Q8 gate pull-down
R_DAC      10 kOhm 1 %                 0603         1    DAC RC filter
C_DAC      100 nF 16 V X7R             0603         1    DAC RC filter
R_INJ      40.2 kOhm 1 %               0603         1    FB injection resistor
R_PWM_ALT  1.0 kOhm (DNP)              0603         1    Optional PWM backup to DAC_F
R_UVLO1    10 kOhm 1 %                 0603         1    UVLO monitor series resistor
C_UVLO1    10 nF 50 V C0G              0603         1    UVLO monitor filter
R_PG_EF    100 kOhm 1 %                0603         1    U3 PG pull-up to 3V3
R_PG_AUX   100 kOhm 1 %                0603         1    U8 PGOOD pull-up to 3V3
R_LED_PWR  1.2 kOhm 1 %                0603         1    LED_PWR series (5V_AUX)
R_LED_CHG  1.0 kOhm 1 %                0603         1    LED_CHG series
R_LED_FAULT 1.0 kOhm 1 %               0603         1    LED_FAULT series
R_NRST     10 kOhm 1 %                 0603         1    NRST pull-up (optional)
C_NRST     100 nF 16 V X7R             0603         1    NRST filter
R_BOOT0    100 kOhm 1 %                0603         1    BOOT0 pull-down
C_VDD1..3  100 nF 16 V X7R             0603         3    VDD decoupling (pins 24/36/48)
C_VDD4     100 nF 16 V X7R             0603         1    VBAT decoupling
C_VDD_BULK 4.7 uF 10 V X7R             0603         1    3V3 bulk
C_VDDA1    1.0 uF 16 V X7R             0603         1    VDDA decoupling
C_VDDA2    100 nF 16 V X7R             0603         1    VDDA decoupling
C_VREF1    1.0 uF 16 V X7R             0603         1    VREF+ decoupling
C_VREF2    100 nF 16 V X7R             0603         1    VREF+ decoupling
FB1        600 Ohm @100 MHz, >=500 mA  0603         1    5V_AUX -> VCCX_5V bead
FB2        120 Ohm @100 MHz, >=500 mA  0603         1    3V3 -> 3V3_A bead
C_VCCX1    10 uF 10 V X7R              0603         1    VCCX_5V bulk
C_VCCX2    100 nF 16 V X7R             0603         1    VCCX_5V local
J3         2-pin header                 -            1    NTC probe
J4         5-pin header (SWD)           -            1    SWD debug
J5         3-pin header (UART)          -            1    debug UART

### 11.2 Sensing

U6         INA240A2PWR                  TSSOP-8      1    Panel current amp, 50 V/V
C_U6       100 nF 16 V X7R             0603         1    U6 VS decoupling
R_IPV1     1.0 kOhm 1 %                0603         1    I_PV output filter
C_IPV1     100 nF 16 V X7R             0603         1    I_PV output filter
R_IMON1    10 kOhm 1 %                 0603         1    IMON filter (TI: >=10 kOhm)
C_IMON1    100 nF 16 V X7R             0603         1    IMON filter
R_PV1      150 kOhm 0.1 %              0603         1    PV divider top
R_PV2      10.0 kOhm 0.1 %             0603         1    PV divider bottom
R_PV3      1.0 kOhm 1 %                0603         1    PV ADC series
C_PV       10 nF 50 V C0G              0603         1    PV ADC filter
R_BAT1     100 kOhm 0.1 %              0603         1    BAT_PROT divider top
R_BAT2     20.0 kOhm 0.1 %             0603         1    BAT_PROT divider bottom
R_BAT3     1.0 kOhm 1 %                0603         1    BAT_PROT ADC series
C_BAT      10 nF 50 V C0G              0603         1    BAT_PROT ADC filter
R_BO1      499 kOhm 0.1 %              0603         1    BAT_OUT divider top
R_BO2      100 kOhm 0.1 %              0603         1    BAT_OUT divider bottom
R_BO3      1.0 kOhm 1 %                0603         1    BAT_OUT ADC series
C_BO       10 nF 50 V C0G              0603         1    BAT_OUT ADC filter
R_NTC1     15.0 kOhm 1 %               0603         1    NTC pull-up from VREF_3V0
R_NTC2     1.0 kOhm 1 %                0603         1    NTC ADC series
C_NTC      10 nF 50 V C0G              0603         1    NTC ADC filter
D5..D10    BAT54S,215                   SOT-23       6    ADC rail clamps (PV, BAT, BAT_OUT,
                                                          NTC, I_PV, I_BAT)
NTC        103AT-2 (10 kOhm, B3435)     bead cable   1    Battery temperature probe

### 11.3 Auxiliary power

U8         LM5164DDAR                   SO-8 DDA     1    100 V, 1 A buck -> 5V_AUX
U9         TPS7A2033PDBVR               SOT-23-5     1    3.3 V, 300 mA LDO
U10        REF3030AIDBZR                SOT-23-3     1    3.000 V reference
L2         MSS1246T-683MLB (68 uH)      SMD          1    Aux buck inductor
C_AIN1-2   2.2 uF 100 V X7R            1210         2    U8 input (BUCK_VIN)
C_AOUT1-2  22 uF 25 V X7R              1210         2    U8 output
C_AOUT3    100 nF 16 V X7R             0603         1    U8 output HF
C_ABST     2.2 nF 50 V X7R             0603         1    U8 bootstrap
R_ARON     42.2 kOhm 1 %               0603         1    U8 on-time (301 kHz)
R_AFB1     453 kOhm 0.1 %              0603         1    U8 feedback top
R_AFB2     140 kOhm 0.1 %              0603         1    U8 feedback bottom
R_ARA      453 kOhm 1 %                0603         1    Type-3 ripple resistor
C_ACA      1000 pF 50 V C0G            0603         1    Type-3 ripple capacitor
C_ACB      56 pF 50 V C0G              0603         1    Type-3 coupling capacitor
R_AUV1     1.00 MOhm 1 %               0603         1    U8 EN/UVLO divider top
R_AUV2     100 kOhm 1 %                0603         1    U8 EN/UVLO divider bottom
C_AUV      10 nF 50 V C0G              0603         1    U8 EN filter
C_LDO1     1.0 uF 16 V X7R             0603         1    U9 input
C_LDO2     1.0 uF 16 V X7R             0603         1    U9 output
C_LDO3     4.7 uF 10 V X7R             0603         1    U9 output bulk
C_REF1     0.1 uF 16 V X7R             0603         1    U10 input
C_REF2     1.0 uF 16 V X7R             0603         1    U10 output

Existing Phase-1/2 parts reused: U1 LM5116, R_FB1/R_FB2, R_UV1/R_UV2, C_SS, C_VCC,
U3 TPS25983, R_IMON, R_OV1-3, C_EFIN etc. No value in Phase 1/2 is changed by this
phase.

--------------------------------------------------------------------------------
## 12. CHECKS PERFORMED, OPEN ITEMS, NOT VERIFIED

Checks performed (datasheet-level + arithmetic):
- LM5116 pin functions 1–20 and exposed pad against SNVS499I Table 4-1; VCCX
  threshold 4.3/4.5/4.7 V, VCC UVLO 4.3/4.5/4.7 V, VCCX switch 3.8/6.2 Ohm, IBIAS
  and IBIASX, COMP/CHF/FB equations, UVLO divider and hiccup formula, EN ">3.3 V".
- INA240 PW pinout, common mode -4..80 V, supply 2.7–5.5 V, gain 50, offset 25 uV,
  90 uA input bias current, output swing and 1 nF max capacitive load.
- STM32G431 LQFP48 pin numbers and alternate functions from DS12589 Table 12 and
  Figure 8 (pin 1 VBAT ... pin 48 VDD), TT_a 4.0 V abs max, ADC 0..VREF+, DAC
  buffered output 0.2..VREF+-0.2 V, DAC CL 50 pF, run current ~25.5 mA at 170 MHz.
- LM5164 pinout, 1.2 V reference, R_RON equation, Type-3 ripple equations, EN
  thresholds, PGOOD, input 100 V rating; design values recalculated in the script.
- TPS7A20 SOT-23-5 pinout, 1.6–6 V input, 1.5 % accuracy, 1 uF min output cap.
- REF3030 pinout (1 IN, 2 OUT, 3 GND), 0.2 %, 25 mA, 0.1–22 uF output cap range.
- TPS25983 IMON gain and recommended 3.3 V max, PG open-drain, pin 13.
- BAT54S pinout (1 A1, 2 K2, 3 K1/A2) for the rail-clamp connection.
- WSL3637 E1/E2 vs I1/I2 terminals (no numeric pin numbers).
- Division, ADC LSB, injection transfer, compensation model, power budget and
  LM5164 values are in phase3_calculations.py (run with python3).

Open items / decisions for the user:
1. CV ceiling vs 14.4 V: Phase-1 clamp 14.318 V at VOUT gives BAT_OUT ~14.30 V at
   low current and 14.16 V at 8 A (protection-chain drop 0.159 V). The 14.4 V maximum
   is respected. If 14.4 V at BAT_OUT at full current is required (and cold
   temperature boost up to ~14.7 V), change R_FB2 from 10.2 kOhm to 10.0 kOhm
   (VOUT clamp 14.58 V, BAT_OUT 14.42 V at 8 A / 14.56 V at 0 A) and R_INJ to
   ~37.4 kOhm; fail-safe maximum 14.56 V is below the U3 OVLO minimum 14.93 V.
   Not applied: it changes Phase 1 and the injection scaling.
2. CV accuracy set by R_FB1/R_FB2 and the LM5116 1.195–1.231 V reference: the
   hardware clamp spans 14.08–14.50 V unit-to-unit (+/-1.5 %). With a low clamp the
   digital loop cannot reach 14.30 V. 0.1 % divider resistors do not fix the IC
   reference tolerance. Consider the R_FB2 change above (or factory calibration of
   VREF) if tight CV is needed.
3. LM5116 compensation values (180 kOhm / 6.8 nF / 10 pF) are model-based; must be
   confirmed on the real battery + cable. Crossover drops to ~100 Hz with a very low
   R_eq (25 mOhm) - the outer loop must be slower than ~10 Hz in that case.
4. The BAT54 injection diode Vf (0.30 V assumed) and its temperature drift are not
   calibrated; the outer loops close on the measured voltages, so this only affects
   feed-forward accuracy and the minimum/reachable setpoint. Verify at temperature.
5. VOUT_min 10.80 V (DAC at 2.8 V) is 0.86 V above the U3 UVLO worst-case 9.94 V.
   If VREF+ or the DAC tolerance reduces the DAC maximum, re-check this margin.
6. Auxiliary 85 % efficiency is an assumption; measure U8/U9 losses at 18/24/30 V.
7. LM5164 runs in DEM at 45 mA load (boundary current ~0.1 A with 68 uH). Verify
   the Type-3 ripple and output stability at light load on the bench.
8. ADC clamp to 3V3_A gives ~3.6 V at the pin during faults; within the TT_a 4.0 V
   abs max, but verify the clamp current path and the 3V3_A rail rise during a fault.
9. MPPT cannot track Vmp below V_BAT + ~1.4 V (buck dropout + protection drop).
   At high panel temperature Vmp may approach this floor; accept reduced harvest
   or select a panel with higher Vmp.
10. UVLO divider R_UV2 = 10 kOhm meets the 200 mV pulldown check (51 mV) but not the
    datasheet's conservative RUV2 > 500 x VIN(MAX) = 15 kOhm rule; 191 kOhm / 15.0 kOhm
    is the drop-in alternative (same 15.7 V threshold).
11. Battery profile values (14.30 V CV, -18 mV/°C, 13.50 V float, 0/50 °C inhibit,
    LiFePO4 option) are author assumptions and need product confirmation.
12. The MCU is not battery-backed; it reboots every sunrise and loses time-of-day.
    If logging/RTC is required, add a coin cell on VBAT and a 32.768 kHz crystal.
13. The BAT_OUT sense divider adds 24 uA continuous battery dark current; total
    Phase-2 + Phase-3 dark current ~0.22 mA (5.4 mAh/day). If this matters, the
    divider can be switched by a high-side P-FET from a GPIO (not implemented).

NOT verified (explicit scope):
- No KiCad schematic, symbol or footprint was generated; no pin-to-footprint mapping
  check; no ERC; no SPICE/transient simulation of the LM5116 loop, the injection
  network or the aux converter; no thermal measurement; no bench measurement of
  dividers, current amps, gate-drive current, aux efficiency or loop stability.
- TPS25983 IMON gain and U3 timing are taken from Phase 2; not re-verified here.
- LM5116 VCCX operation at 5 V and 150 kHz is datasheet-supported but not measured.

--------------------------------------------------------------------------------
## 13. SOURCES

- TI LM5116, "Wide Range Synchronous Buck Controller", SNVS499I (Rev. I, Nov 2023):
  Table 4-1 pin functions (VIN 1, UVLO 2, RT/SYNC 3, EN 4, RAMP 5, AGND 6, SS 7,
  FB 8, COMP 9, VOUT 10, DEMB 11, CS 12, CSG 13, PGND 14, LO 15, VCC 16, VCCX 17,
  HB 18, HO 19, SW 20, EP); VCCX switch threshold 4.3/4.5/4.7 V; VCC UVLO 4.3/4.5/4.7 V;
  VCCX switch RDS(on) 3.8/6.2 Ohm; IBIAS 5–7 mA vs IBIASX 1.2–1.7 mA (VIN 48 V);
  IGC limit 15 mA min (section 7.2.2.11); FB 1.215 V (1.195–1.231 V); EN must be
  > 3.3 V; UVLO 1.215 V, 5 uA pull-up, pulldown 80/210 Ohm, hiccup 256 cycles,
  CFT >= 1 uF and discharge diode; compensation section 7.2.2.15 and equations 46–48;
  UVLO divider section 7.2.2.12; RAMP/VOUT pin bias 200 uA.
- TI INA240, SBOS662C (Rev. C, Dec 2021): PW pinout (1 NC, 2 IN+, 3 IN-, 4 GND,
  5 VS, 6 REF2, 7 REF1, 8 OUT), gain 20/50/100/200, common mode -4..80 V, VS 2.7–5.5 V,
  Iq 2.4 mA max, VOS 25 uV max, IB 90 uA typ, output swing, max capacitive load 1 nF.
- ST STM32G431x6/x8/xB, DS12589 Rev 6 (Oct 2021): Table 12 and Figure 8 LQFP48 pin
  numbers and alternate functions; Table 14 absolute maximum (TT_a -0.3..4.0 V);
  ADC 0..VREF+ conversion range; VREF+ 2 V..VDDA; DAC buffered output 0.2..VREF+-0.2 V,
  CL 50 pF, 12-bit; VREFBUF 2.048/2.5/2.9 V; run current Table 21 (~25.5 mA typ at
  170 MHz); I/O structure TT_a / FT definitions.
- TI LM5164, SNVSAU4D (Rev. D, Feb 2026): pin functions (1 GND, 2 VIN, 3 EN/UVLO,
  4 RON, 5 FB, 6 PGOOD, 7 BST, 8 SW, EP); VIN 6–100 V; VEN 1.45/1.5/1.55 V rising and
  1.35/1.4/1.44 V falling; VFB 1.181/1.2/1.218 V; Type-3 ripple equations 24–26;
  fSW = VOUT x 2500 / RRON(kOhm); C_BST = 2.2 nF requirement; design example table
  (MSS1246T-683MLB, 2.2 uF 100 V input, 22 uF output).
- TI TPS7A20, SBVS338H (Rev. H, Jul 2024): SOT-23-5 (DBV) pinout 1 IN, 2 GND, 3 EN,
  4 NC, 5 OUT; 1.6–6 V input; +/-1.5 % max; 6.5 uA Iq; 1 uF min output capacitor;
  145 mV dropout at 300 mA (DBV).
- TI REF3030, SBVS032 (Rev. K): SOT-23-3 pinout 1 IN, 2 OUT, 3 GND; 3.000 V
  +/-0.2 %; 50 ppm/°C max; 42 uA; 25 mA output; output capacitor 0.1–22 uF; input
  VREF + 50 mV to 5.5 V.
- TI TPS25983, SLVSHH5C (Rev. C, Aug 2023 / rev May 2026): pin 9 IMON, gain
  235.29/243/249.63 uA/A, recommended VIMON(max) 3.3 V for VIN > 5 V, RC filter
  series R >= 10 kOhm; pin 13 PG open-drain, 6 V max; pin 6 EN/UVLO.
- TI CSD18540Q5B, SLPS488B (Rev. B): Qg total 20 nC typ / 26 nC max at 4.5 V,
  41 nC typ at 10 V; RDS(on) 2.6/3.3 mOhm at 4.5 V, 1.8/2.2 mOhm at 10 V.
- Vishay WSL3637, Doc 30099 (07-Dec-2023): 4-terminal Kelvin, E1/E2 voltage sense,
  I1/I2 current terminals.
- Nexperia BAT54S, product data sheet (1 July 2022): pin 1 A1, pin 2 K2, pin 3 K1/A2.
- onsemi 2N7002L: SOT-23 pin 1 G, pin 2 S, pin 3 D (Style 21), from Phase 2.
- Semitec AT-2 series: 103AT-2, 10.0 kOhm, B25/85 3435 K +/-1 %, R25 +/-1 %.
- Phase 1: phase1_power_stage.md (14.318 V clamp, 15 uH, 7 mOhm RS, 680 uF output
  bank, 10.5 mA gate-drive estimate, 0.495 W bias+gate loss, 97.3 % efficiency).
- Phase 2: phase2_protection.md (net names, U3 UVLO 9.5 V typ / 9.94 V max,
  OVLO 16.76 V typ / 14.93 V min, IMON 0.243 V/A, EF_EN divider, 0.2 mA dark current,
  protection drop 0.159 V at 8 A, U2 ANODE 22 nF limit).

END OF PHASE 3 SPECIFICATION
