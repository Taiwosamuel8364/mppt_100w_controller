POWER-STAGE BOM AND CALCULATIONS — 100 W MPPT SYNCHRONOUS BUCK

Scope: power stage only. No KiCad files generated.

Topology selected: synchronous buck with two external N-channel MOSFETs and an LM5116 controller with integrated high-side/low-side N-FET gate drivers and adaptive dead time. LM5116 is a synchronous buck controller, not an MPPT controller. The MPPT and CC/CV loop must be external. The closest single-chip integrated MPPT synchronous buck charger, TI BQ24650, has a recommended input range of 5–28 V, so it does not meet the 30 V input requirement with margin.

1. DESIGN POINT AND ASSUMPTIONS

- Input: 18–30 V DC
- Output: 12 V nominal, 14.4 V maximum
- Output current: 8 A maximum
- Maximum output power: 14.4 V × 8 A = 115.2 W
- 100 W at 14.4 V corresponds to 6.94 A; the design below covers the full 115.2 W condition.
- Switching frequency: 150 kHz
- Inductor: 15 µH
- Controller gate drive: VCC ≈ 7.4 V
- Loss assumptions: hot RDS(on) 3.3 mΩ per FET; hot inductor DCR 14.3 mΩ; HS tr+tf 20 ns; Qrr 30 nC; core loss 0.08–0.30 W; controller bias 6 mA; Qg 35 nC at 7.4 V; 40 ns dead time; 0.20 W PCB/connector allowance; optional snubber allowance.

Not included: MPPT controller, current-sense amplifiers, fuse, reverse-current blocking, battery reverse-polarity protection, output transient protection.

2. POWER PATH

VIN+ → R_CS_IN 5 mΩ → input capacitor bank → Q1 high-side → SW → L1 15 µH → VOUT
Q2 low-side: SW → Q2 → R_CS_OUT 7 mΩ → PGND
COUT: VOUT → PGND

R_CS_IN is in the panel input line and measures average panel current. R_CS_OUT is in the low-side MOSFET source and is the LM5116 current-limit sense resistor; it also provides output-current information if sampled during Q2 on-time.

3. POWER-STAGE BOM

REF       PART / MPN                 PACKAGE       KEY RATINGS                                      QTY  USE
U1        LM5116MHX/NOPB             HTSSOP-20     6–100 V input, 3.5 A peak gate drive,            1   Synchronous buck controller
                                                     50 kHz–1 MHz, two N-FET drivers
Q1, Q2    CSD18540Q5B               SON 5×6       60 V, 1.8 mΩ typ / 2.2 mΩ max, Qg 41 nC,         2   HS and LS N-channel MOSFETs
                                                     29 A at TA=25°C on 1 in² 2 oz Cu
L1        XAL1510-153MED            16.2×15.2 mm  15 µH ±20%, DCR 9.17 mΩ typ / 12.4 mΩ max,        1   Main buck inductor
                                                     23 A Isat, 13 A Irms (20°C rise)
R_CS_IN   WSL36375L000FEA           3637          5 mΩ ±1%, 3 W, 4-terminal Kelvin, AEC-Q200       1   High-side input current shunt
R_CS_OUT  WSL36377L000FEA           3637          7 mΩ ±1%, 3 W, 4-terminal Kelvin, AEC-Q200       1   Low-side current-limit / output-current shunt
CIN_C     4× GRM32ER71H106KA12L      1210          10 µF, 50 V, X7R                                4   Input ceramic bank
CIN_B     2× A767MU107M1HLAE027      10×12.6 mm    100 µF, 50 V polymer, ESR 27 mΩ, 1.7 A rms       2   Input bulk bank
COUT_C    4× GRM32DR71E106KA12L      1210          10 µF, 25 V, X7R                                4   Output ceramic bank
COUT_B    2× 25SVPF330M              10×12.7 mm    330 µF, 25 V polymer, ESR 14 mΩ, 5 A rms         2   Output bulk bank
D_BST     BAV21W-7-F                 SOD-123       200 V, 250 mA fast switching diode              1   Bootstrap diode
C_BST     1 µF, 25 V, X7R             0603          Bootstrap capacitor                             1   HB–SW
C_VCC     1 µF, 25 V, X7R             0603          VCC decoupling                                  1   VCC–PGND
R_HO,    2.2 Ω, 1%                    0603          Gate resistors                                  2   HO and LO
R_LO
R_RT      22.1 kΩ, 1%                 0603          Sets 150 kHz                                    1   RT/SYNC–AGND
C_RAMP    1.0 nF, 50 V, C0G          0603          Ramp capacitor                                  1   RAMP–AGND
R_FB1     110 kΩ, 0.1%               0603          Feedback upper                                  1   VOUT–FB
R_FB2     10.2 kΩ, 0.1%              0603          Feedback lower                                  1   FB–AGND
R_UV1     124 kΩ, 1%                  0603          UVLO upper                                      1   VIN–UVLO
R_UV2     10 kΩ, 1%                  0603          UVLO lower                                      1   UVLO–AGND
R_DEMB    10 kΩ, 1%                  0603          Full synchronous operation                      1   DEMB–AGND
C_SS      0.1 µF, 16 V, X7R           0603          Soft-start capacitor                            1   SS–AGND
R_SNUB    2.2 Ω, 1 W                  1206          Optional SW snubber resistor                   1   DNP until ringing measured
C_SNUB    1.0 nF, 100 V, C0G          0603          Optional SW snubber capacitor                  1   DNP

Notes: VCCX must be tied to ground if unused. CS and CSG must be Kelvin-connected to R_CS_OUT. R_CS_IN also needs Kelvin sensing and a current-sense amplifier rated for 30 V common mode, such as INA240. The COMP compensation network is not sized here because it depends on the external MPPT/CC-CV loop.

4. CALCULATIONS

4.1 Operating point and inductor

D = VOUT / VIN
ΔIL = VOUT × (1 − D) / (fSW × L)
Ipk = IOUT + ΔIL/2
IL,rms = sqrt(IOUT² + ΔIL²/12)

At VOUT = 14.4 V, fSW = 150 kHz, L = 15 µH:

VIN   D       ΔIL     Ipk     IL,rms   IIN at 115.2 W   IIN at 100 W
18 V  0.800   1.28 A  8.64 A  8.01 A  6.54 A           5.67 A
24 V  0.600   2.56 A  9.28 A  8.03 A  4.92 A           4.27 A
30 V  0.480   3.33 A  9.66 A  8.06 A  3.95 A           3.43 A

Inductor ripple at 30 V is 3.33 A, or 42% of 8 A. L1 has 23 A saturation and 13 A rms rating, giving comfortable margin over the 9.66 A peak.

4.2 Timing, ramp, feedback, current limit

RT = (1/fSW − 450 ns) / 284 pF = 21.89 kΩ → 22.1 kΩ gives 148.7 kHz.

CRAMP = gm × L / (A × RS) = 5 µA/V × 15 µH / (10 × 7 mΩ) = 1.07 nF → 1.0 nF.

Output voltage clamp:
VOUT = 1.215 V × (1 + 110 kΩ / 10.2 kΩ) = 14.32 V.

LM5116 peak current limit:
IPEAK = 1.1 V / (A × RS) − (25 µA / CRAMP) × tON

At 30 V: 12.3 A minimum, 14.6 A typical.
At 18 V: 11.5 A minimum, 13.8 A typical.
Peak load current: 9.66 A at 30 V.
Minimum current-limit margin: about 27% at 30 V.
Inductor saturation: 23 A, well above the 14.6 A typical limit.

Shunt sense voltages:
- R_CS_IN: 5 mΩ × 6.54 A = 32.7 mV at 18 V input, full load.
- R_CS_OUT: 7 mΩ × 8 A = 56 mV average during Q2 on-time; 9.66 A peak gives 67.6 mV.

4.3 Loss estimate at worst-case full load

Condition: VIN = 30 V, VOUT = 14.4 V, IOUT = 8 A, POUT = 115.2 W, fSW = 150 kHz.

LOSS ITEM                              LOSS       NOTES
High-side MOSFET conduction           0.103 W    D × IL,rms² × 3.3 mΩ
Low-side MOSFET conduction            0.111 W    (1−D) × IL,rms² × 3.3 mΩ
High-side switching                   0.360 W    0.5 × VIN × IOUT × 20 ns × fSW
High-side Coss loss                   0.042 W    0.5 × 622 pF × VIN² × fSW
Qrr and dead-time loss                0.173 W    30 nC Qrr + 40 ns body-diode conduction
Controller bias + gate drive          0.495 W    VIN × (6 mA + 2 × 35 nC × 150 kHz)
High-side input shunt                 0.078 W    IIN² × 5 mΩ
Low-side shunt                        0.236 W    (1−D) × IL,rms² × 7 mΩ
Inductor copper                       0.928 W    IL,rms² × 14.3 mΩ hot DCR
Inductor core                         0.300 W    Estimate; verify with Coilcraft loss tool
Input/output capacitor ESR            0.016 W    Effective bank ESR
PCB, connectors, snubber, bootstrap   0.320 W    Allowance
TOTAL                                3.163 W

Efficiency = 115.2 / (115.2 + 3.163) = 97.3%.

4.4 Efficiency summary

VIN   Efficiency at 115.2 W   Efficiency at 100 W
18 V  97.9%                   98.0%
24 V  97.6%                   97.7%
30 V  97.3%                   97.3%

Calculated efficiency is about 97.3–97.9% at full load, above the 92% target. These are estimated values from datasheet parameters and the assumptions above, not measured or SPICE-verified results. Even with 1.5% additional unmodeled loss, efficiency remains above 95%.

5. CHECKS AND OPEN ITEMS

- Voltage margin: 30 V maximum input versus 60 V MOSFETs, 50 V input capacitors, and 100 V controller. 14.4 V output versus 25 V output capacitors.
- Current margin: 8 A output versus 29 A MOSFET rating; 9.66 A peak versus 23 A inductor Isat; 3 W shunts versus under 0.5 W actual dissipation.
- Thermal estimate: Q1 dissipates roughly 0.5 W and Q2 roughly 0.3 W at 30 V full load. On 1 in² of 2 oz copper, the CSD18540Q5B RθJA is about 50°C/W; junction temperature rise is modest, but verify on the actual board.
- Gate-drive budget: estimated gate current is 2 × 35 nC × 150 kHz = 10.5 mA. LM5116 VCC LDO minimum current limit is 15 mA. Margin is adequate but not large; verify at temperature and do not raise fSW or Qg without checking this. If necessary, reduce fSW or provide an external VCC bias.
- MPPT is not implemented by LM5116. It provides output-voltage regulation and cycle-by-cycle current limit. An external MPPT/CC-CV controller must adjust the feedback/compensation node using panel voltage/current and battery voltage/current.
- R_CS_IN needs a 30 V common-mode current-sense amplifier. R_CS_OUT can be sampled during Q2 on-time for output current, or an additional low-side amplifier can be used.
- Reverse-current blocking is not in this BOM. A real solar controller needs an input ideal-diode or blocking diode to prevent battery discharge at night. A Schottky diode would add roughly 2–3 W and reduce efficiency to about 95%, still above 92%; an ideal-diode MOSFET would add much less loss.
- Loop compensation, soft-start timing verification, thermal simulation, SPICE simulation, and bench validation are not performed.

SOURCES

TI LM5116 datasheet SNVS499I; TI CSD18540Q5B datasheet SLPS488B; Coilcraft XAL1510 datasheet Doc 947; Vishay WSL3637 datasheet Doc 30099; Murata GRM32ER71H106KA12 and GRM32DR71E106KA12 data sheets; KEMET A767MU107M1HLAE027 data sheet; Panasonic 25SVPF330M data sheet; TI BQ24650 datasheet SLUSA75B.
