"""Picture of the 3-stage pressure-compounded impulse turbine (the 1-D optimum, plastic rotor)."""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle, Wedge, FancyArrowPatch

sys.path.insert(0, str(Path(__file__).parent))
from cascade_cfd import Blade, outline

OUT = Path(__file__).parent / "rateau3_concept.png"
D, H, TD = 155.0, 8.0, 6.0          # mm: mean diameter, blade height, disk thickness
R_TIP = D / 2 + H / 2
STAGES = [  # name, inlet psig -> outlet psig (start of run), throat mm2, nozzles, jet m/s
    ("Stage 1 (high pressure)", 107, 44, 13.9, 2, 291),
    ("Stage 2 (middle)", 44, 16, 24.8, 3, 282),
    ("Stage 3 (low pressure)", 16, 0, 44.4, 5, 217),
]
COLORS = ["#c0392b", "#e67e22", "#f1c40f"]
fig = plt.figure(figsize=(17, 12))
fig.suptitle("3-stage pressure-compounded impulse turbine: 1-D optimum for the 225 psi blowdown\n"
             "~900 W average / ~1430 W best 1 s into the load (model, before CFD calibration)",
             fontsize=14, weight="bold")

# ---------------------------------------------------------------- 1. side section
ax = fig.add_axes([0.01, 0.42, 0.50, 0.48])
ax.set_title("Side section (half above the shaft), mm", fontsize=11)
gap, wall = 7.0, 4.0
x = 20.0
ax.add_patch(Rectangle((-10, -6), 175, 12, color="0.35"))
ax.text(-10, -17, "shaft Ø12, two ball bearings", fontsize=9)
ax.add_patch(Rectangle((0, 8), 4, R_TIP - 4, color="0.55"))
ax.annotate("air in from the 1/4\" hose\n(plenum ~107 psig at the start)", xy=(4, R_TIP - 2),
            xytext=(-62, R_TIP + 16), arrowprops=dict(arrowstyle="->", lw=2, color="tab:blue"),
            fontsize=9, color="tab:blue")
xs = []
for i, (name, pin, pout, at, nn, cj) in enumerate(STAGES):
    nz = x                                                     # diaphragm carrying the nozzles
    ax.add_patch(Rectangle((nz, 8), wall, D / 2 - H / 2 - 8, color="0.6"))
    ax.add_patch(Rectangle((nz, D / 2 + H / 2 + 0.5), wall, R_TIP + 4 - (D / 2 + H / 2 + 0.5), color="0.6"))
    ax.add_patch(Polygon([(nz, D / 2 - H / 2 + 0.8), (nz + wall, D / 2 - 1.2), (nz + wall, D / 2 + 1.2),
                          (nz, D / 2 + H / 2 - 0.8)], color=COLORS[i]))
    dx = nz + wall + 1.0                                       # rotor disk with its blade row
    ax.add_patch(Rectangle((dx, 6), TD, D / 2 - H / 2 - 6, color="#5d6d7e"))
    ax.add_patch(Rectangle((dx - 1, D / 2 - H / 2), TD + 2, H, color="#2e86c1"))
    ax.text(dx + TD / 2, R_TIP + 9, f"Stage {i + 1}\n{pin}→{pout}\npsig", ha="center", fontsize=8.5)
    xs.append(dx)
    x = dx + TD + gap
ax.add_patch(Rectangle((0, R_TIP + 4), x + 5, 3, color="0.55"))
ax.annotate("exhaust\n(cold, about -60 °C)", xy=(x + 3, D / 2), xytext=(x + 14, D / 2 + 16),
            arrowprops=dict(arrowstyle="->", lw=2, color="tab:cyan"), fontsize=9, color="tab:cyan")
ax.add_patch(Rectangle((x + 12, -14), 8, 28, color="#7d3c98"))
ax.text(x + 24, -28, "pulley, belt 1:5.4\nto the Baldor 2 hp\n(~2000 rpm)", fontsize=9, color="#7d3c98")
ax.plot([-15, x + 30], [0, 0], "k-.", lw=0.8)
ax.annotate("printed rotor disks (dark), Ø171 at the tip\n3 disks keyed on one shaft", xy=(xs[2] + TD, 40),
            xytext=(x + 8, 35), arrowprops=dict(arrowstyle="->", color="#2e4053"), fontsize=9, color="#2e4053")
ax.text(5, 40, "nozzle\ndiaphragms\n(grey)", fontsize=8.5, color="0.3")
ax.set_xlim(-70, x + 75); ax.set_ylim(-40, R_TIP + 34); ax.set_aspect("equal"); ax.axis("off")

# ---------------------------------------------------------------- 2. front view
ax3 = fig.add_axes([0.50, 0.44, 0.24, 0.44])
ax3.set_title("Front view of one stage: partial admission", fontsize=11)
ax3.add_patch(Circle((0, 0), R_TIP, color="#d6eaf8"))
ax3.add_patch(Circle((0, 0), D / 2 - H / 2, color="#aab7b8"))
ax3.add_patch(Circle((0, 0), 6, color="0.3"))
for k in range(80):
    a = 2 * math.pi * k / 80
    ax3.plot([(D / 2 - H / 2) * math.cos(a), R_TIP * math.cos(a)],
             [(D / 2 - H / 2) * math.sin(a), R_TIP * math.sin(a)], color="#2e86c1", lw=0.8)
for ang in (80, 100):
    ax3.add_patch(Wedge((0, 0), R_TIP + 3, ang - 2.5, ang + 2.5, width=H + 5, color="#c0392b"))
ax3.text(0, R_TIP + 10, "the stage-1 nozzles cover\nonly a few % of the ring", ha="center", fontsize=9, color="#c0392b")
ax3.text(0, -12, "~80 printed blades,\n8 mm tall, 8 mm wide", ha="center", va="top", fontsize=9)
ax3.set_xlim(-95, 95); ax3.set_ylim(-95, 110); ax3.set_aspect("equal"); ax3.axis("off")

# ---------------------------------------------------------------- 3. unwrapped mean radius
ax2 = fig.add_axes([0.03, 0.02, 0.94, 0.36])
ax2.set_title("Unwrapped at the mean radius, looking in through the casing. Air flows left to right; "
              "the nozzles (colour) aim it sideways and the rotor blades (blue, moving up) take its swirl",
              fontsize=11)
b = Blade(metal=25, pitch=0.006)
o = outline(b) * 1e3
t = np.linspace(0, 1, 30)
ang = np.radians(72 * t ** 1.5)                 # nozzle vane: axial at entry, 18 deg to the wheel at exit
vx, vy = np.cumsum(np.cos(ang)) / 30 * 10, np.cumsum(np.sin(ang)) / 30 * 10
x0 = 0.0
for i, (name, pin, pout, at, nn, cj) in enumerate(STAGES):
    for k in range(-1, 3):
        ax2.plot(x0 + vx, vy + k * 7 - 6, color=COLORS[i], lw=4, solid_capstyle="round")
    rx = x0 + 14
    for k in range(-3, 4):
        ax2.fill(o[:, 0] + rx, o[:, 1] + k * 6 - 1, color="#2e86c1")
    ax2.add_patch(FancyArrowPatch((x0 - 6, -1), (x0 + 1, -1), arrowstyle="-|>", mutation_scale=12, color="k"))
    ax2.add_patch(FancyArrowPatch((x0 + 9, 1), (rx + 1, 8), arrowstyle="-|>", mutation_scale=12, color="k"))
    ax2.add_patch(FancyArrowPatch((rx + 8.5, 2), (rx + 15, -1), arrowstyle="-|>", mutation_scale=12, color="0.45"))
    ax2.text(x0 + 10, -23, f"{name}\n{pin} → {pout} psig\njet ~{cj} m/s, {nn} nozzles\n"
             f"throats {at:.0f} mm² in total", ha="center", va="top", fontsize=9)
    x0 += 36
ax2.annotate("", xy=(x0 + 2, 14), xytext=(x0 + 2, 0), arrowprops=dict(arrowstyle="-|>", lw=2.5, color="#2e86c1"))
ax2.text(x0 + 4, 6, "blade motion\n90 m/s", color="#2e86c1", fontsize=9, va="center")
ax2.set_xlim(-10, x0 + 18); ax2.set_ylim(-42, 22); ax2.set_aspect("equal"); ax2.axis("off")

# ---------------------------------------------------------------- notes
fig.text(0.755, 0.46,
         "Key numbers (1-D optimum, start of the run)\n"
         "• Mean blade dia 155 mm, ~11,000 rpm,\n   blade speed 90 m/s\n"
         "• Each stage drops the pressure ~2:1, so\n   the nozzles are simple convergent ones\n"
         "• Air ~27 g/s at the start; the tank falls\n   225 → ~82 psig in 30 s\n"
         "• Load 13.7 Ω, ~10 A peak\n"
         "• Relative Mach at the blades only ~0.5–0.7\n   (subsonic): why 3 stages beat 1 or 2\n\n"
         "Not final: blade, nozzle and admission\n"
         "sizes are being set with the CFD now.", fontsize=10, va="bottom",
         bbox=dict(boxstyle="round", fc="#fdfefe", ec="0.6"))
fig.savefig(OUT, dpi=110)
print(OUT)
