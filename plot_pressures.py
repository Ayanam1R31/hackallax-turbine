"""Tank, plenum and stage-chamber pressures over the 30 s run (225 psig tank, no regulator, built 3-stage, 10 ohm).
-> cad_full/views/9_pressures.png.   python plot_pressures.py"""
import json
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from system_model import *
from system_model import stage_pressures
res = json.load(open("results_cfd_psi060.json"))["results"]
dd = [r for r in res if r["arch"] == "rateau3"][0]["snapped"]["design"]; dd.update(eps1=1.0, eps2=1.0)
d = Design(**dd); LO = Losses(phi=0.96, psi=0.72, psi_guide=0.72); SUP = Supply()
P0 = SUP.p_gauge_psi * PSI + PA
h = simulate(d, SUP, LO, record=True)["hist"]
t, pt, p1 = h[:, 0], h[:, 1], h[:, 2]
tt = T_AMB * (pt / P0) ** ((SUP.n_poly - 1) / SUP.n_poly)
ch = np.array([[po for _, po in stage_pressures(a, b, d)] for a, b in zip(p1, tt)])
g = lambda p: (p - PA) / PSI
series = [("Tank", g(pt), "#257de0"), ("Plenum (at the nozzles)", g(p1), "#f47230"),
          ("Chamber 1", g(ch[:, 0]), "#00b894"), ("Chamber 2", g(ch[:, 1]), "#f2a600")]
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=130)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"): ax.spines[sp].set_color("#999999")
ax.grid(axis="y", color="#e7e7e7", lw=0.8); ax.set_axisbelow(True)
for name, y, c in series:
    ax.plot(t, y, color=c, lw=2, label=name)
    ax.text(30.4, y[-1], f"{name}  {y[-1]:.0f}", color="#191919", va="center", fontsize=9.5)
ax.set_xlim(0, 30); ax.set_ylim(0, 235)
ax.set_xlabel("Time, s", color="#666666"); ax.set_ylabel("Pressure, psig", color="#666666")
ax.tick_params(colors="#666666")
ax.set_title("Pressure during the 30 s run (1-D model, built 3-stage turbine, 10 Ω)", loc="left", color="#191919", fontsize=12)
ax.legend(frameon=False, loc="upper right", fontsize=9.5)
ax.annotate(f"{g(pt[0]):.0f} psig start", (0, g(pt[0])), (1.2, 222), fontsize=9, color="#666666")
fig.tight_layout(rect=(0, 0, 0.86, 1)); fig.savefig("cad_full/views/9_pressures.png")
for tm in (0, 1, 5, 10, 15, 20, 25, 29.9):
    i = int(np.argmin(abs(t - tm)))
    print(f"t {tm:5.1f}  tank {g(pt[i]):6.1f}  plenum {g(p1[i]):6.1f}  ch1 {g(ch[i,0]):5.1f}  ch2 {g(ch[i,1]):5.1f} psig  mdot {h[i,3]*1e3:5.1f} g/s")
