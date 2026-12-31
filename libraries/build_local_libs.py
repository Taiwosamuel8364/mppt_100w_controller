#!/usr/bin/env python3
"""Build project-local KiCad libraries for the 100 W MPPT controller.

Generates:
  libraries/MPPT_local.kicad_sym        LM5116, TPS25983, WSL3637 (named pins)
  libraries/MPPT_local.pretty/VQFN-24_RGE0024M.kicad_mod
  libraries/MPPT_local.pretty/WSL3637_4Terminal.kicad_mod
  sym-lib-table, fp-lib-table (project-local entries)

Pin data source: phase1_power_stage.md, phase2_protection.md, phase3_control.md,
phase4_kicad_libs.md (pin tables quoted there from the datasheets).
Footprint sources:
  VQFN-24_RGE0024M: TI RGE0024M land pattern dimensions recorded in phase4 section 5.1.
  WSL3637_4Terminal: CERN KiCad library footprint
    RES_VISHAY_WSL3637_0R002-0R01 (CERN-OHL-P-2.0), pad names mapped
    1=I1, 2=E1, 3=E2, 4=I2 per phase4 section 5.1.
"""
from pathlib import Path
import math
import uuid

HERE = Path(__file__).resolve().parent
LIBNAME = "MPPT_local"


def uid(tag: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "mppt100w/" + tag))


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


FONT = '(effects (font (size 1.27 1.27)))'


def prop(name, value, x, y, hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = " (hide yes)" if hide else ""
    return (
        f'\t\t(property "{esc(name)}" "{esc(value)}"\n'
        f"\t\t\t(at {x} {y} 0)\n"
        f"\t\t\t(show_name no)\n"
        f"\t\t\t(do_not_autoplace no){h}\n"
        f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){j}\n\t\t\t)\n"
        f"\t\t)"
    )


def pin(etype, x, y, ang, length, name, number):
    return (
        f"\t\t\t(pin {etype} line\n"
        f"\t\t\t\t(at {x} {y} {ang})\n"
        f"\t\t\t\t(length {length})\n"
        f'\t\t\t\t(name "{esc(name)}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
        f'\t\t\t\t(number "{esc(number)}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
        f"\t\t\t)"
    )


def symbol(defn):
    """defn: dict(name, ref, descr, datasheet, body=(x1,y1,x2,y2), pins=[(side,y,x,...)])."""
    name = defn["name"]
    x1, y1, x2, y2 = defn["body"]
    out = [f'\t(symbol "{name}"']
    out.append("\t\t(pin_names\n\t\t\t(offset 0.762)\n\t\t)")
    out.append("\t\t(exclude_from_sim no)")
    out.append("\t\t(in_bom yes)")
    out.append("\t\t(on_board yes)")
    out.append("\t\t(in_pos_files yes)")
    out.append("\t\t(duplicate_pin_numbers_are_jumpers no)")
    out.append(prop("Reference", defn["ref"], x1 + 1.27, y2 + 1.27, justify="left"))
    out.append(prop("Value", name, x1 + 1.27, y1 - 1.27, justify="left"))
    out.append(prop("Footprint", defn.get("footprint", ""), 0, 0, hide=True))
    out.append(prop("Datasheet", defn.get("datasheet", ""), 0, 0, hide=True))
    out.append(prop("Description", defn.get("descr", ""), 0, 0, hide=True))
    out.append(f'\t\t(symbol "{name}_0_1"')
    out.append(
        "\t\t\t(rectangle\n"
        f"\t\t\t\t(start {x1} {y1})\n\t\t\t\t(end {x2} {y2})\n"
        "\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n"
        "\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)"
    )
    out.append("\t\t)")
    out.append(f'\t\t(symbol "{name}_1_1"')
    for p in defn["pins"]:
        out.append("\t" + pin(*p))
    out.append("\t\t)")
    out.append("\t\t(embedded_fonts no)")
    out.append("\t)")
    return "\n".join(out)


def make_lm5116():
    # Body 35.56 x 38.10 mm. Left x=-20.32 (ang 0), right x=20.32 (ang 180).
    left = [
        ("VIN", "1", "power_in"),
        ("UVLO", "2", "input"),
        ("RT/SYNC", "3", "input"),
        ("EN", "4", "input"),
        ("RAMP", "5", "passive"),
        ("SS", "7", "passive"),
        ("FB", "8", "input"),
        ("COMP", "9", "output"),
        ("DEMB", "11", "input"),
        ("CS", "12", "input"),
        ("CSG", "13", "input"),
    ]
    right = [
        ("VOUT", "10", "input"),
        ("LO", "15", "output"),
        ("HO", "19", "output"),
        ("SW", "20", "passive"),
        ("HB", "18", "power_in"),
        ("VCCX", "17", "power_in"),
        ("VCC", "16", "power_out"),
        ("AGND", "6", "power_in"),
        ("PGND", "14", "power_in"),
        ("EP", "21", "power_in"),
    ]
    pins = []
    for i, (nm, num, typ) in enumerate(left):
        pins.append((typ, -20.32, round(16.51 - 2.54 * i, 2), 0, 2.54, nm, num))
    for i, (nm, num, typ) in enumerate(right):
        pins.append((typ, 20.32, round(16.51 - 2.54 * i, 2), 180, 2.54, nm, num))
    return dict(
        name="LM5116",
        ref="U",
        descr="Wide range synchronous buck controller, 6-100 V input, external N-FET drivers",
        datasheet="https://www.ti.com/lit/ds/symlink/lm5116.pdf",
        footprint="MPPT_local:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm",
        body=(-17.78, -19.05, 17.78, 19.05),
        pins=pins,
    )


def make_tps25983():
    left = [
        ("IN", "1", "power_in"),
        ("IN", "2", "power_in"),
        ("IN", "3", "power_in"),
        ("IN", "16", "power_in"),
        ("EN/UVLO", "6", "input"),
        ("ITIMER", "7", "passive"),
        ("ILIM", "8", "passive"),
        ("IMON", "9", "output"),
        ("RETRY_DLY", "10", "passive"),
        ("NRETRY", "11", "passive"),
        ("OVLO", "12", "input"),
        ("PG", "13", "open_collector"),
        ("dVdt/BGATE", "15", "passive"),
        ("IN", "25", "power_in"),
    ]
    right = [(f"OUT", str(n), "passive") for n in range(17, 25)]
    bottom = [
        ("GND", "4", "power_in", -7.62),
        ("GND", "5", "power_in", -2.54),
        ("GND", "14", "power_in", 2.54),
        ("GND", "26", "power_in", 7.62),
    ]
    pins = []
    for i, (nm, num, typ) in enumerate(left):
        pins.append((typ, -20.32, round(20.32 - 2.54 * i, 2), 0, 2.54, nm, num))
    for i, (nm, num, typ) in enumerate(right):
        pins.append((typ, 20.32, round(8.89 - 2.54 * i, 2), 180, 2.54, nm, num))
    for nm, num, typ, x in bottom:
        pins.append((typ, x, -25.4, 90, 2.54, nm, num))
    return dict(
        name="TPS25983",
        ref="U",
        descr="2.7-26 V, 20 A eFuse with OVLO/UVLO and circuit breaker; pin 25 = Pad 1 IN, pin 26 = Pad 2 GND",
        datasheet="https://www.ti.com/lit/ds/symlink/tps25983.pdf",
        footprint="MPPT_local:VQFN-24_RGE0024M",
        body=(-17.78, -22.86, 17.78, 22.86),
        pins=pins,
    )


def make_wsl3637():
    pins = [
        ("passive", -10.16, 2.54, 0, 2.54, "I1", "1"),
        ("passive", -10.16, -2.54, 0, 2.54, "E1", "2"),
        ("passive", 10.16, -2.54, 180, 2.54, "E2", "3"),
        ("passive", 10.16, 2.54, 180, 2.54, "I2", "4"),
    ]
    return dict(
        name="WSL3637",
        ref="R",
        descr="4-terminal Kelvin current-sense shunt; 1=I1, 2=E1, 3=E2, 4=I2",
        datasheet="https://www.vishay.com/docs/30099/wsl3637.pdf",
        footprint="MPPT_local:WSL3637_4Terminal",
        body=(-7.62, -5.08, 7.62, 5.08),
        pins=pins,
    )


def write_symbol_lib():
    syms = [make_lm5116(), make_tps25983(), make_wsl3637()]
    txt = (
        "(kicad_symbol_lib\n"
        "\t(version 20251024)\n"
        '\t(generator "kicad_symbol_editor")\n'
        '\t(generator_version "10.0")\n'
    )
    txt += "\n".join(symbol(s) for s in syms)
    txt += "\n)\n"
    (HERE / f"{LIBNAME}.kicad_sym").write_text(txt)


def fp_header(name, descr, ref_y, val_y):
    return [
        f'(footprint "{name}"',
        "\t(version 20241229)",
        '\t(generator "pcbnew")',
        '\t(generator_version "9.0")',
        '\t(layer "F.Cu")',
        f'\t(descr "{esc(descr)}")',
        f'\t(property "Reference" "REF**"\n\t\t(at 0 {ref_y} 0)\n\t\t(layer "F.SilkS")\n\t\t(uuid "{uid(name+"-ref")}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)',
        f'\t(property "Value" "{esc(name)}"\n\t\t(at 0 {val_y} 0)\n\t\t(layer "F.Fab")\n\t\t(uuid "{uid(name+"-val")}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)',
    ]


def fp_line(x1, y1, x2, y2, layer, width=0.1):
    return (
        "\t(fp_line\n"
        f"\t\t(start {x1} {y1})\n\t\t(end {x2} {y2})\n"
        f"\t\t(stroke\n\t\t\t(width {width})\n\t\t\t(type solid)\n\t\t)\n"
        f'\t\t(layer "{layer}")\n\t\t(uuid "{uid(f"{layer}-{x1}-{y1}-{x2}-{y2}")}")\n'
        "\t)"
    )


def fp_rect(x1, y1, x2, y2, layer, width=0.1):
    return "\n".join(
        [
            fp_line(x1, y1, x2, y1, layer, width),
            fp_line(x2, y1, x2, y2, layer, width),
            fp_line(x2, y2, x1, y2, layer, width),
            fp_line(x1, y2, x1, y1, layer, width),
        ]
    )


def pad(number, x, y, sx, sy, rot=0):
    return (
        f'\t(pad "{number}" smd rect\n'
        f"\t\t(at {x} {y} {rot})\n"
        f"\t\t(size {sx} {sy})\n"
        '\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n'
        f'\t\t(uuid "{uid("pad-"+str(number))}")\n'
        "\t)"
    )


def write_wsl3637_fp():
    # Geometry from CERN RES_VISHAY_WSL3637_0R002-0R01 (CERN-OHL-P-2.0).
    # Pad names mapped: 1=I1 (-3.735,1.145), 2=E1 (-3.735,-4.115),
    #                   3=E2 ( 3.735,-4.115), 4=I2 ( 3.735,1.145)
    lines = fp_header(
        "WSL3637_4Terminal",
        "WSL3637 4-terminal Kelvin shunt. Pads: 1=I1, 2=E1, 3=E2, 4=I2. "
        "Geometry from CERN RES_VISHAY_WSL3637_0R002-0R01 (CERN-OHL-P-2.0).",
        5.93,
        5.93,
    )
    lines.append(fp_rect(-5.46, -5.205, 5.46, 5.205, "F.CrtYd", 0.05))
    lines.append(fp_rect(-4.57, -4.89, 4.57, 4.51, "F.Fab", 0.1))
    lines.append(fp_line(-1.91, -4.89, 1.91, -4.89, "F.SilkS", 0.2))
    lines.append(fp_line(-1.91, 4.51, 1.91, 4.51, "F.SilkS", 0.2))
    # pad (size sx sy rot) - rotation 90 swaps the visual extent
    lines.append(pad("2", -3.735, -4.115, 1.68, 2.95, 90))  # E1 small sense
    lines.append(pad("3", 3.735, -4.115, 1.68, 2.95, 90))   # E2 small sense
    lines.append(pad("1", -3.735, 1.145, 7.62, 2.95, 90))   # I1 large current
    lines.append(pad("4", 3.735, 1.145, 7.62, 2.95, 90))    # I2 large current
    lines.append("\t(embedded_fonts no)")
    lines.append(")")
    (HERE / f"{LIBNAME}.pretty").mkdir(exist_ok=True)
    (HERE / f"{LIBNAME}.pretty" / "WSL3637_4Terminal.kicad_mod").write_text("\n".join(lines) + "\n")


def write_vqfn_fp():
    # TI RGE0024M per phase4 section 5.1:
    # 24 perimeter pads 0.575 x 0.24 mm, P0.5 mm, opposing pad centres 3.825 mm;
    # centre pad 25 (IN) 2.70 x 1.45 mm, pad 26 (GND) 2.70 x 0.85 mm, gap 0.15 mm.
    lines = fp_header(
        "VQFN-24_RGE0024M",
        "TI RGE0024M 4x4 mm VQFN-24 dual exposed pads; pad 25 = IN, pad 26 = GND. "
        "Draft land pattern from TI SLVSHH5C dimensions recorded in phase4.",
        -3.2,
        3.2,
    )
    lines.append(fp_rect(-2.6, -2.6, 2.6, 2.6, "F.CrtYd", 0.05))
    lines.append(fp_rect(-2.0, -2.0, 2.0, 2.0, "F.Fab", 0.1))
    lines.append(fp_line(-2.4, -2.15, -1.6, -2.15, "F.SilkS", 0.12))
    # pin 1 corner marker (two short silk strokes)
    lines.append(fp_line(-2.35, -2.35, -2.0, -2.35, "F.SilkS", 0.12))
    lines.append(fp_line(-2.35, -2.35, -2.35, -2.0, "F.SilkS", 0.12))
    c = 1.9125  # centre distance of perimeter pads from package centre
    offs = [-1.25, -0.75, -0.25, 0.25, 0.75, 1.25]
    # left edge: pins 1..6 top -> bottom (x = -c, pad 0.575 x 0.24)
    for i, o in enumerate(offs):
        lines.append(pad(str(1 + i), -c, o, 0.575, 0.24))
    # bottom edge: pins 7..12 left -> right (y = +c, pad 0.24 x 0.575)
    for i, o in enumerate(offs):
        lines.append(pad(str(7 + i), o, c, 0.24, 0.575))
    # right edge: pins 13..18 bottom -> top (x = +c)
    for i, o in enumerate(reversed(offs)):
        lines.append(pad(str(13 + i), c, o, 0.575, 0.24))
    # top edge: pins 19..24 right -> left (y = -c)
    for i, o in enumerate(reversed(offs)):
        lines.append(pad(str(19 + i), o, -c, 0.24, 0.575))
    # centre exposed pads (stack is 2.45 mm tall: 1.45 + 0.15 + 0.85)
    lines.append(pad("25", 0, -0.5, 2.7, 1.45))   # IN
    lines.append(pad("26", 0, 0.8, 2.7, 0.85))    # GND
    lines.append("\t(embedded_fonts no)")
    lines.append(")")
    (HERE / f"{LIBNAME}.pretty").mkdir(exist_ok=True)
    (HERE / f"{LIBNAME}.pretty" / "VQFN-24_RGE0024M.kicad_mod").write_text("\n".join(lines) + "\n")


def write_tables():
    proj = HERE.parent
    sym_libs = ["Device", "Diode", "Transistor_FET", "Connector_Generic",
                "Power_Management", "Amplifier_Current", "MCU_ST_STM32G4",
                "Regulator_Switching", "Regulator_Linear", "Reference_Voltage", "power"]
    fp_libs = ["Resistor_SMD", "Capacitor_SMD", "Diode_SMD", "LED_SMD",
               "Package_TO_SOT_SMD", "Inductor_SMD", "Package_SO", "Package_QFP",
               "Package_SON", "Connector_PinHeader_2.54mm", "Fuse"]
    rows = ['(sym_lib_table', '  (version 7)',
            f'  (lib (name "{LIBNAME}")(type "KiCad")(uri "${{KIPRJMOD}}/libraries/{LIBNAME}.kicad_sym")(options "")(descr "Project-local symbols"))']
    for lib in sym_libs:
        rows.append(f'  (lib (name "{lib}")(type "KiCad")(uri "${{KICAD10_SYMBOL_DIR}}/{lib}.kicad_sym")(options "")(descr ""))')
    rows.append(")")
    (proj / "sym-lib-table").write_text("\n".join(rows) + "\n")

    rows = ['(fp_lib_table', '  (version 7)',
            f'  (lib (name "{LIBNAME}")(type "KiCad")(uri "${{KIPRJMOD}}/libraries/{LIBNAME}.pretty")(options "")(descr "Project-local footprints"))']
    for lib in fp_libs:
        rows.append(f'  (lib (name "{lib}")(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty")(options "")(descr ""))')
    rows.append(")")
    (proj / "fp-lib-table").write_text("\n".join(rows) + "\n")


if __name__ == "__main__":
    write_symbol_lib()
    write_wsl3637_fp()
    write_vqfn_fp()
    write_tables()
    print("wrote", HERE / f"{LIBNAME}.kicad_sym")
