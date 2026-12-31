#!/usr/bin/env python3
"""Compare the exported KiCad netlist against verification/intended_connectivity.json."""
import json
import re
import sys
from pathlib import Path

VER = Path(__file__).resolve().parent.parent / "verification"
NETLIST = VER / ("netlist.net" if len(sys.argv) < 2 else sys.argv[1])
INTENDED = json.loads((VER / "intended_connectivity.json").read_text())

txt = NETLIST.read_text()


def balanced_at(txt, start):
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
    raise ValueError("unbalanced")


def split_blocks(section, marker):
    out = []
    pos = 0
    while True:
        i = section.find(marker, pos)
        if i < 0:
            break
        blk = balanced_at(section, i)
        out.append(blk)
        pos = i + len(blk)
    return out


comp_sec = txt[txt.find("(components"):txt.find("\t(nets\n")]
net_sec = txt[txt.find("\t(nets\n"):]

netlist_comps = {}
for cb in split_blocks(comp_sec, "(comp\n"):
    ref = re.search(r'\(ref\s+"([^"]+)"', cb)
    val = re.search(r'\(value\s+"([^"]*)"', cb)
    fp = re.search(r'\(footprint\s+"([^"]*)"', cb)
    if ref:
        netlist_comps[ref.group(1)] = dict(value=val.group(1) if val else "",
                                           footprint=fp.group(1) if fp else "")

netlist_nets = {}
for nb in split_blocks(net_sec, "(net\n"):
    name = re.search(r'\(name\s+"([^"]*)"', nb)
    nodes = re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', nb)
    if name:
        nm = name.group(1)
        if nm.startswith("/"):
            nm = nm[1:]
        netlist_nets[nm] = sorted(f"{r}.{p}" for r, p in nodes if not r.startswith("#"))

OFF_BOARD = {"F1", "NTC"}  # on_board=no in the schematic: excluded from KiCad board netlist
int_comps = {k: v for k, v in INTENDED["components"].items() if k not in OFF_BOARD}
int_nets = {k: sorted(x for x in v if x.split(".")[0] not in OFF_BOARD)
            for k, v in INTENDED["nets"].items()}
netlist_nets = {k: v for k, v in netlist_nets.items() if not k.startswith("unconnected-")}

errs = []
if set(netlist_comps) != set(int_comps):
    errs.append(f"component mismatch: missing={sorted(set(int_comps)-set(netlist_comps))} "
                f"extra={sorted(set(netlist_comps)-set(int_comps))}")
for ref, c in int_comps.items():
    nc = netlist_comps.get(ref)
    if not nc:
        continue
    if nc["value"] != c["value"]:
        errs.append(f"{ref}: value '{nc['value']}' != '{c['value']}'")
    if nc["footprint"] != c["footprint"]:
        errs.append(f"{ref}: footprint '{nc['footprint']}' != '{c['footprint']}'")

for net, members in int_nets.items():
    if net not in netlist_nets:
        errs.append(f"net {net} missing from netlist")
        continue
    if netlist_nets[net] != members:
        errs.append(f"net {net}: netlist={netlist_nets[net]} intended={members}")
for net in netlist_nets:
    if net not in int_nets:
        errs.append(f"unexpected net in netlist: {net} -> {netlist_nets[net]}")

single = {n: m for n, m in netlist_nets.items() if len(m) == 1}
print(f"netlist components: {len(netlist_comps)}  intended: {len(int_comps)}")
print(f"netlist nets: {len(netlist_nets)}  intended: {len(int_nets)}")
print(f"single-node nets (expected NC pins): {len(single)}")
for n, m in sorted(single.items()):
    print("   ", m[0], "->", n)
print("mismatches:", len(errs))
for e in errs:
    print("ERR", e)
sys.exit(1 if errs else 0)
