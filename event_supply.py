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


def history(ratio, load):
    g = 1 / ratio
    MOTORS["baldor2hp"] = replace(BASE, j=BASE.j + J96 + J15 / g ** 2)
    d = replace(D0, gear=g, load=load)
    h = simulate(d, SUP, LO, record=True)["hist"]
    MOTORS["baldor2hp"] = BASE
    return d, h


def plot(path="cad_full/views/10_event_supply.png"):
    """Pressures (top) and turbine rpm / load power (bottom) over the regulated run."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from system_model import T_AMB, stage_pressures
    ink, ink2, grid = "#191919", "#666666", "#e7e7e7"
    cols = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]

    def style(ax, ylab):
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#999999")
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=ink2)
        ax.set_ylabel(ylab, color=ink2)
        ax.set_xlim(0, 30)

    fig, axs = plt.subplots(3, 1, figsize=(10, 12), dpi=120, sharex=True)
    d, h = history(6.4, 10.0)
    t, pt, p1 = h[:, 0], h[:, 1], h[:, 2]
    p0 = SUP.p_gauge_psi * PSI + PA
    tt = T_AMB * (pt / p0) ** ((SUP.n_poly - 1) / SUP.n_poly)
    ch = np.array([[po for _, po in stage_pressures(a, b, d)] for a, b in zip(p1, tt)])
    g = lambda p: (p - PA) / PSI
    series = [("Tank", g(pt)), ("Regulator outlet", g(np.minimum(pt, P_REG))), ("Plenum (at the nozzles)", g(p1)),
              ("Chamber 1", g(ch[:, 0])), ("Chamber 2", g(ch[:, 1]))]
    ax = axs[0]
    for (name, y), c in zip(series, cols):
        ax.plot(t, y, color=c, lw=2, label=name)
        if name != "Regulator outlet":
            lab = "Tank = regulator outlet" if name == "Tank" else name
            ax.text(30.3, y[-1], f"{lab} {y[-1]:.0f}", color=ink, va="center", fontsize=9)
    ax.set_ylim(0, 210)
    style(ax, "Pressure, psig")
    ax.legend(frameon=False, loc="upper right", fontsize=9, ncol=2)
    ax.set_title(f"Event supply: {P_TANK_PSIG:.0f} psig tank regulated to {P_REG_PSIG:.0f} psig, 25 ft 1/4\" hose "
                 "(1-D model, built 3-stage turbine)", loc="left", color=ink, fontsize=12)
    cases = [(6.4, 10.0, "1:6.4, 10 Ω (as built)"), (8.0, 10.0, "1:8, 10 Ω"), (6.4, 20.0, "1:6.4, 20 Ω")]
    for (ratio, load, name), c in zip(cases, cols):
        d, h = history(ratio, load)
        axs[1].plot(h[:, 0], h[:, 4], color=c, lw=2, label=name)
        axs[2].plot(h[:, 0], h[:, 7], color=c, lw=2, label=name)
    u90 = 90 / (D0.d_mean / 2) / RPM
    axs[1].axhline(u90, color=ink2, lw=1, ls="--")
    axs[1].text(0.4, u90 + 200, f"90 m/s blade-speed limit ({u90:,.0f} rpm)", color=ink2, fontsize=9)
    style(axs[1], "Turbine speed, rpm")
    axs[1].set_ylim(0, 14000)
    axs[1].legend(frameon=False, loc="lower right", fontsize=9)
    style(axs[2], "Power into the load, W")
    axs[2].set_ylim(0, 900)
    axs[2].set_xlabel("Time, s", color=ink2)
    axs[2].legend(frameon=False, loc="lower right", fontsize=9)
    fig.tight_layout(rect=(0, 0, 0.86, 1))
    fig.savefig(path)


if __name__ == "__main__":
    plot()
    out = [run(*c) for c in CASES]
    for r in out:
        print(f"{r['belt']:6s} {r['load_ohm']:5.1f} ohm  avg {r['avg_W']:4d} W  best 1 s {r['best_1s_W']:4d} W  "
              f"{r['turbine_rpm']:6d} rpm  u {r['blade_speed_m_s']:5.1f} m/s  {r['v_max']:4d} V  "
              f"plenum {r['plenum_start_psig']:.0f}->{r['plenum_end_psig']:.0f} psig")
    json.dump(dict(supply=dict(tank_psig=P_TANK_PSIG, regulator_psig=P_REG_PSIG, hose_ft=SUP.hose_ft,
                               hose_id_mm=SUP.hose_id_mm, k_fittings=SUP.k_fittings),
                   losses=dict(phi=LO.phi, psi=LO.psi), cases=out),
              open("event_supply.json", "w"), indent=1)
