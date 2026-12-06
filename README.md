# Hackallax compressed-air turbine

A turbine for the Hackallax challenge:
- One 15 gal tank charged to 225 psig blows down for 30 s through a 25 ft, 1/4" hose.
- The turbine drives a DC motor used as a generator.
- The score is the load power P = V²/R, both the 30 s average and the best 1 s.

The design is a **3-stage pressure-compounded impulse turbine** (Rateau). It has 3D-printed rotors on one shaft and a 1:6.4 belt to a Baldor 2 hp DC motor feeding a 10 Ω load.

| Build | 30 s average | Best 1 s | Max rpm | Folder |
|---|---|---|---|---|
| Printed rotors (main design) | 912 W | 1561 W | 11,800 | `cad_full/` |
| 5-axis aluminium blisks | 994 W | 1581 W | 19,600 | `cad_cnc5/` |
| Pelton (alternative) | 584 W printed / 831 W aluminium | | | `cad_pelton/` |

All figures come from the 1-D model, using nozzle and blade losses from CFD. They assume a 225 psig tank with no regulator.

## Event supply: 200 psig tank regulated to 120 psig
At the event the tank is charged to about 200 psig and **regulated down to 120 psig** before the 25 ft, 1/4" hose. That caps the plenum at about 65 psig (127 psig without the regulator), and the flow is 14.5 → 12 g/s. Expect about **35% less average power and about half the best 1 s**. Figures are for the built 3-stage turbine, aluminium pulleys included (`event_supply.py` → `event_supply.json`):

| Belt | Load | 30 s average | Best 1 s | Max turbine rpm | Blade speed | Peak volts |
|---|---|---|---|---|---|---|
| 1:6.4 (15T/96T, as built) | **10 Ω** | **585 W** | **675 W** | 7,700 | 62 m/s | 82 V |
| 1:6.4 | 20 Ω (2 × 10 Ω in series) | 642 W | 751 W | 11,200 | 90 m/s | 123 V |
| **1:8 (15T/120T)** | **10 Ω** | **646 W** | **749 W** | 10,200 | 81 m/s | 87 V |
| 1:6.4 | 33 Ω | 589 W | 696 W | 13,800 | **110 m/s: over the rotor limit** | 152 V |
| 1:4.8 | 33 Ω | 619 W | 731 W | 10,600 | 85 m/s | 155 V |

- **If the load must be 10 Ω**, a 120T generator pulley (1:8) recovers about 11%. At 1:6.4 and 10 Ω the turbine is over-braked and only reaches 7,700 rpm.
- **Nozzle throats: keep them.** The hose limits the flow. Throats ×0.8 / ×1.25 / ×2 give 641 / 629 / 495 W (best belt and load each) against 653 W for the current size.
- **Pulley material doesn't matter:** aluminium against PLA-CF changes the average by about 2 W. Keep aluminium for the tooth strength of the 15T and for the spline socket.
- **With only 2 rotors fitted**, expect about 70% of these numbers.
- **The hose loss is not calibrated.** It assumes 25 ft of 6.35 mm hose plus fittings worth 6 velocity heads, so a measured hose-only blowdown should be used to check it. A full-bore 1/4" quick-disconnect is worth about 5–15%.
- Graphs: `cad_full/views/10_event_supply.png` (pressures, rpm and power over the regulated run) and `cad_full/views/9_pressures.png` (the unregulated 225 psig run, `plot_pressures.py`).
- Why this architecture, against 2-stage, Curtis, Pelton, radial and reaction designs: **`DESIGN_DECISION_MATRIX.md`**.

## First test results
- With 2 stages (no third rotor) at 150 psig, the turbine held about **40 V on 10 Ω (160 W)**, at roughly 7,000 rpm by tach. The model expects about 75 V at that speed.
  - No belt slip was found. The generator matches the event data (CDP3590, 180 V, 0.0715 V/rpm).
  - **Air leaks are the main suspect.** The stage-1 throat is only 11.8 mm², so a 0.05 mm gasket gap around a ring passes more air than the nozzle.
- Next run should log plenum pressure (from a 1/8 NPT port), turbine rpm and generator rpm together. Also check that every rotor's blades face the jet with their concave side.

**The turbine has not yet been tested at full pressure with all three stages.**

## Where to start
- **`PRINT_READY/`**: the build to print. It is the v2 assembly (Tony's belt drive and stand) in PLA-CF for a Bambu printer at 0.12 mm, with 22×7.7×7 sealed bearings, 0.8 mm gaskets, FDM tolerances, heat-set inserts, the 1/4 NPT inlet, and Tony's stand printed in PLA-CF. Start with `PRINT_READY/README.md`.
- **`cad_v2_assembly/`**: Tony's v2 assembly (SolidWorks + STEP), with dyno drive, stand, guards and exploded view.
- **`DESIGN_DECISION_MATRIX.md`**: why a 3-stage axial impulse turbine, scored against the alternatives.
- **`REPORT.md`**: the full study log. It covers the 1-D system model, the architecture search, nozzle CFD, blade-passage CFD and the PETG stress check.
- **`cad_full/README_MANUFACTURING.md`**: how to make and assemble the printed-rotor turbine. `cad_full/BUILD.md` has the part details.
- **`cad_full/views/`**: renders, cutaways, "how it works" and the blade CFD figure.

## Folders
| Path | What |
|---|---|
| `system_model.py` | 1-D blowdown, hose, nozzle, stage and generator model (the core) |
| `run_search.py`, `pelton_search.py`, `results_*.json` | Design searches and results |
| `nozzle_cfd.py`, `run_nozzles.py`, `nozzle_results.json` | 2D axisymmetric nozzle CFD (OpenFOAM rhoPimpleFoam) |
| `cascade_cfd.py`, `run_cascades.py`, `cascade_results.json` | 2D blade-passage (cascade) CFD in the rotor frame |
| `cfd/<case>/` | OpenFOAM cases: `0/`, `constant/`, `system/`, mesh, final-time VTK, `postProcessing/`, plus a short `log_tail_*.txt` |
| `petg_check.py`, `petg_check.json` | Rotor spin, thermal and blade stresses in PETG |
| `mach_check.py`, `mach_check.json` | Nozzle pressure ratios and blade inflow Mach numbers over the run (shock check) |
| `make_full_cad.py`, `make_cnc5_cad.py`, `make_pelton_cad.py`, `make_cad.py` | gmsh (OpenCASCADE) scripts that write the STEP/STL parts |
| `cad/` | First concept CAD (superseded by `cad_full/`) |
| `make_print_ready.py`, `make_gasket_templates.py` | Print-ready parts and gasket templates → `PRINT_READY/` |
| `placf_check.py` | Rotor stress check in PLA-CF on the 7.7 mm shaft |
| `event_supply.py`, `event_supply.json` | Regulated event supply (200 → 120 psig): power and rpm against belt ratio and load |
| `plot_pressures.py` | Tank, plenum and chamber pressures over the run |
| `render_*.py`, `explain_story.py` | Figures |

## CFD case naming
| Prefix | Cases |
|---|---|
| `N_eps<area ratio>_p<psig>` | Nozzles |
| `T_*` | Blade passages with the impulse (total-pressure) inlet, the valid set-up. `T_m30_N100` is the built blade: ψ = 0.72 |
| `A_*`, `C_*`, `B_*`, `D_*`, `G_*`, `S3_*`, `FINAL_*` | Earlier blade runs. Several diverged or crashed; see `REPORT.md` |

The full solver logs are not in the repo because of their size; only the last 200 lines are kept.

## Known open items
- The blade CFD ran at a single low-speed inflow (about Mach 0.4). Stages 1 and 2 actually see Mach 0.65–0.85, and stage 3 sees up to Mach 1.14 for the first seconds. A weak suction-side shock is possible and has not been checked (see `mach_check.py`).
- PETG rotors are fine at 10 Ω but would burst if the load is lost (about 25,000 rpm). PPA-CF, or a proof spin plus robust load wiring, is recommended.
- The tank pressure and volume should be re-checked against the latest challenge spec.

## Requirements
- Python 3 with numpy, scipy, matplotlib, cadquery and pyvista.
- OpenFOAM v2606 (run in WSL) and Gmsh for the CFD.
