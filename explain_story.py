"""'How it works' figure for the printed 3-stage build -> cad_full/views/7_how_it_works.png"""
import json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle
from system_model import *

res = json.load(open("results_cfd_psi060.json"))["results"]
dd = [r for r in res if r["arch"] == "rateau3"][0]["snapped"]["design"]
dd.update(eps1=1.0, eps2=1.0)                     # convergent nozzles as built
d = Design(**dd)
lo = Losses(phi=0.96, psi=0.72, psi_guide=0.72)
sup = Supply()
out = simulate(d, sup, lo, record=True)
h = out["hist"]
t, pt, p1, mdot, rpm, grpm, ia, pl, pshaft = h.T
print(f"avg {out['avg']:.0f} W  best 1 s {out['peak']:.0f} W  max rpm {rpm.max():.0f}")

def psig(p): return (p - PA) / PSI

# pressures along the path at three moments
moments = [0.0, 15.0, 29.9]
ladders = []
for tm in moments:
    i = int(np.argmin(abs(t - tm)))
    tt = T_AMB * (pt[i] / (sup.p_gauge_psi * PSI + PA)) ** ((sup.n_poly - 1) / sup.n_poly)
    st = stage_pressures(p1[i], tt, d)
    ladders.append([psig(pt[i]), psig(p1[i])] + [psig(b) for (a, b) in st])

BLUE, GOLD, RED, GREY, INK = "#2b7bb9", "#d9a521", "#d1452f", "#9a9a9a", "#222222"
fig = plt.figure(figsize=(16, 10.5))
gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1], hspace=0.32, wspace=0.18)
fig.suptitle("How the 3-stage air turbine works", fontsize=20, fontweight="bold", x=0.02, ha="left", y=0.985)

# ---------------------------------------------------------------- (1) blades + velocities
ax = fig.add_subplot(gs[0, 0])
ax.set_title("1  One jet, seen looking down onto the rim (unrolled flat)", loc="left", fontsize=13)
pitch = math.pi * d.d_mean * 1e3 / 100          # mm, 100 blades
H, beta = 8.0, math.radians(30)                 # axial chord, blade angle from the wheel plane
R = (H / 2) / math.sin(math.pi / 2 - beta)
xc = -R * math.cos(math.pi / 2 - beta)
th = np.linspace(-(math.pi / 2 - beta), math.pi / 2 - beta, 60)
tk = 1.25 * np.cos(th / (math.pi / 2 - beta) * math.pi / 2)
inner = np.c_[xc + R * np.cos(th), H / 2 + R * np.sin(th)]
outer = np.c_[xc + (R + tk) * np.cos(th), H / 2 + (R + tk) * np.sin(th)]
for k in range(-4, 9):
    poly = np.r_[inner, outer[::-1]] + [k * pitch, 0]
    ax.add_patch(Polygon(poly, fc=BLUE, ec="#174a73", lw=0.8))
ax.add_patch(Rectangle((-22, H), 70, 0.8, fc="#9cc3e2", ec="none"))
ax.text(14, H + 1.3, "rotor blades (30°, 100 around the wheel)", ha="center", color="#174a73", fontsize=10)
# nozzle block with the slanted slot
ax.add_patch(Rectangle((-22, -9), 70, 7.5, fc=GOLD, ec="#8a6a10", alpha=0.9))
a = math.radians(18)
L = 6.0 / math.sin(a)
for x0 in [-17.5]:
    slot = [(x0, -7.5), (x0 + 2.4 / math.sin(a), -7.5), (x0 + 2.4 / math.sin(a) + L * math.cos(a), -1.5), (x0 + L * math.cos(a), -1.5)]
    ax.add_patch(Polygon(slot, fc="white", ec="#8a6a10"))
ax.text(36, -5.2, "nozzle block\n(convergent slot, 18°)", ha="center", va="center", fontsize=10)
# velocity triangle at the blade inlet (m/s -> mm scale)
s = 0.06
c1 = 300.0; U = 90.0
c1v = np.array([c1 * math.cos(a), c1 * math.sin(a)])
uv = np.array([U, 0.0])
w1 = c1v - uv
w2 = lo.psi * np.linalg.norm(w1) * np.array([-math.cos(beta), math.sin(beta)])
c2 = w2 + uv
o = np.array([4.5, -0.6])
def arr(p, v, col, lab, off=(0, 0), lw=2.6, ha="left"):
    ax.add_patch(FancyArrowPatch(p, p + v * s, arrowstyle="-|>", mutation_scale=18, color=col, lw=lw))
    m = p + v * s * 0.55 + off
    ax.text(*m, lab, color=col, fontsize=10.5, fontweight="bold", ha=ha)
arr(o - c1v * s, c1v, RED, "jet ≈ 300 m/s", off=(-2, 3.2))
arr(np.array([22.0, 13.0]), uv, INK, "blades move ≈ 90 m/s", off=(-4, 0.9))
o2 = np.array([12.0, H + 0.8])
arr(o2, c2, RED, "air leaves slow\n(≈ 90 m/s)", off=(-12, 0.3))
ax.text(13, -10.2, "the jet is turned round on the curved blades, and that push drives the wheel", fontsize=10.5, color="#333", ha="center", va="top")
ax.set_xlim(-22, 48); ax.set_ylim(-12.5, 15.5); ax.set_aspect("equal"); ax.axis("off")

# ---------------------------------------------------------------- (2) pressure ladder
ax = fig.add_subplot(gs[0, 1])
ax.set_title("2  The pressure is spent in three steps, one per wheel", loc="left", fontsize=13)
labels = ["tank", "plenum\n(after 25 ft hose)", "chamber 1\n(after wheel 1)", "chamber 2\n(after wheel 2)", "exhaust\n(after wheel 3)"]
xs = np.arange(len(labels))
cols = ["#1b4f72", "#2b7bb9", "#8fbfe0"]
for (tm, lad, c) in zip(moments, ladders, cols):
    ax.step(xs, lad, where="mid", color=c, lw=2.5, label=f"t = {tm:.0f} s")
    ax.plot(xs, lad, "o", color=c, ms=6)
    for x, v in zip(xs, lad):
        if x >= 1 and tm == 0:
            ax.text(x + 0.08, v + 4, f"{v:.0f}", color=c, fontsize=10, fontweight="bold")
ax.text(0.08, ladders[0][0] + 4, f"{ladders[0][0]:.0f} psig", color=cols[0], fontsize=10, fontweight="bold")
for k, x in enumerate([1.5, 2.5, 3.5]):
    ax.axvspan(x - 0.06, x + 0.06, color=GOLD, alpha=0.35)
    ax.text(x, 205, f"nozzles\n+ wheel {k+1}", ha="center", fontsize=9, color="#8a6a10")
ax.text(0.55, 175, "hose loses\nmost of it", ha="center", fontsize=9.5, color="#555", style="italic")
ax.set_xticks(xs); ax.set_xticklabels(labels, fontsize=9.5)
ax.set_ylabel("pressure, psig"); ax.set_ylim(-5, 235); ax.grid(alpha=0.25)
ax.legend(loc="center right", frameon=False)
ax.spines[["top", "right"]].set_visible(False)

# ---------------------------------------------------------------- (3) the 30 s run
ax = fig.add_subplot(gs[1, 0])
ax.set_title("3  The 30 s run (1-D model, CFD blade losses)", loc="left", fontsize=13)
ax.plot(t, psig(pt), color="#1b4f72", lw=2.2, label="tank, psig")
ax.plot(t, psig(p1), color="#2b7bb9", lw=1.6, ls="--", label="plenum, psig")
ax.set_xlabel("time, s"); ax.set_ylabel("pressure, psig"); ax.set_ylim(0, 235); ax.set_xlim(0, 30)
ax.spines[["top"]].set_visible(False)
ax2 = ax.twinx()
ax2.plot(t, rpm / 1000, color=GREY, lw=2, label="turbine, 1000 rpm")
ax2.plot(t, pl / 100, color=RED, lw=2.4, label="power into load, 100 W")
ax2.set_ylim(0, 18); ax2.set_ylabel("turbine 1000 rpm  /  load power 100 W")
ax2.spines[["top"]].set_visible(False)
l1, n1 = ax.get_legend_handles_labels(); l2, n2 = ax2.get_legend_handles_labels()
ax.legend(l1 + l2, n1 + n2, loc="lower center", ncol=2, frameon=False, fontsize=9.5)
ax2.text(29.5, 16.6, f"30 s average {out['avg']:.0f} W   ·   best 1 s {out['peak']:.0f} W",
         ha="right", fontsize=12, fontweight="bold", color=RED)

# ---------------------------------------------------------------- (4) the chain in words
ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
ax.set_title("4  Start to finish", loc="left", fontsize=13)
steps = [
    ("Hose → plenum", "The quick-disconnect feeds a small pocket (plenum) on the inlet plate. "
                      f"The 25 ft hose drops 225 psig to about {ladders[0][1]:.0f} psig at the start."),
    ("Stage-1 nozzle", "One convergent slot, angled 18° to the wheel, turns that pressure into a jet "
                       "near the speed of sound (~300 m/s)."),
    ("Wheel 1", "The jet hits the curved blades, is turned round and leaves slowly: "
                "its speed became push on the wheel."),
    ("Chambers 2 and 3", f"The air collects at ~{ladders[0][2]:.0f} psig, then ~{ladders[0][3]:.0f} psig, and goes "
                         "through 2 and then 3 bigger nozzles onto wheels 2 and 3. Same trick, smaller steps."),
    ("Exhaust", "8 holes in the end plate let it out at ~1 atm. It is very cold."),
    ("Shaft → belt", f"All three wheels share the shaft (up to {rpm.max()/1000:.1f}k rpm). A 1:{1/d.gear:.1f} belt "
                          f"brings the Baldor to ~{grpm.max():.0f} rpm into a {d.load:.0f} Ω load."),
]
import textwrap
y = 0.98
for head, body in steps:
    ax.text(0.0, y, head, fontsize=11.5, fontweight="bold", color=BLUE, va="top", transform=ax.transAxes)
    lines = textwrap.fill(body, 62)
    ax.text(0.30, y, lines, fontsize=10.3, va="top", transform=ax.transAxes)
    y -= 0.075 * len(lines.splitlines()) + 0.04
ax.text(0.0, y - 0.02, textwrap.fill("Why three wheels: one wheel would need ~250 m/s blade speed to use a 500 m/s jet — too fast for "
                  "plastic. Splitting the pressure into 3 steps keeps each jet ~300 m/s, matched to 90 m/s blades.", 95),
        fontsize=10, color="#444", style="italic", va="top", transform=ax.transAxes)

fig.savefig("cad_full/views/7_how_it_works.png", dpi=110, bbox_inches="tight")
print([[round(v) for v in lad] for lad in ladders])
