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

All figures come from the 1-D model, using nozzle and blade losses from CFD. **The turbine has not been built or tested.**

## Where to start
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
| `make_full_cad.py`, `make_cnc5_cad.py`, `make_pelton_cad.py`, `make_cad.py` | CadQuery scripts that write the STEP/STL parts |
| `cad/` | First concept CAD (superseded by `cad_full/`) |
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
