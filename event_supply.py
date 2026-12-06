"""Event supply check: tank charged to 200 psig, regulated to 120 psig, 25 ft of 1/4" hose, 1/4 NPT inlet.

Runs the built 3-stage turbine (phi 0.96, psi 0.72) for the belt / load combinations that matter at the
event, with the 96T and 15T aluminium pulleys' inertia included, and writes event_supply.json.
The regulator is modelled as a cap on the hose inlet pressure (isenthalpic, so the tank temperature
carries through); once the tank falls below the set point the regulator is wide open.

    python event_supply.py
"""
import json
import math
from dataclasses import replace

import numpy as np

import system_model as sm
from system_model import PA, PSI, RPM, MOTORS, Design, Losses, Supply, simulate

P_TANK_PSIG, P_REG_PSIG = 200.0, 120.0
P_REG = P_REG_PSIG * PSI + PA
_plenum = sm.plenum
sm.plenum = lambda sup, tab, pt, tt, d: _plenum(sup, tab, min(pt, P_REG), tt, d)

res = json.load(open("results_cfd_psi060.json"))["results"]
dd = [r for r in res if r["arch"] == "rateau3"][0]["snapped"]["design"]
dd.update(eps1=1.0, eps2=1.0)                      # convergent nozzles as built
D0 = Design(**dd)
LO = Losses(phi=0.96, psi=0.72, psi_guide=0.72)
SUP = Supply(p_gauge_psi=P_TANK_PSIG)


def j_disk(rho, dia, w):
    return 0.5 * rho * math.pi * (dia / 2) ** 4 * w


# solid aluminium HTD-5M pulleys, 21 mm face: pitch diameters 96*5/pi and 15*5/pi mm
J96 = j_disk(2700, 96 * 5 / math.pi * 1e-3, 0.021)
J15 = j_disk(2700, 15 * 5 / math.pi * 1e-3, 0.021)
BASE = MOTORS["baldor2hp"]

CASES = [(6.4, 10.0), (6.4, 20.0), (6.4, 33.0), (8.0, 10.0), (5.3, 33.0), (4.8, 33.0)]


def run(ratio, load):
    g = 1 / ratio
    MOTORS["baldor2hp"] = replace(BASE, j=BASE.j + J96 + J15 / g ** 2)   # pulleys referred to the generator
    d = replace(D0, gear=g, load=load)
    o = simulate(d, SUP, LO, record=True)
    MOTORS["baldor2hp"] = BASE
    h = o["hist"]
    rpm = float(h[:, 4].max())
    return dict(belt=f"1:{ratio}", load_ohm=load, avg_W=round(o["avg"]), best_1s_W=round(o["peak"]),
                turbine_rpm=round(rpm), blade_speed_m_s=round(rpm * RPM * d.d_mean / 2, 1),
                gen_rpm=round(float(h[:, 5].max())), v_max=round(float(h[:, 6].max()) * load),
                i_max_A=round(float(h[:, 6].max()), 1),
                plenum_start_psig=round(float((h[0, 2] - PA) / PSI), 1),
                plenum_end_psig=round(float((h[-1, 2] - PA) / PSI), 1),
                tank_end_psig=round(float((h[-1, 1] - PA) / PSI), 1),
                mdot_g_s=[round(float(h[0, 3]) * 1e3, 1), round(float(h[-1, 3]) * 1e3, 1)])


if __name__ == "__main__":
    out = [run(*c) for c in CASES]
    for r in out:
        print(f"{r['belt']:6s} {r['load_ohm']:5.1f} ohm  avg {r['avg_W']:4d} W  best 1 s {r['best_1s_W']:4d} W  "
              f"{r['turbine_rpm']:6d} rpm  u {r['blade_speed_m_s']:5.1f} m/s  {r['v_max']:4d} V  "
              f"plenum {r['plenum_start_psig']:.0f}->{r['plenum_end_psig']:.0f} psig")
    json.dump(dict(supply=dict(tank_psig=P_TANK_PSIG, regulator_psig=P_REG_PSIG, hose_ft=SUP.hose_ft,
                               hose_id_mm=SUP.hose_id_mm, k_fittings=SUP.k_fittings),
                   losses=dict(phi=LO.phi, psi=LO.psi), cases=out),
              open("event_supply.json", "w"), indent=1)
