# Handoff: edit the print-ready turbine in Autodesk Fusion (via the Fusion MCP)

You're picking up the Hackallax air turbine. The design and the print-ready CAD are done. **Your job is to open the print-ready assembly in Fusion through the Fusion MCP and make edits there.**

## 0. Before you start
1. **Check the Fusion MCP works.**
   - Claude Code has a user-level MCP server `autodesk-fusion`, at `http://127.0.0.1:27182/mcp` (Streamable HTTP, no auth) in `~/.claude.json`.
   - It only works while **Fusion is open**, with **Preferences → General → API → "Fusion MCP Server (runs locally on this device)"** ticked and a design open.
   - Test: list the Fusion tools, then ask Fusion to create a 10 mm cube in a scratch design.
   - If there are no `autodesk-fusion` tools, ask the user to tick that box and restart the session.
   - The tool set comes from Fusion and may change between releases. List the tools first; don't assume names.
2. **Ask the user what they want changed** if they haven't said. "Edit the file in Fusion" is the goal, but the specific edits come from them.

## 1. The project in one paragraph
Hackallax challenge:
- One 15 gal tank at 225 psig blows down for 30 s through a 25 ft, 1/4" hose into our engine.
- The engine drives a DC generator (the event dyno, through a spline hub). The score is P = V²/R into the load.

Our engine is a **3-stage pressure-compounded impulse turbine** (Rateau):
- 3 printed rotors on one shaft: Ø152.4 mean diameter, 100 blades at 30°, 8 mm tall.
- Convergent nozzles at 18°. Stage 1 has 1 nozzle, stage 2 has 2, stage 3 has 3.
- 1:6.4 HTD-5M belt (15T turbine pulley, 96T pulley with the official spline socket), 10 Ω load.

Expected output from the 1-D model with CFD losses: about 912 W average and 1561 W best 1 s, at a maximum of 11,800 rpm. Nothing has been built or tested yet.

## 2. Where things are
- Repo: `~/CFDAI_projects/hackallax_turbine` (GitHub: Ayanam1R31/hackallax-turbine, public).
  - Current local branch: `print-ready`, branched from Tony's `cad-v2-assembly`.
  - **Not committed yet:** `PRINT_READY/`, `make_print_ready.py`, `make_gasket_templates.py`, `placf_check.*`, `README.md` edits, this file.
- **File to open in Fusion: `PRINT_READY/TRB_3stage_turbine_PRINT_READY_ASM.step`.** It is about 79 MB, 92 solids, the whole machine in place.
  - Individual parts: `PRINT_READY/print/*.step` (printed), `PRINT_READY/gaskets/*.step`, `PRINT_READY/bought_ref/*.step`.
  - The assembly STEP has **no part names** (gmsh doesn't write them). Identify solids by position or bounding box, or import the named single-part STEPs instead (often easier).
- Read first: `PRINT_READY/README.md`. It covers every change, the tolerances, print settings, hardware, assembly order and safety.
- Source of truth for the geometry: `make_print_ready.py`. It's a gmsh/OpenCASCADE script that rebuilds all the STEPs: `~/CFDAI/.venv/Scripts/python.exe -X utf8 make_print_ready.py [part names | print | gaskets | bought_ref | assembly | interference]`.
  - The rotor geometry comes from `make_full_cad.py`.
  - Tony's drive and stand parts are imported unchanged from `cad_v2_assembly/step/new_parts/`, except the re-bored 15T pulley and his base plate (now with M6 insert holes).
- Tony's v2 originals: `cad_v2_assembly/` (SolidWorks + STEP, with its own README).

## 3. Frame and key numbers (mm)
**Frame:** +x is the flow and shaft axis, +y is up, and the generator axis is at (y 0, z +250).

**Axial stations:**
- Nozzle exit faces at x 0 / 24.5 / 49; rotor leading edges at 1.5 / 26 / 50.5.
- Exhaust plate inner face at 61.5.
- Inlet plate outer face at −15, plus a stiffening boss to −25.
- Plenum cover is 12 thick plus a 6 mm NPT boss.
- Belt plane x 86.5–111.5; 15T pulley x 84–114; belt guard x 84–120.

**Bearings:** 22 OD × 7.7 ID × 7, sealed, 4 of them.
- Inlet (x −7–0): blind pocket, sliding fit with 1 mm axial float.
- Exhaust (x 61.5–68.5): light press against a shoulder; this one locates the shaft.
- Diaphragms 2 and 3: **seal bearings**. The outer race floats in a Ø22.4 pocket and the pressure drop presses it onto a 0.8 gasket washer. They replace the lip seals.

**Shaft:** Ø7.7, x −6.5 to 113.5. D-flats 0.5 deep at x 0–61.5 and 84–113.5. M3 × 8 tapped at both ends; an M3 end screw plus Ø10 washer at each end clamps the rotating stack.

**Spacers:** Ø11 / bore 7.95 (spacer_0, 1a, 1b, 2a, 2b, 3, 4).

**Gaskets:** 0.8 mm gasket sheet, assumed 0.55–0.65 compressed. The casing rings (r 95–105) sit in 2 mm recesses on a ring gasket, with 4 mm × 0.3 mm sealing lands on each ring end.

**Tolerances (diametral), already in the geometry:**

| Fit | Hole |
|---|---|
| Bearing press | 22.10 |
| Bearing slide | 22.15 |
| Seal-bearing float | 22.40 |
| Rotor hubs / pulley D-bore | 7.85 |
| Spacers | 7.95 |
| Pass-through holes | 12.5 |
| M8 rods | 8.8 |
| Block-in-window and ring-in-recess | +0.15 per side |

- Heat-set insert holes: M2 3.2 / M3 4.0 / M4 5.6 / M5 6.4 / M6 8.0.
- Inserts used: 6 × M5 (plenum cover into the inlet boss) and 4 × M6 (base plate, for the feet).
- Tie rods: M8, 6 × 128 and 2 × 118, with a penny washer (8.4 × 24 × 2) under every nut.

**Materials:**
- All printed parts are **PLA-CF** on a Bambu Lab printer, 0.12 mm Fine profile, hardened 0.4 nozzle.
- In Bambu Studio set X-Y hole/contour compensation to 0, because the allowances are in the CAD.
- **The plates are Ø250, so they need the 256 × 256 bed.**

**1/4 NPT inlet fitting:** on the plenum cover, port centre at (y −38.07, z 72.72), between the screw columns. The fitting model is representative.

**Relief/gauge ports:** 3 × 1/8 NPT at r 50 (145°, 180°, 215°) through the inlet plate into chamber 1. The middle one is the relief valve, set to about 80 psig.

**Exhaust:** 8 × Ø12 holes in the exhaust plate. Tony's deflector turns the flow sideways out of a 120° window facing −z, so the −70 °C air doesn't hit the belt. Its estimated cost is under ~1%. The user asked about it; the choice of keeping it, deepening it to 8 mm or deleting it is still open.

**Stand:** Tony's 2 feet and base plate, printed in PLA-CF. There is no separate test rig; the user explicitly doesn't want one.

## 4. Known status and open issues
- **Just fixed in the script:**
  - The plenum cover sat on top of its gasket; it's now offset by the 0.65 compressed gasket.
  - The NPT port boss clipped two cover screws; the port has moved to y −38.07.
  - The assembly STEP was regenerating when this was written: check `PRINT_READY/build_log2.txt` ends with `done`. If it doesn't, rerun `make_print_ready.py plenum_cover npt_fitting_1_4 gasket_plenum_cover assembly`.
- **The last clash check** (`interference`; slow, about 30+ min) only listed these expected overlaps before it was stopped:
  - ring lands crushing the ring gaskets, 628 mm³ each;
  - the NPT thread in its tapped hole.
  - It had **not finished every pair**, so rerun it after edits.
- **Strength (PLA-CF, Bambu TDS: X-Y 38 MPa, Z 26 MPa, density 1.22):**
  - Rotors have a safety factor of about 4 at 10 Ω (about 2 at the D-flat corners).
  - **They burst if the load or belt is lost** (about 24k rpm burst against about 25k rpm runaway). Never free-run.
  - The housing holds up to about 126 psig (plenum) and 62 psig (chamber 1): hydro-test before running on air.
- **Unverified:**
  - The bearing bore of 7.7 (a standard 608 is 8.0). It's one constant: `BRG_ID`.
  - The seal-bearing leakage.
  - Blade-passage shocks at Mach ~0.75. The blade CFD only ran at about Mach 0.4.
- Tony's belt guard has no mounting holes.

## 5. Editing in Fusion: how to keep things consistent
- A STEP import in Fusion comes in as **dumb solids, with no parametric history**. Direct edits (press-pull, move face, combine/cut) work.
  - Consider importing the specific named part STEPs from `PRINT_READY/print/` rather than the unnamed assembly.
  - Keep **mm**, and keep the frame so the parts still line up.
- **Edits made only in Fusion won't flow back into `make_print_ready.py`.** Tell the user which path you're taking. For changes that touch fits, tolerances or the bearing/shaft sizes, it's usually better to change the script constants (`TOL`, `BRG_ID`, `GASKET_C`, …) and regenerate. Use Fusion for visual checks, sections, renders and one-off tweaks.
- When the user is happy, export edited parts from Fusion as STEP (and 3MF/STL for Bambu Studio if they want) back into `PRINT_READY/print/`, keeping the same file names.
- Keep the fits: don't lose the tolerances when re-modelling holes in Fusion.

## 6. Ground rules from the user
- **Commit or push only when the user asks.**
  - Work is on the local branch `print-ready`.
  - Pushing it, or merging Tony's `cad-v2-assembly`, needs their OK.
  - `*.zip` and the big OpenFOAM `cfd/**/log.*` files are gitignored on purpose.
- **Ask before downloading anything.**
- Keep personal details (names, home paths, e-mail) out of code, docs and commits. Write paths as `~/...` or `Path.home() / ...`.
- Python: `~/CFDAI/.venv/Scripts/python.exe -X utf8` (has gmsh, pyvista, numpy and matplotlib; no cadquery).
- The user writes short, fast messages with typos. Read for intent and keep answers plain and short.
