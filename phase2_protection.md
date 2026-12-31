# PHASE 2 — PROTECTION SUB-CIRCUIT SCHEMATIC SPECIFICATION
100 W MPPT solar charge controller — input/output protection

Scope: schematic-level specification only (no KiCad files, no ERC, no SPICE, no layout).
Context: phase1_power_stage.md (synchronous buck, LM5116, 18–30 V in, 12 V nominal / 14.4 V max out, 8 A max).
Status of evidence: every part number, pin name and limit below was taken from the
manufacturer datasheet listed in section 12. Resistor/capacitor values, thresholds,
tolerances and losses were calculated in this phase (section 9). Nothing here has been
simulated, ERC-checked, or bench-verified.

--------------------------------------------------------------------------------
## 1. REQUIREMENTS COVERED

(1) Solar input reverse-polarity and reverse-current blocking (ideal diode).
(2) Input TVS surge clamp.
(3) Battery reverse-polarity protection and fuse.
(4) Output over-voltage / over-current disconnect.

Input: 18–30 V DC (panel Voc <= 30 V). Output: 12 V nominal, 14.4 V max, 8 A max
(phase 1 worst case 14.4 V x 8 A = 115.2 W). Combiner/load is assumed to sit directly
on the battery terminals, not behind this board.

Assumptions (explicit, not from the user):
- Panel is a single 100 W-class module with Isc <= 8 A; its negative lead is the
  system GND reference (non-isolated, low-side common).
- Output "VOUT" is the phase-1 converter output node (14.32 V clamp per phase 1);
  it is the input of the protection chain in block 4.
- Ambient inside the enclosure -20 to +60 C unless stated; thermal numbers are
  estimates only.
- The end product is a 12 V lead-acid / LiFePO4 4S battery (14.4 V max charge).

--------------------------------------------------------------------------------
## 2. NET DEFINITIONS

Net        Meaning                                                        Source
---------  -------------------------------------------------------------  -----------------
PV_IN      Solar panel + at the input terminal (before any protection)    J1-1, block 1/2
PV_PROT    Protected panel rail feeding phase-1 R_CS_IN / input caps      block 1 output
VOUT       Phase-1 buck output (14.32 V clamp)                             phase 1
EF_OUT     TPS25983 output (after OV/OC disconnect switch)                 block 4
BAT_PROT   Protected battery rail (converter side of reverse-battery FET)  block 3/4
BAT_F      Fuse output / Q5 drain node (between fuse and P-FET)            block 3
BAT_OUT    Battery + at the output terminal                                J2-1
GND        System ground (panel -, battery -, PGND/AGND star per phase 1)  all blocks
EF_EN      TPS25983 EN/UVLO divider tap                                   block 4
EF_OV      TPS25983 OVLO divider tap                                      block 4
BR_SENSE   Battery-presence sense divider tap (Q6 gate)                   block 3
Q5_G       Reverse-battery P-FET gate                                      block 3
Q3_GATE    Input ideal-diode N-FET gate                                   block 1
Q4_GATE    Output ideal-diode N-FET gate                                  block 4

Only PV_IN, PV_PROT, BAT_PROT, BAT_OUT and GND were specified by the user; the other
names are local nodes required to make the schematic unambiguous.

--------------------------------------------------------------------------------
## 3. PROTECTION ARCHITECTURE (power path)

  J1-1 PV_IN ──┬─────────────────────────────┬──────────────► U2 LM74700-Q1 + Q3 (ideal diode) ──► PV_PROT ──► phase-1 buck
               │                             │
            D1 5.0SMDJ30CA                C_IN1 22 nF
               │                             │
              GND                           GND
  J1-2 GND ────────────────────────────────────────────────────────────────────────────────────────────────────────────────

  phase-1 VOUT ──► U3 TPS25983 IN(1,2,3,16) ─► OUT(17–24) = EF_OUT ──► U4 LM74700-Q1 + Q4 (ideal diode) ──► BAT_PROT
                                                                                                              │
                                        R5 100k / D2 12 V zener ── Q5 IPD90P04P4L-04 (S=BAT_PROT, D=BAT_F, G=Q5_G)
                                                                                                              │
                                                                                                          BAT_F ──► F1 10 A ATO ──► BAT_OUT (J2-1)

  Q5 gate drive:  BAT_OUT ── R6 100k ── BR_SENSE ── R7 100k ── GND ;  BR_SENSE ── Q6 2N7002 gate ; Q6 S=GND, D=Q5_G
  U3 programming: R_OV1/R_OV2/R_OV3 divider from VOUT ; R_ILIM, C_ITIMER, C_RETRY, C_NRETRY, C_DVDT, R_IMON to GND

Why two ideal diodes:
- Input (U2/Q3): blocks reverse panel wiring and blocks the battery from back-feeding
  the panel at night through the buck high-side MOSFET body diode.
- Output (U4/Q4): a TPS25983 alone cannot block reverse current while it is ON, and it
  cannot detect "converter is off" at night because the battery would hold its IN pin up
  through the switch. The output ideal diode turns off (<0.75 us) whenever EF_OUT falls
  below BAT_PROT, so the battery is isolated from the converter at night and during any
  output fault.

--------------------------------------------------------------------------------
## 4. BLOCK 1 — SOLAR INPUT REVERSE-POLARITY / REVERSE-CURRENT BLOCKING

Parts:
  U2  Texas Instruments LM74700QDBVRQ1   SOT-23-6 (DBV)   ideal diode controller, 3.2–65 V,
      -65 V reverse, 20 mV A–C regulation, <0.75 us reverse blocking, 80 uA Iq
  Q3  Infineon BSC070N10NS5ATMA1         PG-TDSON-8 (SuperSO8 5x6)  100 V N-FET, 7.0 mOhm max
      at VGS=10 V, VGS(th) 2.2–3.8 V, VGS +/-20 V, Qg 30 nC
  C_IN1 22 nF, 50 V, X7R, 0603   ANODE-to-GND bypass at U2 pin 6 (datasheet abs max: ANODE 22 nF)
  C_IN2 0.1 uF, 25 V, X7R, 0603  charge-pump capacitor VCAP–ANODE (pins 1–6)

Pin connections:
  U2 pin 1 VCAP    -> net U2_VCAP  -> C_IN2 pin 1
  U2 pin 2 GND     -> GND
  U2 pin 3 EN      -> PV_IN (tied to ANODE = always enabled; datasheet allows EN to ANODE)
  U2 pin 4 CATHODE -> PV_PROT
  U2 pin 5 GATE    -> Q3_GATE -> Q3 pin 4 (G)
  U2 pin 6 ANODE   -> PV_IN ; C_IN1 pin 1 (pin 2 -> GND)
  Q3 pins 1,2,3 (S) -> PV_IN
  Q3 pin 4 (G)      -> Q3_GATE
  Q3 pins 5,6,7,8 (D) -> PV_PROT
  C_IN2 pin 2 -> PV_IN (C_IN2 is between pin 1 and pin 6 of U2)

Operation:
- Forward (PV_IN 18–30 V): U2 drives Q3 so V(PV_IN)-V(PV_PROT) = 20 mV typ (13–29 mV).
  At 6.54 A max input current Q3 dissipates ~0.13 W (it is deliberately operated in
  linear regulation by the controller).
- Reverse current (night): when V(ANODE)-V(CATHODE) < -11 mV typ, U2 turns Q3 off in
  <0.75 us and the body diode (S->D, i.e. PV_PROT->PV_IN direction blocked) holds off.
- Reverse wiring (PV_IN = -Voc): U2 ANODE is rated to -65 V; Q3 is off; body diode
  blocks. See block 2 for D1 behaviour.
- Q3 is 100 V (not the 60 V CSD18540Q5B) so that V(PV_PROT) + negative TVS clamp
  (30 V + 48.4 V = 78.4 V) stays inside its rating; see section 9.4.

Alternatives rejected:
- Schottky ORing diode: ~2.5–3 W at 6.5 A (phase 1 note) -> rejected.
- P-MOSFET with gate pulled to GND: fails because the phase-1 input capacitors hold
  PV_PROT high while PV_IN is reversed, so VGS would still turn the P-FET on -> rejected.

--------------------------------------------------------------------------------
## 5. BLOCK 2 — INPUT TVS SURGE CLAMP

Part:
  D1  Littelfuse 5.0SMDJ30CA   DO-214AB (SMC), bidirectional, 5000 W (10/1000 us)
      VRWM 30 V, VBR 33.3–36.8 V @ 1 mA, VC 48.4 V @ 103 A (10/1000 us),
      VC 62.53 V @ 618 A (8/20 us), IR <= 5 uA @ 30 V, TJ -65..+150 C

Connection: D1 pin 1 and pin 2 (bidirectional, no polarity) across PV_IN and GND,
physically at J1 with a short loop to GND. C_IN1 (22 nF) sits at U2 pin 6.

Why bidirectional (…CA) and not unidirectional (…A):
- A unidirectional TVS would be forward-biased by a reverse-connected panel and would
  carry the panel Isc (~5–8 A) through a ~1 V junction indefinitely, overheating the
  DO-214AB die. With the bidirectional part, a reversed panel sits at -Voc (>= -30 V),
  below the 33.3 V minimum breakdown, so D1 stays off and only the ideal diode blocks.
- Negative differential surges are clamped symmetrically to -VC.

Coordination (numbers in section 9.4):
- Positive clamp 48.4 V @ 103 A is below: phase-1 input caps 50 V (3.2 % margin, tight),
  60 V Q1/Q2, 65 V U2/U4, 100 V LM5116 and Q3.
- Negative clamp + 30 V PV_PROT gives the CATHODE–ANODE stress on U2: 70.3 V @ 31 A,
  73.8 V @ 62 A, 78.4 V @ 103 A (10/1000 us). U2 CATHODE–ANODE abs max is 75 V, so the
  stress stays legal up to ~73 A (10/1000 us) or ~197 A (8/20 us), i.e. ~70 % of the
  TVS rating. U2 ANODE (-62.5 V worst 8/20) and Q3 VDS (92.5 V worst 8/20) stay inside
  -65 V and 100 V.

Open item (see section 11): confirm the cold-temperature panel Voc. If Voc can exceed
30 V, D1 must move to 33 V standoff (clamp 53.3 V) which exceeds the 50 V CIN caps;
in that case CIN must be upgraded to 63 V parts first.

--------------------------------------------------------------------------------
## 6. BLOCK 3 — BATTERY REVERSE-POLARITY PROTECTION AND FUSE

Parts:
  F1  Littelfuse 0287010.PXCN     ATOF 287 series blade fuse, 10 A, 32 VDC, 1000 A
      interrupt @32 VDC, typ cold R 7.7 mOhm, typ drop 109 mV, I2t 115 A2s
  XF1 Littelfuse 178.6164.0001    ATO-FLR PCB fuse holder, 1-pin terminals, 11 A
      continuous / 15 A max, 32 VDC (datasheet row also lists 80 V variant; this
      order code is the 32 V holder — keep the 32 V rating as the limit)
  Q5  Infineon IPD90P04P4L04ATMA2  PG-TO252-3 (DPAK) P-FET, -40 V, -90 A,
      RDS(on) 4.3 mOhm max @ VGS=-10 V, VGS +5/-16 V, VGS(th) -1.2..-2.2 V
  D2  Nexperia BZX84-C12,215       SOT-23, 12 V zener (11.4–12.7 V @ 5 mA), pin 1 A, 2 n.c., 3 K
  R5  100 kOhm, 1 %, 0603          Q5 gate pull-up to source (off state)
  R6  100 kOhm, 1 %, 0603          BAT_OUT -> BR_SENSE
  R7  100 kOhm, 1 %, 0603          BR_SENSE -> GND
  Q6  onsemi 2N7002LT1G            SOT-23 N-FET, 60 V, 115 mA, VGS +/-20 V;
      pin 1 G, pin 2 S, pin 3 D

Pin connections:
  BAT_OUT (J2-1) -> XF1 pin 1 ; XF1 pin 2 -> BAT_F ; F1 is inserted in XF1 (BAT_OUT–BAT_F)
  BAT_F          -> Q5 pin 2 / tab (D)          (tab = drain, datasheet)
  BAT_PROT       -> Q5 pin 3 (S)
  Q5 pin 1 (G)   -> Q5_G
  R5: pin 1 -> BAT_PROT ; pin 2 -> Q5_G
  D2: pin 3 (K) -> BAT_PROT ; pin 1 (A) -> Q5_G ; pin 2 -> NC
  Q6: pin 1 (G) -> BR_SENSE ; pin 2 (S) -> GND ; pin 3 (D) -> Q5_G
  R6: pin 1 -> BAT_OUT ; pin 2 -> BR_SENSE
  R7: pin 1 -> BR_SENSE ; pin 2 -> GND

Operation:
- Battery correct (12–14.4 V): BR_SENSE = BAT_OUT/2 = 6.0–7.2 V -> Q6 on -> pulls Q5_G
  to ~0 V -> VGS = -(BAT_PROT minus ~0 V) clamped by D2 to about -11.5 V -> Q5 fully
  on. Q5 RDS(on) 4.3 mOhm max at VGS = -10 V; channel carries the charge current D->S.
- Battery reversed (BAT_OUT = -12..-14.4 V): BR_SENSE = -6..-7.2 V (inside Q6 +/-20 V) ->
  Q6 off -> R5 holds Q5_G = BAT_PROT -> VGS = 0 -> Q5 off. Q5 body diode (anode = D =
  BAT_F, cathode = S = BAT_PROT) is reverse-biased, so no current flows and F1 does not
  blow. This holds even with PV present and the charger live: BAT_PROT can sit at
  14.4 V while BAT_F is -14.4 V -> Q5 VDS 28.8 V < 40 V.
- Battery absent: BR_SENSE = 0 -> Q6 off -> Q5 off. The live converter cannot leak to
  the empty battery terminals.
- Fuse F1: opens on a short at/after BAT_OUT (1000 A interrupt rating at 32 VDC) and
  disconnects the sense divider (R6), which turns Q5 off. 8.06 A rms on a 10 A ATO fuse
  is 80 % loading; the ATO-FLR holder is rated 11 A continuous, so 8 A is 73 %.
- Dark current from the battery when the charger is idle: BR_SENSE divider 72 uA
  (14.4 V) + R5 current ~0.12 mA (through Q6) -> ~0.2 mA, ~4.8 mAh/day. Acceptable for
  a 12 V battery; note it in the product manual.

Why the simple "gate to GND" P-FET is not used:
  With Q5's source at BAT_PROT and the charger live from PV, a gate tied to GND would
  see VGS = -14.4 V and turn Q5 ON into a reversed battery, shorting the converter
  output through Q5 and F1. The Q6/BR_SENSE drive makes Q5 turn on only when the
  battery side is positive with respect to GND.

--------------------------------------------------------------------------------
## 7. BLOCK 4 — OVER-VOLTAGE / OVER-CURRENT DISCONNECT (+ OUTPUT REVERSE-CURRENT BLOCK)

Parts:
  U3  TI TPS259830ONRGER   VQFN-24 (RGE, 4x4 mm)  eFuse, circuit-breaker variant,
      2.7–26 V recommended (30 V abs max), 20 A, RON 2.7 mOhm typ / 4.5 mOhm max,
      adjustable ILIM 2–20 A, adjustable OVLO/UVLO, OTP, current monitor
  U4  TI LM74700QDBVRQ1    SOT-23-6, same ideal-diode controller as U2
  Q4  TI CSD18540Q5B       SON 5x6, 60 V N-FET (same part as phase-1 Q1/Q2)
  R_OV1 1.10 MOhm, 1 %, 0603   VOUT -> EF_EN
  R_OV2 68.1 kOhm, 1 %, 0603   EF_EN -> EF_OV
  R_OV3 90.9 kOhm, 1 %, 0603   EF_OV -> GND
  R_ILIM 121 Ohm, 1 %, 0603    U3 pin 8 -> GND
  R_IMON 1.00 kOhm, 1 %, 0603  U3 pin 9 -> GND (current monitor output, 0.243 V/A)
  C_ITIMER 4.7 nF, 16 V, X7R, 0603   U3 pin 7 -> GND
  C_RETRY 2.2 nF, 16 V, X7R, 0603    U3 pin 10 -> GND
  C_NRETRY 4.7 nF, 16 V, X7R, 0603   U3 pin 11 -> GND
  C_DVDT 4.7 nF, 50 V, X7R, 0603     U3 pin 15 -> GND
  C_EFIN 0.1 uF, 25 V, X7R, 0603     VOUT -> GND (U3 IN bypass)
  C_EFOUT 0.1 uF, 25 V, X7R, 0603    EF_OUT -> GND (U3 OUT bypass)
  C_OUT1 22 nF, 50 V, X7R, 0603      U4 ANODE bypass (EF_OUT -> GND)
  C_OUT2 0.1 uF, 25 V, X7R, 0603     U4 VCAP–ANODE (pins 1–6)

U3 pin connections (TPS25983 RGE-24; Pad 1 = IN, Pad 2 = GND):
  pins 1,2,3,16 + Pad 1  IN        -> VOUT
  pins 4,5,14   + Pad 2  GND       -> GND
  pin 6   EN/UVLO -> EF_EN
  pin 7   ITIMER  -> C_ITIMER pin 1 (pin 2 -> GND)
  pin 8   ILIM    -> R_ILIM pin 1 (pin 2 -> GND)
  pin 9   IMON    -> R_IMON pin 1 (pin 2 -> GND)   [0.243 V/A typ; 1.94 V @ 8 A]
  pin 10  RETRY_DLY -> C_RETRY pin 1 (pin 2 -> GND)
  pin 11  NRETRY  -> C_NRETRY pin 1 (pin 2 -> GND)
  pin 12  OVLO    -> EF_OV
  pin 13  PG      -> not connected (open-drain; unused)
  pin 15  dVdt/BGATE -> C_DVDT pin 1 (pin 2 -> GND); no external blocking FET used
  pins 17–24      OUT       -> EF_OUT

  R_OV1: pin 1 -> VOUT ; pin 2 -> EF_EN
  R_OV2: pin 1 -> EF_EN ; pin 2 -> EF_OV
  R_OV3: pin 1 -> EF_OV ; pin 2 -> GND
  C_EFIN:  VOUT–GND ; C_EFOUT: EF_OUT–GND

U4 / Q4 pin connections:
  U4 pin 1 VCAP    -> U4_VCAP -> C_OUT2 pin 1
  U4 pin 2 GND     -> GND
  U4 pin 3 EN      -> EF_OUT (always enabled)
  U4 pin 4 CATHODE -> BAT_PROT
  U4 pin 5 GATE    -> Q4_GATE -> Q4 pin 4 (G)
  U4 pin 6 ANODE   -> EF_OUT ; C_OUT1 pin 1 (pin 2 -> GND) ; C_OUT2 pin 2
  Q4 pins 1,2,3 (S) -> EF_OUT
  Q4 pins 5,6,7,8 (D) -> BAT_PROT

Thresholds (equations from TPS25983 datasheet, R1=1.10 M, R2=68.1 k, R3=90.9 k):
  VIN(UV) = VUVLO(R) x (R1+R2+R3)/(R2+R3)  -> 9.50 V typ (9.16–9.94 V worst case)
  VIN(OV) = VOV(R)   x (R1+R2+R3)/R3      -> 16.76 V typ (14.93–17.66 V worst case)
  Divider current 11.4 uA @ 14.4 V (> 20 x 0.13 uA pin leakage requirement)
  OVLO recovery (falling) ~15.2 V typ ; UVLO falling ~8.7 V typ
  ILIM    = 1460/R_ILIM + 0.11            -> 12.18 A typ (10.6–13.4 A)
  t_ITIMER = C_ITIMER x 0.98 V / 2.1 uA   -> 2.19 ms typ
  t_RETRY_DLY = 128 x (C+4pF) x 0.75/2.05 -> 103 ms typ
  N_RETRY (C_RETRY 2.2 nF, C_NRETRY 4.7 nF) -> 16 retries, then latch-off
  Slew rate = 4600 / C_DVDT(pF)           -> 0.98 V/ms (0->14.4 V in ~14.7 ms)
  IMON = 243 uA/A x R_IMON                -> 1.94 V @ 8 A, 2.95 V @ 12 A

Operation:
- Normal: VOUT > 9.5 V enables U3; EF_OUT ramps at 0.98 V/ms; U4/Q4 turn on when
  EF_OUT exceeds BAT_PROT by ~20 mV. U3 carries the charge current (2.7–4.5 mOhm).
- Over-voltage: VOUT > 16.76 V typ -> OVLO pin > 1.21 V -> U3 off in 2.6 us typ ->
  EF_OUT falls -> U4/Q4 block -> battery isolated. Recovers when VOUT < ~15.2 V.
  Worst-case OVLO minimum 14.93 V is still above the phase-1 14.32 V CV clamp
  (14.4 V battery max), so it cannot nuisance-trip in regulation.
- Over-current: IOUT > ILIM (12.18 A typ, min 10.6 A) for > t_ITIMER (2.19 ms typ) ->
  circuit breaker opens. 10.6 A min vs phase-1 peak inductor current 9.66 A at 30 V
  gives +10 % margin, so ripple never trips it. Recovery: 103 ms delay, 16 retries,
  then latch-off; latch resets when VOUT/EN falls (PV removed). Change C_NRETRY to
  GND for infinite retries if preferred.
- Short circuit: fast-trip (<400 ns typ per datasheet) plus F1 on the battery side.
- Night / no PV: VOUT falls; U4 blocks as soon as EF_OUT < BAT_PROT (the battery can
  no longer hold VOUT up through U3); U3 turns off at UVLO 9.5 V. Battery dark current
  is only the block-3 sense network (~0.2 mA).
- OVLO/UVLO pin voltage check: at VOUT = 30 V (abs max), EN = 3.79 V, OVLO = 2.17 V,
  both below the 6 V recommended pin limit.

Design notes:
- U3 is placed on VOUT (converter side), not on BAT_PROT: it sees 0–14.4 V in normal
  operation, the divider stays accurate, and the output ideal diode U4 provides the
  reverse-current block that U3 alone cannot do while ON.
- UVLO 9.5 V means a battery below ~9.5 V will not be charged; that is a deeply
  discharged 12 V battery and should be recovered externally (note in manual).
- The IMON output (0.243 V/A) is available for the external MPPT / CC-CV loop; it is
  not part of this protection spec.
- CV sensing must be taken at BAT_OUT/BAT_PROT, not VOUT: the protection chain drops
  ~0.16 V at 8 A (20 mV Q3 + 20 mV Q4 + 22 mV U3 + 35 mV Q5 + 62 mV F1).

--------------------------------------------------------------------------------
## 8. COMPLETE BOM (protection sub-circuit)

REF      MPN                        PKG             QTY  FUNCTION
-------  -------------------------  --------------  ---  --------------------------------------
U2       LM74700QDBVRQ1             SOT-23-6 (DBV)  1    Input ideal-diode controller
Q3       BSC070N10NS5ATMA1          PG-TDSON-8      1    Input ideal-diode N-FET, 100 V
D1       5.0SMDJ30CA                DO-214AB        1    Input bidirectional TVS 5 kW, 30 V
C_IN1    22 nF 50 V X7R             0603            1    U2 ANODE bypass
C_IN2    0.1 uF 25 V X7R            0603            1    U2 VCAP–ANODE charge-pump cap
U3       TPS259830ONRGER            VQFN-24 (RGE)   1    OV/OC/UV disconnect eFuse (circuit breaker)
U4       LM74700QDBVRQ1             SOT-23-6 (DBV)  1    Output ideal-diode controller (reverse current)
Q4       CSD18540Q5B                SON 5x6         1    Output ideal-diode N-FET, 60 V
R_OV1    1.10 MOhm 1 %              0603            1    U3 UVLO/OVLO divider top
R_OV2    68.1 kOhm 1 %              0603            1    U3 UVLO/OVLO divider mid
R_OV3    90.9 kOhm 1 %              0603            1    U3 OVLO divider bottom
R_ILIM   121 Ohm 1 %                0603            1    U3 current limit
R_IMON   1.00 kOhm 1 %              0603            1    U3 current monitor load
C_ITIMER 4.7 nF 16 V X7R            0603            1    U3 over-current blanking
C_RETRY  2.2 nF 16 V X7R            0603            1    U3 auto-retry delay
C_NRETRY 4.7 nF 16 V X7R            0603            1    U3 retry count (16 then latch)
C_DVDT   4.7 nF 50 V X7R            0603            1    U3 output slew rate
C_EFIN   0.1 uF 25 V X7R            0603            1    U3 IN bypass (VOUT)
C_EFOUT  0.1 uF 25 V X7R            0603            1    U3 OUT bypass (EF_OUT)
C_OUT1   22 nF 50 V X7R             0603            1    U4 ANODE bypass
C_OUT2   0.1 uF 25 V X7R            0603            1    U4 VCAP–ANODE charge-pump cap
F1       0287010.PXCN               ATO blade       1    Battery fuse 10 A 32 VDC, 1000 A interrupt
XF1      178.6164.0001              TH, PCB         1    ATO-FLR fuse holder (11 A cont.)
Q5       IPD90P04P4L04ATMA2         PG-TO252-3      1    Reverse-battery P-FET, -40 V, 4.3 mOhm
D2       BZX84-C12,215              SOT-23          1    Q5 VGS clamp 12 V
R5       100 kOhm 1 %               0603            1    Q5 gate-source pull-up (off)
R6       100 kOhm 1 %               0603            1    Battery presence divider top
R7       100 kOhm 1 %               0603            1    Battery presence divider bottom
Q6       2N7002LT1G                 SOT-23          1    Q5 gate pull-down switch
J1, J2   connector TBD               —               2    PV input / battery output terminals
                                                        (net interface points only; not selected here)

Not included (phase 1 or later): phase-1 buck BOM, R_CS_IN/R_CS_OUT, MPPT/CC-CV loop,
input fuse (optional, see open items), battery-side TVS (optional, see open items).

--------------------------------------------------------------------------------
## 9. CALCULATIONS

9.1 U3 OVLO/UVLO divider (TPS25983 datasheet eq. 11/12; VUVLO(R) 1.18/1.20/1.23 V,
    VOV(R) 1.10/1.21/1.25 V; 1 % resistors, worst case threshold + tolerance):
    R1 = 1.10 M, R2 = 68.1 k, R3 = 90.9 k -> Rtotal = 1.2590 M
    UVLO rising  = 1.20 x 1.2590M/159.0k = 9.50 V ; 9.16–9.94 V
    OVLO rising  = 1.21 x 1.2590M/90.9k  = 16.76 V; 14.93–17.66 V
    OVLO falling = 1.10 x 1.2590M/90.9k  = 15.23 V typ (1.08–1.125 V: 14.7–15.9 V)
    UVLO falling = 1.10 x 1.2590M/159.0k = 8.71 V typ
    Divider current at 14.4 V = 11.4 uA (pin leakage 0.13 uA max -> ratio 88)

9.2 Current limit / timers (TPS25983):
    R_ILIM 121 Ohm -> ILIM = 1460/121 + 0.11 = 12.18 A typ; using the datasheet's
      R_ILIM=182 Ohm spread (7.1/8.13/8.96 A) the min/max are 10.6 A / 13.4 A.
      Phase-1 peak inductor current at 8 A out / 30 V in = 9.66 A -> min ILIM margin 10 %.
    t_ITIMER = 4.7 nF x 0.98 V / 2.1 uA = 2.19 ms typ (data extremes 0.8–1.15 V,
      1.48–2.65 uA -> 1.4–3.7 ms).
    t_RETRY_DLY = 128 x (2200+4) pF x 0.75 V / 2.05 uA = 103 ms typ (60–134 ms).
    N_RETRY = 4 x 4.7 nF / (2.2 nF + 4 pF) = 8.5 -> quantised to 16 retries, then latch.
    SR = 4600/4700 = 0.98 V/ms -> 14.4 V in 14.7 ms; inrush into phase-1 COUT
      (700 uF) ~0.69 A.
    IMON: 246 uA/A typ (243 typ per Rev C, 235–250 range) x 1.00 k = 0.243 V/A.

9.3 Loss budget at 115.2 W output (8.06 A rms output; 6.54 A input at 18 V,
    3.95 A input at 30 V):
    Q3 (V_AK = 20 mV)       18 V: 0.131 W   30 V: 0.079 W
    U3 (2.7 mOhm typ)       0.175 W  (0.292 W using 4.5 mOhm max over temperature)
    Q4 (V_AK = 20 mV)       0.161 W
    Q5 (4.3 mOhm x 1.5 hot) 0.419 W  (0.279 W cold)
    F1 (7.7 mOhm typ)       0.500 W  (62 mV)
    U3 bias (1.0 mA max)    0.014 W ; U2/U4 Iq (80 uA each) ~0.004 W
    Dividers                0.001 W
    TOTAL                   ~1.41 W at 18 V / ~1.35 W at 30 V
    Efficiency impact: 115.2/(115.2 + 3.163 + 1.41) = 96.2 % (from 97.3 % phase-1
    estimate, still above the 92 % target). Estimated, not measured.
    Series drop at 8 A: 20 mV Q3 + 22 mV U3 + 20 mV Q4 + 35 mV Q5 + 62 mV F1 = 159 mV.
    Q5 thermal: 0.42 W on ~6 cm2 2 oz Cu (RthJA ~40–62 C/W) -> ~17–26 C rise (estimate).

9.4 Stress / coordination summary:
    Positive surge: PV_PROT = 48.4 V max @ 103 A (TVS rating). Limits: CIN 50 V (96.8 %
      of rating — tight), Q1/Q2 60 V (81 %), U2 CATHODE 65 V (74 %), LM5116 100 V (48 %).
    Negative surge: |clamp| 48.4 V @ 103 A (10/1000 us), 62.5 V @ 618 A (8/20 us).
      V(PV_PROT)+|clamp| = 78.4 V / 92.5 V -> Q3 100 V (78 % / 92.5 %), U2 ANODE
      -62.5 V vs -65 V (96 % worst 8/20), U2 CATHODE–ANODE 78.4 V @ 103 A vs 75 V abs max.
      Interpolated clamps (VBRmax 36.8 V + I x (VC-VBRmax)/IPP):
        10/1000 us: 8 A -> 38.3 V ; 31 A -> 40.3 V ; 62 A -> 43.8 V ; 73 A -> 45.0 V
        8/20 us:   62 A -> 39.4 V ; 197 A -> 45.0 V
      -> U2 C-A limit (75 V) is met for negative surge currents <= ~73 A (10/1000 us)
      and <= ~197 A (8/20 us). This assumes PV_PROT holds 30 V during the surge.
    Reverse battery: Q5 VDS = BAT_PROT - BAT_F = 14.4 - (-14.4) = 28.8 V worst vs 40 V
      (72 %); U2/U4/U3 never see a negative rail.
    U3 IN abs max 30 V: during a fault with Q1 shorted and the input at the 48.4 V TVS
      clamp, VOUT could exceed 30 V for the 2.6 us OVLO response time -> over abs max.
      Fault-on-fault case; recorded as an open item, not mitigated here.

--------------------------------------------------------------------------------
## 10. BEHAVIOUR SUMMARY

Condition                    Q3    Q5    U3       U4/Q4   Result
---------------------------  ----  ----  -------  ------  ---------------------------------
Normal (PV 18–30 V, bat OK)  ON    ON    ON       ON      Charge path ~159 mV drop @ 8 A
Night / PV removed           OFF   ON    OFF      OFF     Battery isolated, ~0.2 mA dark
Panel reversed               OFF   ON    (VOUT=0) OFF     No current; D1 off (bidirectional)
Battery reversed             ON*   OFF   ON/OFF   ON*     No current; Q5 blocks 28.8 V max
Battery absent               ON    OFF   ON       ON      BAT_PROT live, BAT_OUT dead
VOUT > 16.76 V typ           ON    ON    OFF      OFF     Battery disconnected in 2.6 us
IOUT > 12.2 A typ >2.2 ms    ON    ON    OFF      OFF     Retry x16 @ 103 ms, then latch
Battery short (BAT_OUT)      ON    ON    —        —       F1 opens (1000 A interrupt)
* converter live from PV; no current flows because Q5 blocks.

--------------------------------------------------------------------------------
## 11. CHECKS PERFORMED, OPEN ITEMS, AND WHAT IS NOT VERIFIED

Datasheet-level checks performed:
- Pin names/numbers for U2/U4 (DBV-6), U3 (RGE-24), Q3, Q4, Q5, Q6, D2 against datasheets.
- Voltage/current rating checks listed in 9.4 against each part's abs max/recommended max.
- Threshold arithmetic and tolerance stack-up in 9.1–9.2.
- Loss and drop estimates in 9.3.

Open items / risks:
1. CIN 50 V vs TVS clamp 48.4 V: only 3.2 % margin. Recommend upgrading the phase-1
   input capacitors to 63 V parts (same footprint, larger case) at the next BOM review.
2. Panel Voc at cold: if Voc can exceed 30 V, D1 must be re-selected (33 V standoff,
   clamp 53.3 V), which in turn exceeds the 50 V CIN — so the CIN upgrade in item 1 is
   a prerequisite. Confirm the array Voc at minimum ambient.
3. U2 CATHODE–ANODE abs max (75 V) vs 30 V + negative clamp: legal up to ~73 A
   (10/1000 us) / ~197 A (8/20 us) of negative surge current; the TVS is rated to
   103 A / 618 A. If high-energy negative differential surges are credible, verify by
   transient test or use a lower-dynamic-resistance part (e.g. 5.0SMDJ30CA is already
   the 5 kW option; a 60 V+ controller would be needed for full margin). Panel-sourced
   negative transients (<= 8 A) give 68.3 V, which is legal.
4. Battery fuse loading: 8 A continuous on a 10 A ATO = 80 %. If the enclosure ambient
   exceeds ~60 C, move to 15 A ATO (0287015.PXCN).
5. UVLO 9.5 V prevents charging a battery below ~9.5 V; document in the manual.
6. CV/MPPT sensing point: must be BAT_OUT/BAT_PROT, not VOUT, to include the ~0.16 V
   protection-chain drop at 8 A.
7. U3 IN abs max 30 V can be exceeded for ~2.6 us in the double-fault (Q1 shorted plus
   input surge). Consider adding a 30–33 V clamp on VOUT if that fault class matters.
8. No TVS on BAT_OUT, no input fuse on PV_IN (not requested). Recommend a battery-side
   transient suppressor and an 8 A PV input fuse in the product hardening phase.
9. KiCad symbol/footprint pin-map verification, ERC, SPICE/transient simulation, thermal
   measurement and bench validation have NOT been done (explicit scope of this phase:
   specification only, no KiCad files generated).
10. Datasheet revisions were read from the web (see section 12); confirm the exact
    orderable suffix and review the latest revision before BOM release.

--------------------------------------------------------------------------------
## 12. SOURCES

- TI LM74700-Q1, "Low IQ Reverse Battery Protection Ideal Diode Controller", SNOSD17G
  (Rev. G): pin table 5-1 (DBV-6), abs max table 6.1 (ANODE -65..65 V, CATHODE–ANODE
  -5..75 V, GATE–ANODE 15 V, external capacitance ANODE 22 nF), 20 mV regulation,
  <0.75 us reverse blocking, EN to ANODE.
- TI TPS25983, "2.7V to 26V, 2.7mOhm, 20A Integrated Hot-Swap...", SLVSHH5C (Rev. C):
  pin table 5-1 (RGE-24), abs max/rec. operating (IN 2.7–26 V, 30 V abs max; EN/UVLO
  and OVLO 6 V rec.), VUVLO(R) 1.18/1.2/1.23 V, VOV(R) 1.10/1.21/1.25 V, VOV(F)
  1.08/1.1/1.125 V, tOVP 2.6 us, RON 2.7/4.5 mOhm, ILIM equation 5, ITIMER eq. 6,
  dVdt eq. 4, RETRY/NRETRY eq. 9/10, IMON gain 243 uA/A, orderable addendum
  TPS259830LNRGER / TPS259830ONRGER.
- Infineon BSC070N10NS5, datasheet Rev. 2.3 (2019-11-13): 100 V, 7.0 mOhm max @10 V,
  VGS(th) 2.2/3.0/3.8 V, VGS +/-20 V, pin 1–3 S, 4 G, 5–8 D.
- Infineon IPD90P04P4L-04, datasheet Rev. 1.2 (2019-07-04): -40 V, RDS(on) 4.3 mOhm max
  @-10 V, VGS +5/-16 V, pin 1 G, 2/tab D, 3 S; OPN IPD90P04P4L04ATMA2.
- TI CSD18540Q5B, SLPS488B (Rev. B): 60 V, 1.8 mOhm typ @10 V, pin 1–3 S, 4 G, 5–8 D.
- Littelfuse 5.0SMDJ series datasheet: 5.0SMDJ30CA VR 30 V, VBR 33.3–36.8 V, VC 48.4 V
  @ 103 A (10/1000 us), 8/20 us 618 A, IR 5 uA; product page VC 48.4 V, Ipp 8x20 618 A.
- Littelfuse 287 series ATOF (0287010.PXCN): 10 A, 32 VDC, 1000 A interrupt,
  cold R 7.7 mOhm, typ drop 109 mV, I2t 115 A2s.
- Littelfuse ATO-FLR datasheet (178.6164.0001): 32 V, 1-pin terminals, 11 A continuous,
  15 A max, PCB mount.
- onsemi 2N7002L datasheet: 60 V, +/-115 mA, VGS +/-20 V, SOT-23 pin 1 G, 2 S, 3 D
  (STYLE 21, 2N7002LT1G).
- Nexperia BZX84 series datasheet Rev. 7: SOT-23 pin 1 A, 2 n.c., 3 K; BZX84-C12
  11.4–12.7 V @ 5 mA.
- Phase 1: phase1_power_stage.md (input range, 14.32 V clamp, 9.66 A peak inductor
  current, 50 V CIN, 60 V Q1/Q2, 6.54 A max input current, 97.3 % efficiency estimate).
