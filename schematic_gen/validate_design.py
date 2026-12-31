#!/usr/bin/env python3
"""Validate design_data.py against symbol libraries and footprints."""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design_data as dd
import kicad_libs as kl

errors = []
warnings = []
refs = {}
nets = defaultdict(list)

for c in dd.ALL_COMPONENTS:
    ref = c["ref"]
    if ref in refs:
        errors.append(f"duplicate ref {ref}")
    refs[ref] = c
    try:
        blk, pins = kl.load_symbol(c["sym"])
    except Exception as e:
        errors.append(f"{ref}: symbol load {c['sym']}: {e}")
        continue
    by_num = {p["number"]: p for p in pins}
    for num, net in c["pins"].items():
        num = str(num)
        if num not in by_num:
            errors.append(f"{ref}: pin {num} not in symbol {c['sym']} (pins={sorted(by_num)})")
        if net is not None:
            nets[net].append((ref, num))
    missing = [n for n in by_num if n not in {str(k) for k in c["pins"]}]
    if missing:
        errors.append(f"{ref}: symbol pins not assigned: {missing}")
    if c["fp"]:
        try:
            pads = set(kl.footprint_pads(c["fp"]))
        except Exception as e:
            errors.append(f"{ref}: {e}")
            pads = None
        if pads is not None:
            unpadded = [n for n in by_num if n not in pads]
            if unpadded:
                warnings.append(f"{ref}: symbol pins {unpadded} have no pad in {c['fp']} (pads={sorted(pads)})")
            extra_pads = sorted(pads - set(by_num))
            if extra_pads:
                warnings.append(f"{ref}: footprint pads without symbol pin: {extra_pads}")
    else:
        if c["on_board"]:
            warnings.append(f"{ref}: on_board=yes but no footprint")

for net, members in sorted(nets.items()):
    if len(members) < 2:
        errors.append(f"net {net} has <2 pins: {members}")

print(f"components: {len(dd.ALL_COMPONENTS)}")
print(f"unique refs: {len(refs)}")
print(f"nets: {len(nets)}")
print(f"pins connected: {sum(len(v) for v in nets.values())}")
print(f"NC pins: {sum(1 for c in dd.ALL_COMPONENTS for v in c['pins'].values() if v is None)}")
print("--- errors", len(errors))
for e in errors:
    print("ERR", e)
print("--- warnings", len(warnings))
for w in warnings:
    print("WARN", w)
