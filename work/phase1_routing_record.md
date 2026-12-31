# Phase 1 routing record — dangling-via / GND-gap fix

Date: 2026-12-25. Board: mppt_100w_controller.kicad_pcb (project root).
Scope (user): fix the 4 dangling vias + 7 /GND unconnected items ONLY.
No other nets or silkscreen touched. Pre-apply backup:
work/phase1_backup_preapply_222210.kicad_pcb

## Removed (11 items; /GND + /EF_ITIMER only)

Vias (4): (163.8,85.6) /GND; (129.2,101.4) /GND; (164.0,89.6) /GND;
(174.04,140.64) /EF_ITIMER — the 4 user-listed dangling vias.
Tracks (7): tails/feed chains of the deleted vias —
(163.45,85.25)-(163.8,85.6); (163.9,89.5)-(164.0,89.6);
(162.45,89.5)-(163.9,89.5) [CIN_C3.2 feed, re-fed by stub s7];
(129.1272,100.2128)-(129.1272,101.3272); (129.1272,101.3272)-(129.2,101.4);
(174.2,139.82)-(174.2,140.62); (174.2,140.62)-(174.04,140.64).
EF side: (174.2,139.82) stays connected via U3.7 track (verified pre-apply).

## Added (41 items: 34 tracks + 7 vias, all /GND)

| stub | from -> to | notes |
|------|------------|-------|
| s1 | C_IPV1.2 (129.1272,105.2328) -> (129.2,102.8) | user gap 1 |
| s2 | C_IN1.2 (129.1272,100.2128) -> (129.2,102.8) | user gap 2; RE-ANCHORED: original endpoint (129.1272,101.3272) was part of the deleted dangling-via chain |
| s3 | (142.3128,125.3128) -> via (142.6,117.8) | user gap 3; B.Cu detour (F.Cu corridor sealed by original copper) |
| s4 | via (145.4,111.4) -> R_BAT2.2 (141.2072,117.7828) | user gap 4; B.Cu detour + clearance detour via (141.45,116.9) to keep 0.237 mm from /DAC_FB via (142.15,117.05) |
| s5 | via (146.8,133.0) -> via (148.36,134.4) | user gap 5; F.Cu stub + via + B.Cu hop. Lands on existing /GND via (148.36,134.4), which the existing track ties to U11.47 (148.36,136.05). Direct pad landing impossible: F.Cu pocket sealed by original copper (verified by per-layer flood fill); goal pinned to B.Cu layer |
| s6 | (163.45,85.25) -> (165.35,87.75) | user gap 6 |
| s7 | (165.35,87.75) -> CIN_C3.2 (162.45,89.5) | user gap 7; re-feeds CIN_C3.2 after feed deletion |

User's 7-gap list mapped to DRC ground truth: gaps 1-4 = the 4 /GND
unconnected items; gap 5 = zone fill-island item (zone<->zone, resolved by
stub + re-pour); gaps 6-7 = orphan-chain nodes (resolved by deletion + s6/s7).
Final DRC: 0 /GND unconnected items regardless of mapping.

## Pour, DRC, save

- Single zone: B.Cu /GND plane (97,58.6)-(217,148.6). Refilled via
  `kicad-cli pcb drc --severity-all --refill-zones --save-board` (python
  ZONE_FILLER.Fill segfaults headless — do not use).
- Board saved with refilled fill (filled_polygon blocks present).

## DRC evidence

- Baseline (original board): /home/testuser/.agent_eda/cache/scratch/drc_baseline.json
  — 213 violations / 56 unconnected; via_dangling 4; /GND unconnected 7.
- Control (original, --severity-all): drc_orig_sev.json — 0 clearance (board
  passes its own rules; Default 0.15 mm; /GND not in Power_8A class).
- FINAL (saved board): drc_final.json — 209 violations / 49 unconnected:
  - via_dangling: 0 (was 4)  [user stop condition 1: MET]
  - /GND unconnected: 0 (was 7)  [user stop condition 2: MET]
  - clearance: 0; lib_footprint_issues: 0
  - track_dangling 39, silk_overlap 89, silk_over_copper 77, silk_edge 4 —
    all identical to baseline (pre-existing, out of scope, untouched)
  - 49 unconnected = baseline 56 minus the 7 /GND items; per-net comparison
    shows ZERO changes on any other net.

## Tooling notes

- Test-first pipeline: work/phase1_test.kicad_pcb (same edits, DRC-verified
  before touching the real board). Test project file must match the real
  .kicad_pro (clearance 0.15 mm) or DRC reports phantom violations.
- Routing: work/grid_router3.py (numpy+shapely, rvenv python3.12); items in
  work/p1_stubs_all.json; apply via work/apply_items.py; deletions via
  work/delete_items.py + work/p1_del_list.json.
- Pitfalls recorded in pcb-workflow skill
  (references/incremental-routing-pitfalls.md).

## Status

Phase 1 complete. Board saved. Remaining known items are pre-existing and out
of scope (other-net unconnected 49, track_dangling 39, silkscreen 170).