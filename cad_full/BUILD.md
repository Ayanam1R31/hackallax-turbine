# 3-stage air turbine: build package

Built by `make_full_cad.py` (all sizes in mm). Axis = flow direction. Air goes in at the inlet plate,
through three nozzle-plate + rotor stages, and out of the exhaust plate. The shaft comes out only
at the exhaust end, which is where the pulley goes.

## What it should do (1-D model with the CFD nozzle and blade losses)

| Blade loss (CFD range) | 30 s average | Best 1 s | Max turbine rpm | Max generator rpm | Max / mean current |
|---|---|---|---|---|---|
| ψ 0.60 (pessimistic) | 821 W | 1419 W | 11,300 | 1750 | 11.9 / 8.8 A |
| **ψ 0.72 (blade CFD, this rotor)** | **912 W** | **1561 W** | 11,800 | 1840 | 12.5 / 9.3 A |
| ψ 0.84 (optimistic) | 1005 W | 1703 W | 12,350 | 1920 | 13.1 / 9.8 A |

These assume a Baldor 2 hp generator, a 1:6.4 belt and a **10 Ω load**, with 25 ft of 1/4" hose from a 225 psig tank.

## Two variants

- `print/` contains every part as STEP and STL. Fits have 0.15 mm clearance, and the STLs are already laid flat with the axis vertical.
- `cnc/` contains the housing, nozzle blocks, spacers and shaft at nominal size. Every feature is reachable on a 3-axis mill.
- The rotors are printed in both variants (`print/rotor_disk.*`, 3 off).
- `turbine_assembly.step` is the CNC housing with the rotors, bearings, seals and shaft in place.

> **The printed housing is for fit checks and low-pressure spin tests only (regulated to ≤ 30 psig).**
> In normal running, chamber 1 sits at about 60 psig at the start. If a nozzle ices up, a chamber can
> rise toward the full 225 psig: about 54 kN on an end plate. Printed plates and layer lines will not
> hold that. For the competition run, use the aluminium (CNC) plates, rings and nozzle blocks.

## Parts

| Part | Qty | CNC material | Notes |
|---|---|---|---|
| rotor_disk | 3 | printed | 100 blades, Ø152.4 mean, 8 mm tall, tip shroud, D-bore on the shaft |
| inlet_plate_stage1_nozzles | 1 | 6061, 15 thick | Stage-1 nozzle window, plenum pocket, blind bearing pocket, 3 × 1/8 NPT ports into chamber 1 (relief valve, gauge, spare/plug) |
| plenum_cover | 1 | 6061, 12 thick | 1/4 NPT port for the hose QD; 6 × M5 into the inlet plate; 1 mm rubber or fibre gasket |
| diaphragm_stage2 | 1 | 6061, 12 thick | 2 nozzle windows; lip-seal pocket |
| diaphragm_stage3 | 1 | 6061, 12 thick | 3 nozzle windows; lip-seal pocket |
| exhaust_plate | 1 | 6061, 15 thick | 8 × Ø12 exhaust holes; bearing pocket; shaft exits here |
| casing_ring | 3 | 6061 tube or plate, Ø190/Ø210 × 14.5 | Each end sits 1 mm deep in a plate recess |
| nozzle_block_stage1/2/3 | 1/2/3 | 6061 or brass | Convergent slot, 5 mm tall; throat 2.35 / 2.06 / 2.40 mm wide |
| spacer_0…3 | 1 each | aluminium, or printed | Ø16 sleeves; the lip seals run on spacers 1 and 2 |
| shaft | 1 | Ø12 h6 ground steel | 124.5 long, with a 0.5 mm D-flat over the rotor stack |

**Bought parts**
- 2 × 6001-2RS bearings (12 × 28 × 8).
- 2 × TC 16×24×5 lip seals.
- 8 × M8 threaded rod (about 120 mm) with nuts and washers.
- 6 × M5 × 16 SHCS.
- O-rings, 2.62 mm (3/32") cross-section, about Ø196 ID. Needed at 6 faces, or splice them from cord.
- 1/4 NPT male to industrial QD fitting.
- 1/8 NPT pop-off relief valve set at about 100 psig.
- 1/8 NPT gauge (0–160 psi).
- 1/8 NPT plug.
- Belt set at 1:6.4, for example HTD 5M 25 mm wide: 15T on the turbine (12 mm bore), 96T on the Baldor. Check the belt maker's rating at 12,000 rpm.
- 10 Ω load at ≥ 2 kW peak.

## Nozzle throats (from CFD)
- The throat areas are 1-D effective areas divided by Cd 0.955: stage 1 = 11.77 mm², stage 2 = 20.59 mm², stage 3 = 36.0 mm².
- Each nozzle is 5.0 mm tall.
- **Throat width tolerance ±0.03 mm:** stage 1 is a single nozzle, so its width sets the whole turbine's air flow.
- A wider stage-1 throat passes more air, but the hose then drops more pressure. A narrower one starves the turbine.
- Measure the slot with pin gauges, then compute width × 5.0 to get the area.

## 3-axis CNC notes
- **Plates:** two setups each.
  - Face, profile the OD, and drill the 8 rod holes (Ø8.5).
  - Cut the ring recess (1.0 deep, Ø189.6–Ø210.4) and the O-ring groove (r 98.2–101.8, 2.0 below the recess floor) by circular interpolation.
  - Cut the bearing or seal pocket.
  - Cut the nozzle windows: a through-profile with R2 corners (4 mm end mill), plus a 2 mm-deep step 2 mm larger, on the upstream face.
  - Flip the part for the other face's recess and groove.
- **Inlet plate:**
  - From the outer face: plenum pocket 3 mm deep (R3 corners), then the window step and window from the pocket floor.
  - M5 tap holes Ø4.2 × 10.
  - Three 1/8 NPT taps (drill Ø8.7, 11/32") right through into chamber 1.
- **Nozzle blocks:** two setups.
  1. Profile the outline from the x faces (the 12 mm thickness), including the 2 mm flange and R2 corners.
  2. Lay the block on its side (top face up) and mill the convergent slot 5.0 deep. A Ø1.5 mm carbide end mill does the throat; a larger tool roughs the inlet.
  - Deburr the exit edges lightly. Keep the slot walls smooth, because flow loss happens there.
- **Fits:** machine blocks to a slip fit in the windows and seal them with a thin bead of RTV or retaining compound.
  - The flange carries the pressure load, against the step on the upstream side.
  - The window's flat outer wall closes the top of the slot, so it must sit tight against the block top.
- **Rings:** part off from Ø210 × 5 wall tube, or profile from 15 mm plate (ID and OD by circular interpolation). Face both ends square.

## Printing
- **Rotors:**
  - PETG, which is tougher than PLA in the cold exhaust; PLA also works.
  - Lay flat (the STL is already oriented), 0.12 mm layers, 6 walls, 100% infill, no supports.
  - The blade surfaces lean 30° from the bed at the edges. That's at the overhang limit, so cooling fan on full.
  - An SLA (resin) print, or a CNC'd aluminium rotor, would be cleaner.
  - Each rotor is about 140 g.
- **Balancing:** balance every rotor on the shaft before assembly, statically on knife edges at minimum. 1 g out of balance at 76 mm is about 120 N at 11,000 rpm.
- **Bed size:** the plates are Ø250, which needs a 256 mm bed.

## Assembly order
1. Press bearing 1 into the inlet plate's blind pocket.
2. Slide onto the shaft in this order: spacer_0, rotor 1, spacer_1, rotor 2, spacer_2, rotor 3, spacer_3. Lock the rotors on the D-flat with retaining compound.
3. Fit the lip seals into diaphragms 2 and 3 (upstream side, lip facing upstream). Fit the nozzle blocks from the upstream side of each plate.
4. Stack the parts with an O-ring in each groove: inlet plate, ring, diaphragm 2, ring, diaphragm 3, ring, exhaust plate (with bearing 2). Fit the tie rods and torque them evenly in a star pattern.
5. Turn the shaft by hand: it must spin freely, with no rubbing. Expected axial gaps:
   - Nozzle exit to blade: 1.5 mm.
   - Blade to the next plate: 3 mm.
   - Hub to plate: ≥ 2 mm.
6. Fit the plenum cover with its gasket, the relief valve, the gauge and the plug, then the pulley and belt.

## Safety
- **Never run without the load connected.** With no load the rotor runs away toward 2× speed, and a printed rotor will burst. A cut wire is enough to cause this.
- Spin-test each rotor behind a shield first: on regulated air at 20, 40 and 60 psig, with the load connected, before using the full tank.
- The aluminium rings are the burst containment. Stand to the side of the rotor plane, never in line with it.
- Use dry air. The jets are about −120 °C static, and water in the air will ice the nozzles. The relief valve is there for that case.
