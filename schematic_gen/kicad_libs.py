#!/usr/bin/env python3
"""KiCad library access helpers for schematic generation."""
from pathlib import Path
import os
import re

SYM_ROOT = Path("/usr/share/kicad/symbols")
FP_ROOT = Path("/usr/share/kicad/footprints")
PROJ = Path(__file__).resolve().parent.parent
LOCAL_LIB = PROJ / "libraries" / "MPPT_local.kicad_sym"
LOCAL_FP = PROJ / "libraries" / "MPPT_local.pretty"


def _balanced(txt, start):
    depth = 0
    j = start
    ins = False
    while j < len(txt):
        c = txt[j]
        if c == '"':
            ins = not ins
        elif not ins:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return txt[start:j + 1]
        j += 1
    raise ValueError("unbalanced s-expression")


def find_symbol_block(txt, name):
    marker = f'\n\t(symbol "{name}"'
    i = txt.find(marker)
    if i < 0:
        if txt.startswith(f'\t(symbol "{name}"'):
            i = -1
        else:
            return None
    start = txt.find("(symbol", i + 1)
    return _balanced(txt, start)


def symbol_file_for(lib):
    p = SYM_ROOT / f"{lib}.kicad_sym"
    if p.is_file():
        return p
    if lib == "MPPT_local" and LOCAL_LIB.is_file():
        return LOCAL_LIB
    raise FileNotFoundError(f"symbol library {lib} not found")


def _raw_block(lib, name):
    txt = symbol_file_for(lib).read_text(errors="replace")
    blk = find_symbol_block(txt, name)
    if blk is None:
        raise KeyError(f"symbol {lib}:{name} not found")
    return txt, blk


def _rename_symbol_block(block, old_name, new_name):
    # rename top-level symbol and all sub-symbol unit names
    block = block.replace(f'(symbol "{old_name}"', f'(symbol "{new_name}"', 1)
    block = re.sub(r'\(symbol "' + re.escape(old_name) + r'_', f'(symbol "{new_name}_', block)
    return block


def _properties(block):
    """Return list of (name, text) raw property blocks."""
    out = []
    pos = 0
    while True:
        i = block.find('\t(property "', pos)
        if i < 0:
            break
        start = i + 1
        sub = _balanced(block, start)
        m = re.match(r'\(property\s+"([^"]+)"', sub)
        out.append((m.group(1), sub))
        pos = start + len(sub)
    return out


def _replace_properties(base_block, child_props):
    """Replace base properties whose names appear in child_props."""
    names = {n for n, _ in child_props}
    out = []
    pos = 0
    found = set()
    while True:
        i = base_block.find('\t(property "', pos)
        if i < 0:
            out.append(base_block[pos:])
            break
        start = i + 1
        sub = _balanced(base_block, start)
        m = re.match(r'\(property\s+"([^"]+)"', sub)
        name = m.group(1)
        out.append(base_block[pos:i + 1])
        if name in names:
            for cn, csub in child_props:
                if cn == name:
                    out.append(csub)
                    found.add(cn)
                    break
        else:
            out.append(sub)
        pos = start + len(sub)
    # any child properties not present in base: insert before the final ')'
    extra = [csub for cn, csub in child_props if cn not in found and cn not in {
        n for n in re.findall(r'\(property\s+"([^"]+)"', base_block)}]
    res = "".join(out)
    if extra:
        k = res.rfind("\n\t\t(embedded_fonts")
        if k < 0:
            k = res.rfind("\n\t)")
        res = res[:k] + "\n" + "\n".join(extra) + res[k:]
    return res


def load_symbol(lib_id):
    """Resolve lib_id ('Lib:Name') to a flattened lib_symbols block + pin info."""
    lib, name = lib_id.split(":", 1)
    txt, blk = _raw_block(lib, name)
    ext = re.search(r'\(extends\s+"([^"]+)"\)', blk)
    if ext:
        parent = ext.group(1)
        _, pblk = _raw_block(lib, parent)
        if re.search(r'\n\t\t\(symbol "', blk):
            raise RuntimeError(f"{lib_id}: child has its own sub-symbols; merge not implemented")
        child_props = _properties(blk)
        flat = pblk
        flat = flat.replace(f'(symbol "{parent}"', f'(symbol "{name}"', 1)
        flat = flat.replace(f'(extends "{parent}")', "", 1)
        flat = re.sub(r'\(symbol "' + re.escape(parent) + r'_', f'(symbol "{name}_', flat)
        flat = _replace_properties(flat, child_props)
    else:
        flat = blk
    flat = flat.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
    # remove any extends left over (derived chain already resolved one level; stock has 1 level)
    pins = parse_pins(flat)
    return flat, pins


def parse_pins(block):
    pins = []
    pos = 0
    while True:
        i = block.find("(pin ", pos)
        if i < 0:
            break
        sub = _balanced(block, i)
        pos = i + len(sub)
        m = re.match(r'\(pin\s+(\w+)\s+(\w+)', sub)
        if not m:
            continue
        at = re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)', sub)
        length = re.search(r'\(length\s+([-\d.]+)\)', sub)
        nm = re.search(r'\(name\s+"([^"]*)"', sub)
        num = re.search(r'\(number\s+"([^"]*)"', sub)
        hidden = "(hide yes)" in sub
        if at and length and nm and num:
            pins.append(dict(type=m.group(1), style=m.group(2), x=float(at.group(1)),
                             y=float(at.group(2)), ang=int(float(at.group(3))),
                             length=float(length.group(1)), name=nm.group(1),
                             number=num.group(1), hidden=hidden))
    # dedupe by (number, x, y)
    seen = set()
    out = []
    for p in pins:
        key = (p["number"], p["x"], p["y"])
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out


def footprint_file(lib_id):
    lib, name = lib_id.split(":", 1)
    if lib == "MPPT_local":
        p = LOCAL_FP / f"{name}.kicad_mod"
    else:
        p = FP_ROOT / f"{lib}.pretty" / f"{name}.kicad_mod"
    if not p.is_file():
        raise FileNotFoundError(f"footprint {lib_id} not found at {p}")
    return p


def footprint_pads(lib_id):
    txt = footprint_file(lib_id).read_text(errors="replace")
    pads = re.findall(r'\(pad\s+"([^"]+)"', txt)
    return sorted(set(pads), key=lambda s: (len(s), s))
