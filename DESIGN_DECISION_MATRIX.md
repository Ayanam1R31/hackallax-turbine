# Why a 3-stage pressure-compounded axial impulse turbine?

Decision matrix for the engine architecture. Power figures come from the 1-D system model (`system_model.py`) with CFD losses (nozzle φ 0.96, blade ψ 0.72), the Baldor 2 hp generator, a 225 psig tank and the 90 m/s blade-speed limit for a printed rotor. Each architecture was optimised separately (diameter, nozzle throats, belt, load); see `REPORT.md`. Rows marked *estimate* were not simulated.

## The constraint that decides it
- The air supply is **high pressure but very low flow**: about 12–26 g/s at a pressure ratio of about 5–9 across the engine.
- A turbine works best at a fixed blade-speed / jet-speed ratio. Impulse blades need about 0.45; reaction and radial-inflow wheels need about 0.7.
- Expanding the full pressure in one step gives jets of about 500 m/s. That calls for 240–370 m/s blade speed, but **a printed rotor is limited to about 90 m/s**.
- In the low-flow, high-pressure-drop corner (very low specific speed), the standard answer is **partial-admission impulse stages**. Splitting the pressure drop into stages lowers each jet's speed toward what a slow plastic wheel can use.

## Options

| Option | 30 s average | Best 1 s | Source |
|---|---|---|---|
| **3-stage pressure-compounded axial impulse (Rateau): chosen** | **912 W** | **1561 W** | Simulated, built design |
| 2-stage pressure-compounded axial impulse | ~780 W | ~1570 W | Simulated (re-optimised: Ø71 mm, 23,800 rpm) |
| 2-row velocity-compounded (Curtis) | 638 W | 1036 W | Simulated |
| Single-row impulse (de Laval) | 507 W | 898 W | Simulated |
| Pelton wheel (printed) | 584 W | — | Simulated (`pelton_search.py`) |
| Radial-inflow turbine (2 stages, printed) | ~400–550 W | — | *Estimate* |
| Axial reaction turbine (multi-stage, printed) | well below the impulse designs | — | *Estimate* |
| *For reference:* 3-stage in 5-axis aluminium | 994 W | 1581 W | Simulated. Same architecture, metal rotor, 19,600 rpm |

## Weighted scoring (1 = poor, 5 = best)

| Criterion | Weight | 3-stage axial impulse | 2-stage axial impulse | Curtis | Single row | Pelton | Radial inflow | Axial reaction |
|---|---|---|---|---|---|---|---|---|
| 30 s average power | 30% | **5** | 4 | 3 | 2 | 3 | 2 | 2 |
| Best 1 s power | 15% | **5** | 5 | 3 | 2 | 3 | 2 | 2 |
| Works within the plastic 90 m/s limit | 15% | **4** | 3 | 3 | 3 | 3 | 1 | 1 |
| Suits low flow / high pressure ratio | 10% | **5** | 4 | 4 | 3 | 4 | 1 | 1 |
| Printability | 15% | 3 | 3 | 3 | 4 | 4 | 2 | 2 |
| Simplicity and sealing | 10% | 2 | 3 | 4 | 5 | 5 | 3 | 1 |
| Confidence (CFD backing) | 5% | 4 | 3 | 2 | 2 | 2 | 1 | 1 |
| **Weighted score** | | **4.20** | 3.70 | 3.15 | 2.85 | 3.40 | 1.80 | 1.60 |

## Why each alternative lost
- **2-stage axial impulse:**
  - Each jet is about 380 m/s instead of about 295 m/s, so the 90 m/s blades catch less of it: about 15% less average power.
  - Its best layout is a small Ø71 mm wheel at 24,000 rpm on a 1:9.7 belt, which is harder on bearings and the belt.
- **Curtis (velocity-compounded):**
  - It has one pressure chamber, so it's simpler to seal.
  - But its first row sees supersonic inflow of Mach 1.2–1.6, and the reversing guide vanes lose a lot.
  - The blade CFD for that inflow crashed, so its loss estimate is the least certain.
- **Single row:** all the pressure in one jet of about 500 m/s against 90 m/s blades, a speed ratio of about 0.18. Most of the energy leaves in the exhaust.
- **Pelton:**
  - It's the simplest: open buckets and no pressurised housing.
  - But it still has the single-jet speed mismatch, and its open buckets churn the air: about 35% below the 3-stage. In aluminium at 20,000 rpm it reaches 831 W, still below the 3-stage.
- **Radial inflow** (turbocharger type):
  - It needs a tip speed of about 70% of the jet speed, about 275 m/s per stage, three times the plastic limit.
  - For this flow its ideal wheel is about 30 mm across at about 170,000 rpm.
  - Kept to 90 m/s, it runs far from its best operating point.
  - It must take air all the way round (full admission), so at 12–26 g/s its blade passages would be under 1 mm tall, and tip-gap leakage and friction take over.
- **Axial reaction:**
  - It needs even higher blade speed than impulse, and full admission (the same sub-millimetre blades).
  - It also needs tight tip seals on every stage and many stages to take the pressure ratio.
  - It's a poor match for both the supply and a printed rotor.

## What the choice costs
- **Interstage sealing.** Three pressurised chambers need gaskets, seal bearings and airtight printed walls. Leaks are the main suspect in the first 2-stage test (40 V at 150 psig).
- **More parts:** three rotors, three nozzle stages, and a shaft with four bearings.
- **Overspeed risk.** The plastic rotors burst at about 24,000 rpm, against about 25,000 rpm runaway if the load is lost. That's true of every printed option.

## Does the choice hold for the event supply (200 psig regulated to 120)?
- Yes. The lower plenum pressure (about 65 psig) makes every jet slower, which helps the single-stage options a little. The ranking still held in every supply case in the sensitivity study (`REPORT.md`).
- The built 3-stage gives about 585 W at 10 Ω and 1:6.4, or about 646 W with a 1:8 belt (`event_supply.py`).
- Partial-admission impulse remains the only architecture that suits a printed rotor.
