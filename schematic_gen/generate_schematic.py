#!/usr/bin/env python3
"""Generate the complete KiCad 10 schematic for the 100 W MPPT controller.

Single flat A0 sheet, four framed logical blocks, explicit net labels on every
connected pin, no-connect flags on every unused pin. Emits:
  ../mppt_100w_controller.kicad_sch
  ../verification/intended_connectivity.json
"""
import json
import math
import sys
import uuid
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, "mppt100w/root-schematic"))
PROJECT = "mppt_100w_controller"

sys.path.insert(0, str(HERE))
import design_data as dd
import kicad_libs as kl


def uid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "mppt100w/" + tag))


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------
CW, RH = 50.8, 40.64          # 40 x 1.27 mm, 32 x 1.27 mm -> all pin tips on the 1.27 mm grid
HEADER = 25.4                  # 20 x 1.27 mm
REGIONS = {
    dd.B1: dict(x0=15.24, y0=15.24, x1=580.39, y1=373.38, cols=11),
    dd.B2: dict(x0=596.9, y0=15.24, x1=1162.05, y1=373.38, cols=11),
    dd.B3: dict(x0=15.24, y0=381.0, x1=580.39, y1=800.0, cols=11),
    dd.B4: dict(x0=596.9, y0=381.0, x1=1162.05, y1=790.0, cols=11),
}
SPANS = {
    "MPPT_local:LM5116": (2, 2),
    "MPPT_local:TPS25983": (2, 2),
    "MPPT_local:WSL3637": (1, 1),
    "MCU_ST_STM32G4:STM32G431CBTx": (2, 3),
    "Regulator_Switching:LM5164DDA": (2, 1),
    "Power_Management:LM74700": (2, 1),
    "Amplifier_Current:INA240A2PW": (2, 1),
}
ROT = {}
for s in ("Device:R", "Device:C", "Device:C_Polarized", "Device:L",
          "Device:FerriteBead", "Device:Fuse", "Device:Thermistor_NTC"):
    ROT[s] = 90


def transform(px, py, rot):
    r = math.radians(rot)
    rx = px * math.cos(r) - py * math.sin(r)
    ry = px * math.sin(r) + py * math.cos(r)
    return rx, ry


def pin_abs(cx, cy, rot, pin):
    rx, ry = transform(pin["x"], pin["y"], rot)
    return round(cx + rx, 4), round(cy - ry, 4)


def pin_label_orientation(pin, rot):
    a = math.radians(pin["ang"])
    ex, ey = -math.cos(a), -math.sin(a)
    r = math.radians(rot)
    rx = ex * math.cos(r) - ey * math.sin(r)
    ry = ex * math.sin(r) + ey * math.cos(r)
    sx, sy = rx, -ry
    if abs(sx) >= abs(sy):
        return (0, "left bottom") if sx > 0 else (180, "right bottom")
    return (90, "left bottom") if sy < 0 else (270, "right bottom")


layout = []       # per-component placement records
block_marks = []  # text / rect records
flags = []        # PWR_FLAG placements

for blk in (dd.B1, dd.B2, dd.B3, dd.B4):
    reg = REGIONS[blk]
    ncols = reg["cols"]
    state = {"col": 0, "row": 0, "shelf": 0}
    groups = [g for g in dd.GROUPS if g["block"] == blk]

    def new_shelf(st):
        st["col"] = 0
        st["row"] += st["shelf"]
        st["shelf"] = 0

    for g in groups:
        # group caption sits above the shelf where the group starts
        group_top_y = reg["y0"] + HEADER + state["row"] * RH
        block_marks.append(("group_title", g["title"], reg["x0"] + 3.0, group_top_y - 2.5))
        for c in g["comps"]:
            sc, sr = SPANS.get(c["sym"], (1, 1))
            if state["col"] + sc > ncols:
                new_shelf(state)
            cx = reg["x0"] + (state["col"] + sc / 2.0) * CW
            layout.append(dict(comp=c, block=blk, col=state["col"], row=state["row"],
                               sc=sc, sr=sr, cx=cx))
            state["col"] += sc
            state["shelf"] = max(state["shelf"], sr)
        new_shelf(state)

    # resolve y using the final shelf height of each item's shelf and check bounds
    # rebuild shelves from the recorded rows: shelf height = max sr for the same (row)
    shelf_height = defaultdict(int)
    for it in layout:
        if it["block"] == blk:
            shelf_height[it["row"]] = max(shelf_height[it["row"]], it["sr"])
    for it in layout:
        if it["block"] == blk:
            sh = shelf_height[it["row"]]
            it["cy"] = round(reg["y0"] + HEADER + (it["row"] + sh / 2.0) * RH, 4)
    top = reg["y0"] + HEADER + max((i["row"] + shelf_height[i["row"]] for i in layout
                                    if i["block"] == blk), default=0) * RH
    print(f"block {blk}: bottom y = {top:.1f} (region bottom {reg['y1']})")
    if top > reg["y1"] - 6:
        raise SystemExit(f"block {blk} does not fit: {top} > {reg['y1']}")


# --------------------------------------------------------------------------
# Auto PWR_FLAG nets: any net with a power_in pin and no power_out pin
# --------------------------------------------------------------------------
net_pins = defaultdict(list)   # net -> list of (ref, pin_number, pin_type)
sym_cache = {}
for it in layout:
    c = it["comp"]
    if c["sym"] not in sym_cache:
        sym_cache[c["sym"]] = kl.load_symbol(c["sym"])
    blk, pins = sym_cache[c["sym"]]
    pbn = {p["number"]: p for p in pins}
    it["pins"] = pins
    it["pbn"] = pbn
    it["cpins"] = {str(k): v for k, v in c["pins"].items()}
    for num, net in it["cpins"].items():
        if net is not None:
            net_pins[net].append((c["ref"], str(num), pbn[str(num)]["type"]))

flag_nets = []
for net, members in sorted(net_pins.items()):
    types = {t for _, _, t in members}
    if "power_in" in types and "power_out" not in types:
        flag_nets.append(net)

print("PWR_FLAG nets:", flag_nets)

# place flags in the power-stage block after the last shelf
reg = REGIONS[dd.B1]
max_row = max(it["row"] for it in layout if it["block"] == dd.B1)
sh = defaultdict(int)
for it in layout:
    if it["block"] == dd.B1:
        sh[it["row"]] = max(sh[it["row"]], it["sr"])
flag_row = max_row + sh[max_row]
flag_top_y = reg["y0"] + HEADER + flag_row * RH
block_marks.append(("group_title", "ERC power-source flags (PWR_FLAG)", reg["x0"] + 3.0, flag_top_y - 2.5))
for i, net in enumerate(flag_nets):
    fx = reg["x0"] + 25.4 + i * CW
    fy = flag_top_y + 20.32
    flags.append(dict(ref=f"#FLG{i+1:02d}", net=net, x=fx, y=fy))
assert flag_top_y + RH <= reg["y1"], "power flags do not fit in block 1"


# --------------------------------------------------------------------------
# Emit schematic
# --------------------------------------------------------------------------
FONT = '(effects (font (size 1.27 1.27)))'


def label_sexp(net, x, y, ang, justify, tag):
    return (
        f'\t(label "{net}"\n'
        f"\t\t(at {x} {y} {ang})\n"
        f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {justify})\n\t\t)\n"
        f'\t\t(uuid "{uid("label-" + tag)}")\n'
        "\t)"
    )


def no_connect_sexp(x, y, tag):
    return f'\t(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{uid("nc-" + tag)}")\n\t)'


def pin_sexp_instance(num, tag):
    return f'\t\t(pin "{num}"\n\t\t\t(uuid "{uid("pin-" + tag)}")\n\t\t)'


def prop_sexp(name, value, x, y, hide=False, size=1.27, angle=0, justify=None):
    h = "\n\t\t\t(hide yes)" if hide else ""
    j = f"\n\t\t\t\t(justify {justify})" if justify else ""
    return (
        f'\t\t(property "{name}" "{value}"\n'
        f"\t\t\t(at {x} {y} {angle})\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no){h}\n"
        f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size {size} {size})\n\t\t\t\t){j}\n\t\t\t)\n\t\t)"
    )


def symbol_instance_sexp(lib_id, ref, value, fp, x, y, rot, pin_numbers, tag,
                         in_bom=True, on_board=True, dnp=False, ref_xy=None, val_xy=None,
                         justify=None):
    rxy = ref_xy or (x, y - 5.0)
    vxy = val_xy or (x, y + 5.0)
    out = ["\t(symbol"]
    out.append(f'\t\t(lib_id "{lib_id}")\n\t\t(at {x} {y} {rot})')
    out.append("\t\t(unit 1)\n\t\t(body_style 1)\n\t\t(exclude_from_sim no)")
    out.append(f"\t\t(in_bom {'yes' if in_bom else 'no'})\n\t\t(on_board {'yes' if on_board else 'no'})")
    out.append(f"\t\t(in_pos_files yes)\n\t\t(dnp {'yes' if dnp else 'no'})")
    out.append(f'\t\t(uuid "{uid("sym-" + tag)}")')
    pangle = 90 if rot == 90 else 0   # keeps ref/value text horizontal on rotated symbols
    out.append(prop_sexp("Reference", ref, rxy[0], rxy[1], angle=pangle, justify=justify))
    out.append(prop_sexp("Value", value, vxy[0], vxy[1], angle=pangle, justify=justify))
    out.append(prop_sexp("Footprint", fp, x, y, hide=True, size=1.0, angle=pangle))
    out.append(prop_sexp("Datasheet", "", x, y, hide=True, size=1.0, angle=pangle))
    out.append(prop_sexp("Description", "", x, y, hide=True, size=1.0, angle=pangle))
    for n in pin_numbers:
        out.append(pin_sexp_instance(n, tag + "-" + n))
    out.append(
        "\t\t(instances\n"
        f'\t\t\t(project "{PROJECT}"\n'
        f'\t\t\t\t(path "/{ROOT_UUID}"\n'
        f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)'
    )
    out.append("\t)")
    return "\n".join(out)


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


# lib_symbols section
used_libs = []
for it in layout:
    sid = it["comp"]["sym"]
    if sid not in used_libs:
        used_libs.append(sid)
used_libs.append("power:PWR_FLAG")

lib_defs = []
for sid in used_libs:
    blk, pins = kl.load_symbol(sid)
    indented = "\n".join("\t\t" + ln for ln in blk.splitlines())
    lib_defs.append(indented)

body = []
# graphics: block frames + titles
for blk in (dd.B1, dd.B2, dd.B3, dd.B4):
    r = REGIONS[blk]
    body.append(
        "\t(rectangle\n"
        f"\t\t(start {r['x0']} {r['y0']})\n\t\t(end {r['x1']} {r['y1']})\n"
        "\t\t(stroke\n\t\t\t(width 0.6)\n\t\t\t(type solid)\n\t\t\t(color 70 70 70 1)\n\t\t)\n"
        "\t\t(fill\n\t\t\t(type none)\n\t\t)\n"
        f'\t\t(uuid "{uid("rect-" + blk)}")\n\t)'
    )
    body.append(
        f'\t(text "{esc(dd.BLOCKS[blk]["title"])}"\n\t\t(exclude_from_sim no)\n'
        f"\t\t(at {r['x0'] + 4.0} {r['y0'] + 11.0} 0)\n"
        "\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 3.0 3.0)\n\t\t\t\t(thickness 0.5)\n\t\t\t\t(bold yes)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n"
        f'\t\t(uuid "{uid("text-title-" + blk)}")\n\t)'
    )
    body.append(
        f'\t(text "{esc(dd.BLOCKS[blk]["subtitle"])}"\n\t\t(exclude_from_sim no)\n'
        f"\t\t(at {r['x0'] + 4.0} {r['y0'] + 17.5} 0)\n"
        "\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.6 1.6)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n"
        f'\t\t(uuid "{uid("text-sub-" + blk)}")\n\t)'
    )
for kind, txt, x, y in block_marks:
    body.append(
        f'\t(text "{esc(txt)}"\n\t\t(exclude_from_sim no)\n'
        f"\t\t(at {x} {y} 0)\n"
        "\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.9 1.9)\n\t\t\t\t(bold yes)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n"
        f'\t\t(uuid "{uid("grouptitle-" + txt[:40])}")\n\t)'
    )

# labels, no-connects and symbol instances
intended = {"components": {}, "nets": {}}
for it in layout:
    c = it["comp"]
    cx, cy, rot = it["cx"], it["cy"], ROT.get(c["sym"], 0)
    it["rot"] = rot
    tag = c["ref"]
    sc, sr = it["sc"], it["sr"]
    big = (sc, sr) != (1, 1)
    vertical_label = any(pin_label_orientation(p, rot)[0] in (90, 270) for p in it["pins"])
    justify = None
    if big or vertical_label:
        # label block at the top-left corner of the placement cell: clear of body/pin names
        cell_left = cx - sc * CW / 2.0
        cell_top = cy - sr * RH / 2.0
        ref_xy = (round(cell_left + 2.54, 2), round(cell_top + 4.445, 2))
        val_xy = (round(cell_left + 2.54, 2), round(cell_top + 8.89, 2))
        justify = "left"
    else:
        ref_xy = (cx, cy - 5.0)
        val_xy = (cx, cy + 5.0)
    inst = symbol_instance_sexp(c["sym"], c["ref"], c["value"], c["fp"], cx, cy, rot,
                                [p["number"] for p in it["pins"]], tag,
                                in_bom=c["in_bom"], on_board=c["on_board"], dnp=c["dnp"],
                                ref_xy=ref_xy, val_xy=val_xy, justify=justify)
    body.append(inst)

    # one label/NC per unique pin tip position (hidden stacked pins share a tip)
    seen_pos = {}
    for p in it["pins"]:
        num = p["number"]
        net = it["cpins"].get(num, "__MISSING__")
        ax, ay = pin_abs(cx, cy, rot, p)
        key = (round(ax, 2), round(ay, 2))
        if key in seen_pos:
            continue
        seen_pos[key] = num
        if net == "__MISSING__":
            raise SystemExit(f"{c['ref']} pin {num} not assigned")
        if net is None:
            body.append(no_connect_sexp(ax, ay, f"{tag}-{num}"))
        else:
            ang, just = pin_label_orientation(p, rot)
            body.append(label_sexp(net, ax, ay, ang, just, f"{tag}-{num}"))
        intended["components"].setdefault(c["ref"], {"symbol": c["sym"], "footprint": c["fp"],
                                                     "value": c["value"], "pins": {}})
        intended["components"][c["ref"]]["pins"][num] = net

# PWR_FLAG instances
for f in flags:
    ref = f["ref"]
    body.append(symbol_instance_sexp("power:PWR_FLAG", ref, "PWR_FLAG", "", f["x"], f["y"], 0,
                                     ["1"], ref + "-pwr", in_bom=False, on_board=False,
                                     ref_xy=(f["x"], f["y"] - 3.5), val_xy=(f["x"], f["y"] + 3.5)))
    body.append(label_sexp(f["net"], f["x"], f["y"], 0, "left bottom", ref + "-pin1"))

for net, members in sorted(net_pins.items()):
    intended["nets"][net] = sorted([f"{r}.{p}" for r, p, _ in members])

doc = []
doc.append("(kicad_sch")
doc.append("\t(version 20260101)")
doc.append('\t(generator "eeschema")')
doc.append('\t(generator_version "10.0")')
doc.append(f'\t(uuid "{ROOT_UUID}")')
doc.append('\t(paper "A0")')
doc.append("\t(title_block")
doc.append('\t\t(title "100 W MPPT Solar Charge Controller")')
doc.append('\t\t(date "2026-12-22")')
doc.append('\t\t(rev "Phase 5")')
doc.append('\t\t(company "BoltzPCB")')
doc.append('\t\t(comment 1 "LM5116 synchronous buck, 18-30 V in, 12 V / 14.4 V out, 8 A")')
doc.append('\t\t(comment 2 "Flat sheet, 4 blocks, explicit net labels on every pin")')
doc.append("\t)")
doc.append("\t(lib_symbols")
doc.extend(lib_defs)
doc.append("\t)")
doc.extend(body)
doc.append("\t(sheet_instances")
doc.append('\t\t(path "/"')
doc.append('\t\t\t(page "1")')
doc.append("\t\t)")
doc.append("\t)")
doc.append("\t(embedded_fonts no)")
doc.append(")")
out_path = PROJ / f"{PROJECT}.kicad_sch"
out_path.write_text("\n".join(doc) + "\n")

ver = PROJ / "verification"
ver.mkdir(exist_ok=True)
(ver / "intended_connectivity.json").write_text(json.dumps(intended, indent=1, sort_keys=True))
print("wrote", out_path, len("\n".join(doc)), "bytes")
print("components:", len(intended["components"]), "nets:", len(intended["nets"]))
