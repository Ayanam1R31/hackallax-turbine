"""Housing concept for the 3-stage turbine: section through the axis + inlet-end view (mm)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon

OUT = Path(__file__).parent / "housing_concept.png"
AL, ROT, SEAL, STEEL = "#aab7b8", "#2e86c1", "#e74c3c", "#566573"
R_RING_I, R_RING_O, R_PLATE, R_ROD = 95, 105, 120, 112
R_ROOT, R_TIP, R_MEAN = 73.55, 81.55, 77.55

fig = plt.figure(figsize=(18, 10))
fig.suptitle("Turbine housing concept: hose → small inlet plenum → 3 stages → exhaust (section through the shaft)",
             fontsize=14, weight="bold")
ax = fig.add_axes([0.01, 0.22, 0.64, 0.70])


def rect(x0, x1, r0, r1, c, both=True, **kw):
    ax.add_patch(Rectangle((x0, r0), x1 - x0, r1 - r0, color=c, **kw))
    if both:
        ax.add_patch(Rectangle((x0, -r1), x1 - x0, r1 - r0, color=c, **kw))


def rotor(x0):
    rect(x0 - 1.0, x0 + 9.0, 6, 15, ROT)                 # hub (keyed to the shaft)
    rect(x0 + 1.5, x0 + 6.5, 15, R_ROOT - 3.5, ROT)      # web
    rect(x0, x0 + 8, R_ROOT - 4, R_ROOT, ROT)            # rim
    rect(x0, x0 + 8, R_ROOT, R_TIP, "#85c1e9")           # blades
    rect(x0, x0 + 8, R_TIP, R_TIP + 1.2, ROT)            # shroud


def nozzle_hole(x0, x1, w):
    ax.add_patch(Rectangle((x0, R_MEAN - w / 2), x1 - x0, w, color="white"))


# --- inlet end plate = stage-1 nozzle plate, with the plenum pocket and cover
rect(-15, 0, 14, R_PLATE, AL)
rect(-15, -8, 0, 14, AL)                                   # blind bearing pocket floor (no shaft exits here)
rect(-8, 0, 6, 14, STEEL)                                  # bearing 6001
ax.add_patch(Rectangle((-15, R_MEAN - 9), 10, 18, color="#fdebd0"))       # plenum pocket (top only)
nozzle_hole(-5.5, 0, 3.0)
rect(-25, -15, R_MEAN - 16, R_MEAN + 16, "#7f8c8d", both=False)          # bolted cover
ax.add_patch(Rectangle((-48, R_MEAN - 5), 23, 10, color="#d4ac0d"))      # 1/4 NPT nipple + QD
ax.add_patch(Rectangle((-58, R_MEAN - 3.2), 10, 6.4, color="#555"))     # hose
ax.add_patch(FancyArrowPatch((-75, R_MEAN), (-50, R_MEAN), arrowstyle="-|>", mutation_scale=22, lw=3, color="tab:blue"))
ax.text(-128, R_MEAN + 22, "1/4\" hose + quick-disconnect\nscrewed into a 1/4 NPT port\nin the plenum cover",
        fontsize=10, color="tab:blue")
ax.annotate("inlet plenum: a small pocket only over\nthe stage-1 nozzles (~107 psig at start,\n225 psig if anything ices up)",
            xy=(-10, R_MEAN + 6), xytext=(-128, R_MEAN - 38), arrowprops=dict(arrowstyle="->"), fontsize=10)

# --- casing rings + diaphragms + rotors
xs = [0]
for k in range(3):
    x0 = xs[-1]
    rect(x0, x0 + 11, R_RING_I, R_RING_O, AL)            # casing ring (wheel chamber)
    rotor(x0 + 1.5)
    if k < 2:
        rect(x0 + 11, x0 + 23, 9, R_RING_O, AL)          # diaphragm (next stage's nozzles)
        nozzle_hole(x0 + 11, x0 + 23, 3.4)
        rect(x0 + 11, x0 + 15, 9, 12, SEAL)              # shaft lip seal (interstage)
        xs.append(x0 + 23)
    else:
        xs.append(x0 + 11)
x_ex = xs[-1]
# --- exhaust end plate with the bearing and the ports
rect(x_ex, x_ex + 15, 14, R_PLATE, AL)
rect(x_ex + 4, x_ex + 12, 6, 14, STEEL)                  # bearing
ax.add_patch(Rectangle((x_ex, 64), 15, 22, color="white"))
ax.add_patch(Rectangle((x_ex, -86), 15, 22, color="white"))
for s in (1, -1):
    ax.add_patch(FancyArrowPatch((x_ex - 2, s * 75), (x_ex + 32, s * 92), arrowstyle="-|>", mutation_scale=20,
                                 lw=2.5, color="tab:cyan"))
ax.text(x_ex + 36, 80, "exhaust ports: 8 × Ø12 through the end plate\n(~16 L/s of air at about -60 °C, ~1 atm)",
        fontsize=10, color="teal")
# tie rods
for s in (1, -1):
    ax.add_patch(Rectangle((-17, s * R_ROD - 4), x_ex + 34, 8, color=STEEL, alpha=0.8))
ax.text(x_ex + 22, R_ROD + 6, "8 × M8 tie rods clamp the stack\n(O-ring on every joint)", fontsize=10, color=STEEL)
# shaft + pulley
rect(-8, x_ex + 45, 0, 6, STEEL)
rect(x_ex + 22, x_ex + 40, 6, 22, "#7d3c98")
ax.text(x_ex + 28, -40, "pulley → belt 1:5.4\n→ Baldor 2 hp generator", fontsize=10, color="#7d3c98")
# jets / chamber labels
press = ["chamber 1\n~44 psig", "chamber 2\n~16 psig", "chamber 3\n~0 psig"]
for k in range(3):
    x0 = xs[k]
    ax.text(x0 + 5.5, 40, press[k], ha="center", fontsize=9, rotation=90, va="center")
for x in (xs[0] - 2, xs[1] - 2, xs[2] - 2):
    ax.add_patch(FancyArrowPatch((x - 6, R_MEAN), (x + 6, R_MEAN), arrowstyle="-|>", mutation_scale=14, color="tab:red"))
ax.annotate("rotor disks (printed), shaft-keyed", xy=(xs[2] + 4, 40), xytext=(x_ex + 36, 30),
            arrowprops=dict(arrowstyle="->", color=ROT), color=ROT, fontsize=10)
ax.annotate("nozzle diaphragms (aluminium):\nonly a few Ø3 mm holes at the top", xy=(xs[1] - 6, -55),
            xytext=(-128, -55), arrowprops=dict(arrowstyle="->"), fontsize=10)
ax.annotate("blind bearing pocket:\nno shaft seal on the high-pressure end", xy=(-6, 10), xytext=(-128, 25),
            arrowprops=dict(arrowstyle="->"), fontsize=10)
ax.annotate("shaft lip seals limit leakage\nbetween stages", xy=(xs[1] - 10, 11), xytext=(x_ex + 36, -70),
            arrowprops=dict(arrowstyle="->", color=SEAL), color=SEAL, fontsize=10)
ax.plot([-30, x_ex + 50], [0, 0], "k-.", lw=0.8)
ax.text(-128, -105, "lower half: no nozzles (the jets only cover a few % of the ring);\n"
        "air in each wheel chamber fills the whole chamber at that stage's pressure", fontsize=9, color="0.35")
ax.set_xlim(-130, x_ex + 140); ax.set_ylim(-125, 128); ax.set_aspect("equal"); ax.axis("off")
ax.text(-128, 122, f"Section (mm). Overall: Ø240 × ~{x_ex + 15 + 15:.0f} mm long + pulley", fontsize=11, weight="bold")

# --- inlet end view
ax2 = fig.add_axes([0.67, 0.38, 0.32, 0.52])
ax2.add_patch(Circle((0, 0), R_PLATE, color=AL))
import math
for k in range(8):
    a = 2 * math.pi * (k + 0.5) / 8
    ax2.add_patch(Circle((R_ROD * math.cos(a), R_ROD * math.sin(a)), 5, color=STEEL))
ax2.add_patch(Rectangle((-16, R_MEAN - 16), 32, 32, color="#7f8c8d"))
for dx in (-12, 12):
    for dy in (-12, 12):
        ax2.add_patch(Circle((dx, R_MEAN + dy), 2.2, color="0.2"))
ax2.add_patch(Circle((0, R_MEAN), 6, color="#d4ac0d"))
ax2.add_patch(Circle((0, 0), 16, color="0.65"))
ax2.text(0, R_MEAN + 24, "plenum cover, 4 × M5,\nhose fitting in the middle", ha="center", fontsize=10)
ax2.text(0, -25, "blind bearing cap\n(shaft does not come out here)", ha="center", va="top", fontsize=10)
ax2.text(0, -100, "Ø240 end plate, 8 tie rods", ha="center", fontsize=10)
ax2.set_xlim(-130, 130); ax2.set_ylim(-130, 140); ax2.set_aspect("equal"); ax2.axis("off")
ax2.set_title("Inlet end, as you'd see it", fontsize=11)

fig.text(0.02, 0.02,
         "How it works: the hose feeds a small pocket behind the stage-1 nozzles. The air is NOT spread out over the turbine face; it stays\n"
         "at high pressure until the nozzle holes, which turn the pressure into fast jets aimed at the blades. Each wheel chamber is a sealed\n"
         "can at a lower pressure; the next diaphragm's nozzles feed the next stage. The last chamber dumps out through the exhaust ports.\n\n"
         "Pressure parts must be metal (aluminium, CNC): with 44 psig in chamber 1 the inlet end plate already carries ~9 kN, and if a downstream\n"
         "nozzle ices up a chamber can rise toward the full 225 psig (~54 kN on an end plate). Rough sizing: end plates 15 mm and diaphragms 12 mm\n"
         "6061 aluminium, casing rings Ø190/Ø210, M8 tie rods. Add a pop-off relief valve (~100 psig) on chamber 1. Only the rotors are printed.",
         fontsize=10.5, va="bottom", bbox=dict(boxstyle="round", fc="#fdfefe", ec="0.6"))
fig.savefig(OUT, dpi=110)
print(OUT)
