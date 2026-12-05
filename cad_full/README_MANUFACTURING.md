# 3-stage compressed-air impulse turbine: manufacturing README

This folder is a build package for a **3-stage pressure-compounded impulse turbine** (a "Rateau" turbine). It has 3D-printed rotors and is designed for a 30-second compressed-air run.

Read it top to bottom once. If you are a Claude session helping with the build, start at **"Notes for an AI assistant"** at the end.

All sizes are in **millimetres**. The turbine axis is **+x**, which is also the flow direction. Air enters at x ≈ −15 (the inlet plate) and leaves at x ≈ 76 (the exhaust plate).

---

## 1. What it is for

The challenge works like this:
- A 15 gal tank charged to **225 psig** blows down for **30 s**.
- The air goes through **25 ft of 1/4" hose** and a quick-disconnect into this turbine.
- The turbine drives a **Baldor 2 hp DC motor used as a generator** through a belt.
- The score is the electrical power in a resistor, P = V²/R. It is measured two ways: the **30 s average** and the **best 1 s**.

The design was optimised with a 1-D blowdown model and checked with CFD of the nozzles and blades. Expected result:

| | 30 s average | Best 1 s | Turbine max rpm | Generator max rpm |
|---|---|---|---|---|
| Expected (blade loss from CFD) | **912 W** | **1561 W** | 11,800 | 1,840 |
| Pessimistic / optimistic | 821 / 1005 W | 1419 / 1703 W | 11,300 / 12,350 | |

The generator side assumes:
- A **1:6.4 belt** (turbine runs faster than the generator).
- A **10 Ω** load resistor.

## 2. How it works (30-second version)

1. **Hose to plenum.** The hose screws into a small bolted cover (the plenum) on the inlet plate. The hose itself loses a lot of pressure: 225 psig in the tank becomes about 126 psig at the turbine.
2. **Stage 1.**
   - One convergent nozzle slot, angled **18° to the wheel face**, turns that pressure into an air jet of about 300 m/s.
   - The jet hits **rotor 1**: 100 curved impulse blades on a Ø152.4 mean diameter.
   - The blades turn the jet round and it leaves slowly. That change in speed is what pushes the wheel.
3. **Stages 2 and 3.**
   - The air collects in chamber 1 at about 62 psig.
   - From there it passes through **2 nozzles** onto rotor 2 and drops to about 27 psig.
   - Then it passes through **3 nozzles** onto rotor 3 and drops to about 0 psig.
4. **Exhaust.** The air leaves through 8 holes in the exhaust plate. It is very cold.
5. **Output.** All three rotors share one Ø12 shaft. The shaft leaves through the exhaust end, where a 15T pulley drives a 96T pulley on the generator.

**Why three wheels:** one nozzle taking all the pressure would make a jet of about 500 m/s. Using that well needs a blade speed of about 250 m/s, which a printed rotor can't survive. Splitting the pressure into three steps keeps each jet near 300 m/s, which suits a blade speed of about 90 m/s.

The pictures in `views/` show all of this. `7_how_it_works.png` is the one-page explanation.

## 3. The build route we recommend

| Part | Make it from | Why |
|---|---|---|
| 3 rotors | **3D printed** (PETG preferred, PLA OK) | Low inertia, so they spin up fast. Only about 90 m/s blade speed. |
| Plates, casing rings, plenum cover | **Aluminium 6061, 3-axis CNC** (`cnc/`) | Chamber 1 holds about 60 psig in normal running, and up to 225 psig if a nozzle ices. Printed plates won't hold that. |
| Nozzle blocks (6) | **Aluminium or brass, CNC** | The throat width sets the air flow. Tolerance is ±0.03 mm. |
| Shaft | Ø12 h6 ground steel rod | Needs a D-flat and must be cut to length. |
| Spacers | Aluminium or printed | Lightly loaded. |

**Printed housing:** a complete printed housing (`print/`) exists too. Use it **only** for fit checks and spin tests on regulated air at **≤ 30 psig**. Never run it on the full tank.

**Suggested order:**
1. Print one rotor and one complete printed housing.
2. Check the fit, the gaps and how freely the shaft turns.
3. Machine the aluminium housing.
4. Print the 3 competition rotors and balance them.
5. Assemble.
6. Run the staged pressure tests (section 9).

## 4. Files in this package

```
README_MANUFACTURING.md    <- this file
BUILD.md                   <- shorter engineering build notes (same facts, more terse)
turbine_assembly.step      <- full assembly, 26 solids, CNC housing + rotors + shaft + bearings (70 MB, sent zipped)
print/                     <- every part as STEP + STL, 0.15 mm clearance on fits, STLs pre-oriented for printing
                              (rotor_disk.stl is 31 MB and is sent separately; or export it from rotor_disk.step, fine tessellation)
cnc/                       <- housing, nozzle blocks, spacers, shaft at NOMINAL size (no clearance added)
views/                     <- renders: exterior, exploded, cutaways, nozzle close-up, how-it-works sheet
```

### Part list (quantities are per turbine)

| File | Qty | Size (mm) | Material | Key features |
|---|---|---|---|---|
| `rotor_disk` | 3 | Ø162.8 × 8.8 | printed PETG | 100 blades at 30°, 8 tall, Ø152.4 mean, tip shroud, D-bore Ø12. About 140 g each. |
| `inlet_plate_stage1_nozzles` | 1 | Ø250 × 15 | 6061 | Plenum pocket, stage-1 nozzle window, blind bearing pocket (6001), 3 × 1/8 NPT into chamber 1 |
| `plenum_cover` | 1 | 82.8 × 38 × 12 | 6061 | 1/4 NPT for the hose QD, 6 × M5 clearance, gasket face |
| `diaphragm_stage2` | 1 | Ø250 × 12 | 6061 | 2 nozzle windows, lip-seal pocket |
| `diaphragm_stage3` | 1 | Ø250 × 12 | 6061 | 3 nozzle windows, lip-seal pocket |
| `exhaust_plate` | 1 | Ø250 × 15 | 6061 | 8 × Ø12 exhaust holes, through bearing pocket, shaft exit |
| `casing_ring` | 3 | Ø190 / Ø210 × 14.5 | 6061 | Burst containment around each rotor. Ends sit 1 mm into plate recesses. |
| `nozzle_block_stage1` | 1 | 56.8 × 12 × 12 | 6061 or brass | Convergent slot 5.0 deep, throat **2.35** wide |
| `nozzle_block_stage2` | 2 | 55.6 × 12 × 12 | 6061 or brass | Throat **2.06** wide |
| `nozzle_block_stage3` | 3 | 57.0 × 12 × 12 | 6061 or brass | Throat **2.40** wide |
| `spacer_0` … `spacer_3` | 1 each | Ø16 sleeves, 2 / 17.5 / 17.5 / 3.5 long | Al or printed | Spacers 1 and 2 are the lip-seal running surfaces, so make them smooth. |
| `shaft` | 1 | Ø12 × 124.5 | ground steel h6 | 0.5 mm D-flat over the rotor stack |

### Bought parts

| Item | Qty | Notes |
|---|---|---|
| 6001-2RS bearing (12 × 28 × 8) | 2 | |
| TC 16×24×5 lip seal | 2 | Fit the lip facing upstream. |
| M8 threaded rod, about 120 mm, with nuts and washers | 8 | Tie rods on an 8-hole pattern |
| M5 × 16 SHCS | 6 | Plenum cover |
| O-ring, 2.62 mm (3/32") cross-section, about Ø196 ID | 6 | Or splice from cord |
| 1 mm rubber or fibre gasket sheet | | Plenum cover |
| 1/4 NPT male to industrial quick-disconnect | 1 | Must match the challenge hose |
| 1/8 NPT pop-off relief valve, about 100 psig | 1 | **Required.** Protects chamber 1 if a nozzle ices. |
| 1/8 NPT pressure gauge, 0–160 psi | 1 | Reads chamber 1 |
| 1/8 NPT plug | 1 | |
| HTD 5M belt, 25 mm wide, with 15T (12 bore) and 96T pulleys | 1 set | 1:6.4. Check the belt rating at 12,000 rpm. |
| 10 Ω power resistor (bank), ≥ 2 kW peak | 1 | **Must always be connected** (section 10) |

## 5. Dimensions that matter most (do not "tidy" these)

| What | Value | Tolerance | Why it matters |
|---|---|---|---|
| Stage-1 throat width (× 5.0 deep) | 2.35 mm → 11.77 mm² | **±0.03** | One nozzle sets the air flow for the whole turbine. Too wide and the hose loses more pressure; too narrow and the turbine is starved. |
| Stage-2 throats (2 off) | 2.06 mm → 20.59 mm² total | ±0.03 | Sets the chamber-1 pressure |
| Stage-3 throats (3 off) | 2.40 mm → 36.0 mm² total | ±0.03 | Sets the chamber-2 pressure |
| Nozzle slot depth | 5.0 | ±0.03 | The area is width × depth. |
| Nozzle angle | 18° to the wheel plane | ±0.5° | Built into the STEP |
| Nozzle exit to blade leading edge | 1.5 axial | ±0.3 | Set by the spacers and plate thicknesses |
| Blade tip to casing ring | ≥ 1 radial | | Printed rotors grow a little at speed. |
| Rotor axial stack | rotor LEs at x = 1.5 / 26.0 / 50.5 | | Comes from the spacer lengths |

- The throat sizes already include the measured nozzle discharge coefficient (Cd 0.955, from CFD).
- Measure finished slots with pin gauges.

## 6. Printing the rotors

- **Material:** PETG. It is tougher than PLA in the cold exhaust (the jets are about −120 °C static).
- **Settings:**
  - 0.12 mm layers, 6 walls, 100 % infill.
  - **No supports.** The STL is already laid flat.
  - Part cooling fan at 100 %. The blade surfaces lean 30° from the bed near the edges, which is at the overhang limit.
- **Better options if available:** resin (SLA) or MJF nylon give cleaner blades.
- **After printing:**
  - Clean stringing out of the blade passages with a hobby knife. Don't round the blade edges.
  - Check the D-bore on the shaft: it should be a light push fit.
- **Balance every rotor:** statically on knife edges at minimum, and dynamically if you can. 1 g out of balance at 76 mm radius is about 120 N at 11,000 rpm. Add or remove material on the hub face, never on the blades.
- **Make spares:** print at least 4–5. A rotor is a consumable while you're testing.

### Printing the test housing (optional)
- The plates are Ø250, so they need a printer bed of at least 256 mm.
- PETG or PLA, 4 walls, 40 % infill.
- For fit checks and the ≤ 30 psig spin tests only.

## 7. CNC machining (3-axis)

Use the files in `cnc/`. They are at nominal size, so apply your own fits.

- **Plates** (inlet, two diaphragms, exhaust), two setups each:
  1. Face, profile the Ø250 OD, and drill the 8 tie-rod holes (Ø8.5).
  2. Cut the ring recess (1.0 deep, Ø189.6–Ø210.4) and the O-ring groove (r 98.2–101.8, 2.0 below the recess floor). Use circular interpolation for both.
  3. Cut the bearing or seal pocket.
  4. Cut the nozzle windows: a through-profile with R2 corners (4 mm end mill), plus a 2 mm-deep step 2 mm larger on the upstream face.
  5. Flip the part and repeat the recess and groove on the other face.
- **Inlet plate, extra features:**
  - Plenum pocket, 3 deep with R3 corners, on the outer face.
  - Window and step cut from the pocket floor.
  - M5 tapping holes, Ø4.2 × 10.
  - Three 1/8 NPT (drill 11/32") right through into chamber 1.
- **Plenum cover:**
  - 1/4 NPT (drill 7/16").
  - 6 × M5 clearance holes.
  - A flat gasket face.
- **Nozzle blocks:** these are the precision parts.
  1. Profile the outline, including the 2 mm flange, with R2 corners.
  2. Lay the block on its side and mill the convergent slot 5.0 deep. Rough the inlet with a larger tool. Finish the throat with a **Ø1.5 carbide end mill**.
  - Keep the slot walls smooth. Deburr the exit edge lightly, but don't round it.
  - Fit each block in its window with a slip fit and a thin bead of RTV or retaining compound.
  - The flange takes the pressure load against the window step.
  - The flat outer wall of the window closes the top of the slot, so the block must sit tight against it.
- **Casing rings:** part off from Ø210 × 10 wall tube, or profile from 15 mm plate. Face both ends square.
- **Shaft:**
  - Ø12 h6 ground rod, cut to 124.5 mm.
  - Grind or mill a 0.5 mm D-flat over the rotor stack.
  - Bearing seats are as ground.
- **5-axis available?** A separate all-aluminium design exists (blisks with drilled nozzles, about +9 % power). Ask the original designer for the `cad_cnc5` package. It is not covered here.

## 8. Assembly

1. Press bearing 1 into the inlet plate's blind pocket.
2. Slide onto the shaft in this order: spacer_0, rotor 1, spacer_1, rotor 2, spacer_2, rotor 3, spacer_3. Lock the rotors on the D-flat with retaining compound.
3. Fit the lip seals into diaphragms 2 and 3 (upstream side, lip facing upstream).
4. Fit the nozzle blocks into each plate from the upstream side. The slot exits face the rotor.
5. Stack the parts with an O-ring in every groove, in this order: inlet plate, ring, diaphragm 2, ring, diaphragm 3, ring, exhaust plate (with bearing 2).
6. Fit the 8 tie rods and tighten them evenly in a star pattern.
7. **Turn the shaft by hand.** It must spin freely with no rubbing. Check these gaps:
   - Nozzle exit to blade: about 1.5 mm.
   - Blade to the next plate: about 3 mm.
   - Hub to plate: at least 2 mm.
8. Fit the plenum cover and gasket, the QD fitting, the relief valve, the gauge and the plug.
9. Fit the pulley, belt and generator.
10. Wire the 10 Ω load **before** any air goes in.

## 9. Test plan

1. **Hand spin.** Check the run-out and that nothing rubs.
2. **Low-pressure spin.**
   - Use a regulator, with the load connected and a shield in place.
   - Run at 20, then 40, then 60 psig.
   - Watch the chamber-1 gauge, listen for rubbing, and check for vibration.
3. **Short tank bursts.** Partial charge first, then full.
4. **Full 30 s run.** Log the load voltage at ≥ 10 Hz so you can find the best 1 s.
5. **Load tuning.** If you can, try 8, 10 and 12.5 Ω. The model's optimum is about 10 Ω.
6. **Hose length.** A shorter hose is the biggest single gain: 6 ft instead of 25 ft gives about +27–30 %. Use it if the rules allow.

## 10. Safety (read this)

- **Never run without the load connected.**
  - With no load, the rotor runs away toward double speed, and a printed rotor will burst.
  - A broken wire to the resistor counts as no load.
- **Stand clear of the rotor plane.** The aluminium casing rings are the containment, but never stand in line with them.
- **Keep the relief valve fitted.** A nozzle blocked by ice can push a chamber toward full tank pressure. At 225 psig that's about 54 kN on an end plate.
- **Use dry air.** Moisture freezes in the nozzles.
- Wear eye and ear protection during runs.

---

## Notes for an AI assistant (Claude or similar) helping with this build

- **Units and frame:**
  - STEP files are in **mm**. The axis is **+x**, which is also the flow direction.
  - The assembly STEP has 26 solids. Part names match the filenames in `print/` and `cnc/`.
  - The bounding boxes reported by some kernels (OCC) are loose. Measure real geometry rather than trusting the bbox.
- **Treat these as fixed design outputs.** Don't change them without re-running the performance model:
  - Throat widths and depth.
  - Nozzle angle (18°).
  - Blade angle (30°) and count (100).
  - Rotor mean diameter (152.4).
  - Belt ratio (1:6.4) and load (10 Ω).
- **Free to change for manufacturability:**
  - Fillets and corner radii.
  - Plate outer diameter and bolt pattern.
  - Fits and clearances.
  - Ring wall thickness (thicker is safer).
  - Spacer material.
  - Fasteners.
  - The plenum cover's shape. Keep its internal volume and the 1/4 NPT.
- **`print/` vs `cnc/`:** `print/` has 0.15 mm clearance on mating fits. `cnc/` is nominal. Don't machine from the `print/` files.
- **Good first jobs:**
  - CAM for the nozzle blocks (the critical parts).
  - A fixture to hold the blocks on their side.
  - A pin-gauge inspection sheet for the throats.
  - A balancing jig for the rotors.
  - A slicer profile for the rotors.
  - A tooling list for the plates.
  - A cost estimate and bill of materials with supplier links.
- **Ask the user before:**
  - Changing any "fixed" dimension above.
  - Substituting a printed part where aluminium is specified.
  - Removing the relief valve.
- **Background engineering:**
  - The design came from a 1-D blowdown model (tank, hose, plenum, 3 choked stages, rotor inertia, generator) plus CFD.
  - The CFD gave a nozzle Cd of 0.955 and a blade velocity coefficient ψ ≈ 0.72 for this 30° / 100-blade rotor.
  - The original scripts (`system_model.py`, `make_full_cad.py`) can regenerate everything. Ask the original designer if you need a parametric change.
