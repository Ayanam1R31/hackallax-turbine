# cad_v2_assembly: full turbine assembly + drive, stand, guards, exploded view

This builds on `cad_full/` (the 3-stage pressure-compounded turbine). It adds what the turbine needs to run on Parallax's dyno, plus a SolidWorks assembly and an exploded view so you can see how every part fits.

## Open these first
| File | What it is |
|---|---|
| `step/TRB_3stage_turbine_ASM_v2.step` | **Collapsed assembly**, 59 components (any CAD tool) |
| `step/TRB_3stage_turbine_EXPLODED.step` | Same parts, **1" (25.4 mm) apart along the axis in assembly order**. Shaft + tie rods pulled out upstream, base plate dropped 2". |
| `solidworks/TRB_3stage_turbine_ASM_v2.SLDASM` | SolidWorks version (colour-coded), plus `..._EXPLODED.SLDASM` and v1 `TRB_3stage_turbine_ASM.SLDASM` (turbine only, 26 parts) |
| `solidworks/*.png` | Isometric renders |

**Frame** (same as `cad_full`): mm; **+x = flow / shaft axis**; +y up; generator axis at **(y 0, z +250)**.

## What's new vs `cad_full`
| Part (`step/new_parts/`) | Notes |
|---|---|
| `TRB_pulley_96T_HTD5M_spline_socket` | 96T HTD 5M (PD 152.79), carrying the **official female spline socket** from the Challenge Specs: Ø32.5 major / Ø28.5 minor, 6 × 7.5 mm slots, 32 deep, 0.25 mm per face on Parallax's hub. On a Ø56 boss, socket mouth at x = 122. 6 lightening holes. SLS nylon is plenty (~8.5 N·m at the dyno). |
| `TRB_pulley_15T_HTD5M` | Turbine-side pulley, Ø12 bore, PD 23.87 → **1:6.4** |
| `TRB_belt_HTD5M_25w_REF` | Visual belt, plane x 86.5–111.5 |
| `TRB_belt_guard` | 2 mm wall, 8 mm off the belt, plus an outer cover with a Ø64 hole for the dyno hub |
| `TRB_exhaust_deflector` | 4 mm plenum over the 8 exhaust holes. Exhaust leaves through a 120° rim window facing **−z, away from the belt** (the exhaust is very cold and would frost the belt). 2 ears on the upper tie rods. |
| `TRB_foot_inlet`, `TRB_foot_exhaust` | L-feet on the two lower tie rods, with gussets |
| `TRB_base_plate` | 12 mm, M6 tapped holes for the feet, 4 bench slots 40 long **along z = the belt-tension direction** |
| `TRB_tie_rod_M8x125` (×6), `TRB_tie_rod_M8x116` (×2), `TRB_nut_M8` (×16) | See the clash note below |
| `REF_parallax_spline_hub` | Reference only (Parallax supplies it) |

**Layout:** 250 mm centre distance. The 15T gets ~150° of wrap, so ≥ 6 teeth in mesh. At 200 mm it would only be ~5.9.

**Interference check** (`source/interf.py`, output in `logs/`):
- It caught a real clash. The two tie rods beside the belt path (y ±44, z +106.2) ran through the belt plane, so they're now **116 mm long, ending at x = 85**, 1.5 mm clear of the belt.
- The only overlap left is the simplified belt teeth against the 96T, which is cosmetic.

**Simplifications:**
- HTD teeth are approximate grooves; use the real profile for manufacture.
- No spline fillets.
- O-rings, set screws, the motor, the QD and the relief valve aren't modeled.
- Every part is fixed in place (no mates).

**Turbine core (unchanged from `cad_full`):**
- Ø12 h6 shaft, 124.5 long
- 2 × 6001 bearings
- 3 printed rotors (100 blades at 30°, Ø152.4 mean)
- Throats 2.35 / 2.06 / 2.40 × 5.0 deep, nozzles at 18°

## Design notes / known risks (hand calcs, not CFD)
- **Lip seals:** ~9.9 m/s surface speed, running dry, with 1.9–2.4 bar across them. TC lip seals are rated ~0.3–0.5 bar, so expect drag or lip flip. A labyrinth or abradable bushing in the same Ø24 × 5 pocket would only leak past one stage (~2–3% power).
- **Relief valve:** only chamber 1 has one. If a stage-2/3 nozzle ices, chamber 2 has no relief.
- **Runaway:** a belt break = no load = runaway. Printed-rotor hoop stress is ~14 MPa at 12k rpm and ~56 MPa at 2× speed. Keep the guard on.
- **Bearings:** 6001-2RS are speed-limited around 14–17k rpm; 2Z is better. Bearing 2 sits in the cold exhaust.
- **Load bank:** each resistor is rated 1 kW, but the peak is ~1.56 kW. Use (10+10) ‖ (10+10) = 10 Ω, rated 4 kW.
- **Supply:** the spec gives no charge pressure or hose length, so it's worth making a stage-1 nozzle block set (~2.20 / 2.35 / 2.55).

## Regenerate
1. `pip install cadquery` (2.8, Python 3.12).
2. `cd source`, then `python newparts.py`. It writes the new-part STEPs into `source/newparts/` plus `manifest.tsv`: every component with its collapsed and exploded translation, in mm.
3. `python interf.py` checks interferences.
4. SolidWorks (Windows):
   - Compile `SwBuild2.cs` with .NET 4 `csc.exe` against `SolidWorks.Interop.sldworks.dll` + `swconst.dll` (`-platform:x64`).
   - Run `SwBuild2.exe <stepDir> <solidworksDir> manifest.tsv`. It starts its own SolidWorks instance.
   - `SwExport.cs` exports any assembly to STEP.
   - `SwTurbine.cs` + `map.txt` show how the 26 solids in `cad_full/turbine_assembly.step` were named.
