# Hackallax air turbine: first system study (1-D model)

Model: `system_model.py` (tank blowdown → 1/4" hose and quick-disconnects → turbine nozzles →
blade rows → gearbox → DC generator → load resistor). The score is P = V²/R, averaged over 30 s
and over the best 1 s. The search is `run_search.py`, with results in `results_plastic.json`.
Sensitivities are in `sens.py`, and the no-gearbox check is in `direct.py`.

## Assumptions (to be confirmed)
- 1 tank, 15 gal at **225 psig** at the start; the gas in the tank is polytropic with n = 1.3.
- 25 ft of 1/4" ID hose (Darcy f 0.02), plus fittings worth K = 6 velocity heads.
- Plastic printed rotor: mean blade speed **≤ 90 m/s**. Generator ≤ 3000 rpm; peak current ≤ 1.5× and
  mean current ≤ 1× the motor's continuous rating.
- Loss coefficients: nozzle φ 0.94, blade ψ 0.85, sector/leakage factor 0.92, disk windage
  Cm 0.004, carry-over 0.3 between stages. **CFD is meant to replace φ and ψ.**
- All designs are impulse turbines with partial admission and supersonic (de Laval) nozzles.

## Results (Baldor 2 hp CDP3590; the load is snapped to a value the bank can make)

| Turbine | 30 s avg | best 1 s | Mean dia. | Turbine rpm | Gear | Nozzle throat (total) | Area ratio | Load |
|---|---|---|---|---|---|---|---|---|
| 3-stage pressure-compounded | **897 W** | 1428 W | 155 mm | 11,000 | 1:5.4 | 13.9 mm² | 2.67 | 13.7 Ω |
| 2-row velocity-compounded (Curtis) | 812 W | 1437 W | 95 mm | 18,100 | 1:7.8 | 9.6 mm² | 1.70 | 18 Ω |
| 2-stage pressure-compounded | 773 W | 1401 W | 131 mm | 12,800 | 1:5.0 | 10.8 mm² | 2.91 | 22.5 Ω |
| Single row | 558 W | 1010 W | 177 mm | 9,600 | 1:5.2 | 9.0 mm² | 1.74 | 16 Ω |
| Direct drive, Curtis, Baldor 1 hp | 357 W | 705 W | 200 mm | ≤3,000 | 1:1 | | | 13.3 Ω |

- **Generator:** use the Baldor 2 hp. With the 1 hp, every design over-runs its current limit at
  these powers. The Pittmans top out at about 30 W.
- **A gearbox is worth about 2.5×.** A plastic rotor at generator speed runs at about 30 m/s
  against air jets of about 500 m/s. A belt at about 1:5 is enough.
- **Ranking:** 3-stage > Curtis ≈ 2-stage > single row. The order held in every sensitivity case
  below. The ~10% gaps between the top three are about the size of the model's uncertainty.
- **The hose is the biggest lever:** with 6 ft instead of 25 ft, each design gains about 27–30%.
  The plenum ahead of the nozzles sits at 107–147 psig while the tank starts at 225.

## Sensitivity (30 s avg / best 1 s, W)

| Case | single | curtis | rateau2 | rateau3 |
|---|---|---|---|---|
| baseline | 558/1010 | 812/1437 | 773/1401 | 897/1428 |
| blade ψ 0.75 | 504/917 | 641/1154 | 704/1285 | 825/1322 |
| nozzle φ 0.90 | 507/925 | 740/1317 | 706/1289 | 827/1318 |
| sector/leakage 0.85 | 482/880 | 725/1295 | 682/1246 | 811/1300 |
| windage ×2 | 529/953 | 792/1397 | 741/1338 | 834/1329 |
| hose 6 ft | 736/1424 | 1020/1919 | 1029/2022 | 1140/2069 |
| hose 50 ft | 418/719 | 638/1076 | 579/991 | 712/1179 |
| fittings K 12 | 516/919 | 761/1327 | 714/1272 | 842/1364 |
| tank adiabatic | 531/997 | 774/1425 | 735/1385 | 853/1410 |
| tank 200 psig | 433/804 | 659/1200 | 615/1142 | 752/1332 |

The Curtis design depends most on blade loss (it passes the flow through two moving rows at high
relative speed). The 3-stage design is the most robust.

## Practical notes
- The jets leave the nozzles at about −120 °C static. Moisture in the tank air will frost the
  nozzles and blades. Drain the tank and keep the nozzle throats free of anything that ices.
- Printed rotor at 90 m/s: disk stress is about 5–10 MPa with the blades, a factor of about 3 for
  PLA/PETG in-plane. The layers are weaker. Use a containment ring, and spin-test before the event.
- The load is fixed for the whole run while the tank pressure falls. The search picks the R that
  is best on average; a lower R gives a higher peak.

## Next (CFD, not done yet)
1. Supersonic nozzle in 2D axisymmetric (cfdai `axisym` route): find φ and the best area ratio
   at the falling plenum pressure.
2. A 2D blade cascade in the rotor's frame (periodic): find ψ for printable blade shapes at the
   relative Mach number of about 1.2–1.4. This decides Curtis against 3-stage.
3. Feed φ and ψ back into `system_model.py` and re-run the search. Then build STEP parts.

## CFD 1: nozzles (2D axisymmetric, rhoPimpleFoam transonic + local time stepping, k-ω SST)

One conical nozzle, 2.0 mm throat, 30° convergent / 10° divergent, blowing into still air
(`nozzle_cfd.py`, `run_nozzles.py`, results `nozzle_results.json`). Cd = mass flow / ideal choked
flow; φ = jet momentum just past the exit / (mass flow × ideal isentropic speed to 1 atm).

| Area ratio | 60 psig: Cd / φ | 100 psig: Cd / φ | 150 psig: Cd / φ |
|---|---|---|---|
| 1.0 (convergent) | 0.959 / 0.960 | 0.960 / 0.937 | 0.960 / 0.917 |
| 1.5 | 0.954 / **0.984** | 0.954 / **0.977** | 0.954 / 0.972 |
| 2.0 | 0.953 / 0.955 | 0.953 / 0.971 | 0.953 / **0.985** |
| 2.7 | 0.957 / 0.909 | 0.957 / 0.929 | 0.957 / 0.964 |

- **Cd ≈ 0.955 for every nozzle**: the 1-D model assumed 1.0. Drill the throats **2.3 % larger in
  diameter** than the 1-D sizes to pass the intended flow (the STEPs use the 1-D sizes for now).
- φ peaks where the area ratio matches the pressure ratio; it falls by 2–7 % when the bell is too
  big (over-expanded) or missing (under-expanded) for the pressure. The 1-D model's φ = 0.94 was
  slightly pessimistic.
- For the 3-stage turbine each stage expands only ~2:1, so plain convergent (drilled) nozzles are
  right; for a single-stage turbine on the full tank pressure a ~1.5–2 area-ratio bell is worth
  2–6 %.
- Checks: mass flow constant along the plenum to 1 %, inlet flow steady over the last 8000
  iterations.

## CFD 2: blade passages (2D cascade in the rotor frame) — status
- Steady (pseudo-time) runs did not converge: these 130°-turning impulse blades shed unsteady
  flow. Time-accurate runs work for subsonic inflow (the 3-stage turbine, relative Mach 0.5–0.7).
- Supersonic relative inflow (single-row / Curtis first row, Mach 1.2–1.6) crashed the
  pressure-based solver as the inflow went transonic; a first blade with a thick nose choked
  (unstarted). Not pursued: those designs already lose in the 1-D model, and shocks only add loss.

## CFD 2 results (blade passages) and the re-run
- Converged results:
  - 28° blades at 6 mm pitch, relative Mach 0.47: ψ = 0.56. The flow leaves 23° under-turned (low solidity).
  - 40° blades at 5 mm pitch, Mach 0.48: ψ = 0.84.
- The pitch/angle sweep (`S3_*`) did not converge: mass imbalance up to 44%, and ψ > 1, which is impossible.
- The high-pressure cases crashed.
- The search was re-run with φ 0.96 (convergent nozzles) and ψ 0.60 / 0.84 (`results_cfd_psi060.json`, `results_cfd_psi084.json`):

| ψ | single | Curtis | 3-stage |
|---|---|---|---|
| 0.60 | 482 W | 541 W | **817 W** |
| 0.84 | 564 W | 813 W | **920 W** (the ψ 0.60 optimum gives 1005 W here) |

- The 3-stage design wins either way. The design built is the ψ 0.60 optimum:
  - D 152.4 mm, gear 1:6.4, load 10 Ω.
  - Convergent nozzles, throats 11.24 / 19.66 / 34.38 mm² effective (÷ Cd 0.955).
  - Expected 821–1005 W average, 1419–1703 W best 1 s.
- Full CAD (print + 3-axis CNC variants) is in `cad_full/` (`make_full_cad.py`); see `cad_full/BUILD.md`.
- Blade chosen: 30°, 100 blades (pitch 4.8 mm, higher solidity). Its CFD case `FINAL_m30_N100` is running.
- `FINAL_m30_N100` crashed (FPE) after giving ψ ≈ 1.75, which is impossible. Like `S3_pitch4`, at tight pitch the passage
  blocks the flow: the free inlet static pressure rises above the fixed outlet pressure, the blade row expands the
  air like a reaction stage, and the run diverges. The ψ measure is not valid for these cases.
  - Fix for the set-up: fix the inlet total pressure, and match the outlet static pressure to the inlet static pressure (the impulse condition).
  - Until then, the chosen blade's loss is not confirmed by CFD. Use the 0.60–0.84 bracket.

## Pelton wheel (requested as an alternative)
- Model:
  - Jets in the wheel plane (α = 0); the bucket turns the flow 165°, with ψ_bucket 0.85 (or 0.70).
  - Windage is 2× disk friction.
  - Convergent-divergent nozzles, φ 0.96.
  - Code: `pelton_search.py`, results `results_pelton*.json`.
- **Printed Pelton (u ≤ 90 m/s):** 584 W average (526 W at ψ 0.70).
- **Aluminium Pelton (≤ 20,000 rpm):** 831 W (739 W at ψ 0.70), Ø145 mm, 1:10 belt.
- At the same 20,000 rpm cap, an aluminium 3-stage turbine gives about 998 W.
- **The 3-stage design stays ahead.** The Pelton is simpler, and its housing is unpressurised.
- CAD: `cad_pelton/<tag>/` (`make_pelton_cad.py`); see `cad_pelton/BUILD_PELTON.md`.

## CFD 3: blade passages with the impulse inlet condition (`T_*` cases)
- Set-up: total pressure, total temperature and flow direction at the inlet (ramped). The outlet static
  pressure equals the design inlet static. The inflow speed comes out of the solution.
- ψ is measured against the inflow actually reached.

| Blade | ψ (measured inflow) | Inflow / design | Inlet static rise | Mass imbalance |
|---|---|---|---|---|
| 40°, 5 mm pitch (old velocity-inlet result: 0.84) | 0.72 | 0.83 | +5.2 kPa | 1.2 % |
| **30°, 100 blades (built rotor)** | **0.72** | 0.75 | +6.9 kPa | 0.0 % |

- Both blades give ψ ≈ 0.72, steady over the four averaging blocks. The old fixed-velocity inlet forced the design inflow and read high.
- Both passages pass less than the design flow at equal static pressure. Some expansion moves into the rotor (slight reaction), which the 1-D model does not represent.
- With ψ 0.72 the built 3-stage turbine is expected to give about **910 W average, 1560 W best 1 s**. That's the middle of the earlier bracket.
- Reference: 28°, 6 mm pitch: ψ 0.54 (inflow 0.89 of design, imbalance 4.7%). The old setup gave 0.56, so the two setups
  agree for this blade. The denser 100-blade rotor (0.72) is clearly better than the sparse blade (0.54).

## 5-axis CNC version (all aluminium)
- Re-searched with aluminium disk inertia (ρ 2700, 4 mm web), ψ 0.72, rpm ≤ 20,000:
  - D 112 mm, 19,560 rpm, belt 1:7.3, load 22.5 Ω.
  - **994 W average / 1581 W best 1 s** (906–1082 W over ψ 0.60–0.84).
- Machining the Ø152 printed design in aluminium instead is worse (823 W): the extra inertia slows the spin-up.
- CAD: `cad_cnc5/` (`make_cnc5_cad.py`).
  - Blisks: 74 blades, narrowest root gap 1.64 mm.
  - Plates: drilled convergent nozzles at 18°.
  - Notes: `cad_cnc5/BUILD_5AXIS.md`.

## PETG rotor check (petg_check.py -> petg_check.json)
Rotating stepped disk (hub 7 / web 5 / rim 8 mm), exact axisymmetric plane-stress solution; blades + shroud as a ring on radial
springs; operating points from the 1-D model. FDM PETG, printed flat: E 1.9 GPa, UTS 45 MPa in-plane (spin stresses are in-plane).
- 10 ohm, 11,821 rpm: bore hoop 9.8 MPa (about 20 MPa at the D-flat corners with Kt ~2), rim 3.0, blade root 1.5, shroud 2.5 MPa.
  Safety factor 4.6 nominal, ~2.3 at the D-flat.  8 ohm: 7.8 MPa (SF 5.8).  12.5 ohm: 12.0 MPa (SF 3.7).
- Blade gas bending: 7.2 N on each of 1.6 blades under the stage-1 jet -> 1.1 MPa (shrouded) .. 6.9 MPa (no shroud); fatigue ~12 MPa.
  First blade bending mode >= 9.9 kHz vs nozzle passing <= 591 Hz.
- Cold: blade surfaces reach about 0 to -70 C (rotor 3 coldest); a cold rim on a warm hub adds ~7.5 MPa rim hoop. Cold shrink onto
  the steel shaft is ~30 um radial; the 50 um slip fit absorbs it. Do not use anaerobic retaining compound on PETG.
- Runaway: open circuit 25,100 rpm, belt broken 26,300 rpm. Estimated burst ~25,000 rpm nominal (~16-18k at the D-flat corners).
  Losing the load will burst a PETG rotor: the rings must contain it.
