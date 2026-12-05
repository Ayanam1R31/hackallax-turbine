# 3-stage turbine: 5-axis CNC version (all aluminium)

Built by `make_cnc5_cad.py results_pelton_alu.json rateau3_alu2700_p72 cad_cnc5`. All sizes are in mm and the axis is +x.
The axial layout, bearings, seals, spacers and shaft are the same as in `../cad_full`. What changes:
- one-piece aluminium **blisk** rotors (no printed parts);
- **drilled nozzles** integral to the plates (no insert blocks);
- a smaller, faster wheel.

## Expected performance (1-D model, blade loss from CFD ψ 0.72; bracket ψ 0.60–0.84)

| | 30 s average | Best 1 s | Turbine rpm | Generator rpm | Current max/mean |
|---|---|---|---|---|---|
| ψ 0.72 | **994 W** | **1581 W** | 19,560 | 2700 | 8.4 / 6.5 A |
| range | 906–1082 W | 1452–1708 W | 18,700–20,300 | | |

- Settings: Baldor 2 hp, **belt 1:7.3**, **load 22.5 Ω**.
- Compared with the printed-rotor build (912 W / 1561 W): about +9% on the average, and no plastic parts at speed.

## Parts

| Part | Qty | Material | Notes |
|---|---|---|---|
| rotor_blisk | 3 | 7075-T6 or 6061-T6 | Ø112.2 mean, 74 blades, 8 tall, 30° CFD blade section, 0.4 edges; 140 g each |
| inlet_plate_stage1_nozzles | 1 | 6061, 15 | 1 nozzle, throat Ø3.62. Plenum pocket 3 deep on the outer face. Blind 6001 pocket. 3 × 1/8 NPT into chamber 1 |
| plenum_cover | 1 | 6061, 12 | 1/4 NPT for the hose QD; 6 × M5; gasket |
| diaphragm_stage2 | 1 | 6061, 12 | 2 nozzles, throat Ø3.42, 30° apart; lip-seal pocket |
| diaphragm_stage3 | 1 | 6061, 12 | 4 nozzles, throat Ø3.24, 30° apart; lip-seal pocket |
| exhaust_plate | 1 | 6061, 15 | 8 exhaust holes; 6001 pocket; shaft exit |
| casing_ring | 3 | 6061 | Ø142 / Ø158 × 14.5 |
| spacer_0…3, shaft | | | As in `cad_full` |

- Bought parts are as in `cad_full/BUILD.md`, with three changes:
  - O-rings about Ø147 ID, 2.62 mm cross-section.
  - Belt about 1:7.3, for example HTD 5M 15T / 110T. Check the belt rating at 19,500 rpm.
  - Bearings 6001-2Z (shields, not rubber seals) with high-speed grease, or hybrid ceramic. **19,500 rpm is at the limit of a sealed 6001.**

## Machining

**Blisks** (5-axis, or 4-axis with a rotary table):
- The blades are straight radial extrusions of the 2D blade section. Every passage can be cut with the tool axis along the radius (flank or swarf milling), indexed 360/74.
- Narrowest gap between blades: 1.64 mm at the root, 1.98 mm at mid-height and 2.32 mm at the tip.
  - Use a **Ø1.5 mm** carbide end mill (or a tapered ball mill) with about 9 mm reach.
  - Rough with a Ø1.0 and finish with the Ø1.5. Light radial steps, high rpm, plenty of coolant or air blast.
- Turn the rim, web, hub and D-bore first on a lathe, or by 5-axis circular interpolation. Then cut the blades, and leave the bore for last if possible.
- Edges are 0.4 mm. Deburr lightly and keep the blade surfaces smooth.
- **Balance each blisk** (dynamic if possible) on the shaft. At 19,500 rpm, 0.1 g at 56 mm gives about 23 N of out-of-balance force.

**Nozzle holes:** 5-axis, tool tilted 72° from the plate normal, i.e. the hole runs 18° to the face and points in the direction the blades move.
1. Approach bore: Ø = 1.8 × throat (Ø6.5 / 6.2 / 5.8), drilled from the upstream face. Spot first with an end mill normal to the hole axis, because the entry is very oblique.
2. 60° cone (a 60° countersink or spot drill on the same axis).
3. Throat: drill and ream to Ø3.62 / 3.42 / 3.24 (**±0.02**). The throat land is about 10 mm long and exits obliquely on the downstream face, centred on the blade radius.
4. Deburr the exit edge lightly; don't round it.
- The holes in stage 3 and stage 2 sit 30° apart, so their approach bores don't merge.
- The stage-1 hole sets the air flow for the whole turbine. Check it with a pin gauge.

**Plates:**
- Faces, ring recess (1.0 deep, Ø141.6–158.4), O-ring groove (r 73.5–76.5, 2.0 below the recess floor), bearing and seal pockets, rod holes (8 × Ø8.5 on r 89, rotated 22.5°), ports.
- All 3-axis work, two setups per plate.

## Safety
- **Never run without the load.** Free-running, the rotor heads past 30,000 rpm, which is beyond the bearings.
- An aluminium blisk at 120 m/s tip speed has a large margin on strength. Still, stand clear of the rotor plane, spin up on regulated air first, and keep the relief valve on chamber 1.
- Dry air. The jets are very cold.
