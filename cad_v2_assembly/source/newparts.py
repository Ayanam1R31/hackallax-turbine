"""New parts for the Hackallax 3-stage turbine + assembly manifest (collapsed + exploded).
Frame (matches the turbine STEP): mm, +x = flow / shaft axis, +y = up, generator axis at (y=0, z=+250).
"""
import math, os, re
import numpy as np
import cadquery as cq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "newparts")
os.makedirs(OUT, exist_ok=True)
SWDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "solidworks")  # where the SLDPRT/SLDASM live
GAP = 25.4  # 1 inch explode gap

def yz(x0):
    """Workplane in the Y-Z plane at x = x0, extruding toward +x (local x = global Y, local y = global Z)."""
    return cq.Workplane("YZ", origin=(x0, 0, 0))

def cyl(x0, L, r, y=0.0, z=0.0):
    return yz(x0).center(y, z).circle(r).extrude(L)

# ---------------- belt drive geometry ----------------
PITCH = 5.0
def htd(n):
    pd = n * PITCH / math.pi
    return pd, pd - 1.144  # pitch dia, OD (HTD 5M pitch-line differential)

PD15, OD15 = htd(15)
PD96, OD96 = htd(96)
CD = 250.0                     # centre distance (>=250 for >=6 teeth in mesh on 15T)
GZ = CD                        # generator axis at z = +250
X_FL1, X_T0, X_T1, X_FL2 = 84.0, 85.5, 112.5, 114.0   # flange / teeth / flange along x
BELT_X0, BELT_W = 86.5, 25.0

def toothed(od, n, zc, flange_d, bore=None):
    body = cyl(X_T0, X_T1 - X_T0, od / 2, 0, zc)
    groove_r = 1.6
    for i in range(n):
        a = 2 * math.pi * i / n
        gy, gz = (od / 2 + 0.25) * math.cos(a), zc + (od / 2 + 0.25) * math.sin(a)
        body = body.cut(cyl(X_T0 - 0.1, X_T1 - X_T0 + 0.2, groove_r, gy, gz))
    body = body.union(cyl(X_FL1, X_T0 - X_FL1, flange_d / 2, 0, zc)).union(cyl(X_T1, X_FL2 - X_T1, flange_d / 2, 0, zc))
    if bore:
        body = body.cut(cyl(X_FL1 - 1, X_FL2 - X_FL1 + 2, bore / 2, 0, zc))
    return body

# 15T on the turbine shaft (Ø12 bore, set screw in a flange hub on the shaft D-flat side)
p15 = toothed(OD15, 15, 0.0, 30.0, bore=12.0)

# 96T on the dyno, with the official Parallax female spline socket on the +x face
p96 = toothed(OD96, 96, GZ, 158.0)
BOSS_X0, BOSS_X1 = X_FL2, 122.0
p96 = p96.union(cyl(BOSS_X0, BOSS_X1 - BOSS_X0, 28.0, 0, GZ))
for i in range(6):  # lightening holes
    a = 2 * math.pi * (i + 0.5) / 6
    p96 = p96.cut(cyl(X_FL1 - 1, X_FL2 - X_FL1 + 2, 14.0, 48 * math.cos(a), GZ + 48 * math.sin(a)))
SOCK_DEPTH = 32.0
sock0 = BOSS_X1 - SOCK_DEPTH
# socket = Ø28.5 bore + 6 slots 7.5 wide out to Ø32.5 (spec table: 0.25 mm clearance per face)
sock = cyl(sock0, SOCK_DEPTH + 1, 28.5 / 2, 0, GZ)
for i in range(6):
    a = 60.0 * i
    slot = (yz(sock0).center(0, GZ).transformed(rotate=(0, 0, a))
            .center(8.125, 0).rect(16.25, 7.5).extrude(SOCK_DEPTH + 1))
    slot = slot.intersect(cyl(sock0, SOCK_DEPTH + 1, 32.5 / 2, 0, GZ))
    sock = sock.union(slot)
p96 = p96.cut(sock)

# Parallax male spline hub (REFERENCE ONLY, provided by Parallax): Ø28 root + 6 teeth 7.0 wide to Ø32, 33 long, tip toward -x
HUB_TIP = sock0 + 0.0
hub = cyl(HUB_TIP, 33.0, 28.0 / 2, 0, GZ)
for i in range(6):
    a = 60.0 * i
    t = (yz(HUB_TIP).center(0, GZ).transformed(rotate=(0, 0, a)).center(14.5, 0).rect(5.0, 7.0).extrude(33.0))
    hub = hub.union(t.intersect(cyl(HUB_TIP, 33.0, 16.0, 0, GZ)))
hub = hub.union(cyl(HUB_TIP + 33.0, 4.0, 30.0, 0, GZ))   # stub of the mount face, just to show where the motor starts

# Belt (visual): band between hulls of the two pulley ODs
def hull_pts(r1, r2, n=360):
    pts = []
    for (cy, cz, r) in ((0.0, 0.0, r1), (0.0, GZ, r2)):
        for k in range(n):
            a = 2 * math.pi * k / n
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    pts = sorted(set((round(p[0], 4), round(p[1], 4)) for p in pts))
    def cross(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def hull_solid(x0, L, r1, r2):
    return yz(x0).polyline(hull_pts(r1, r2)).close().extrude(L)

BT = 3.6
belt = hull_solid(BELT_X0, BELT_W, OD15 / 2 + BT, OD96 / 2 + BT).cut(hull_solid(BELT_X0 - 1, BELT_W + 2, OD15 / 2, OD96 / 2))

# Belt guard: 2 mm wall 8 mm off the belt, plus an outer cover with a Ø64 hole for the dyno hub boss
G_IN, G_T = 8.0, 2.0
GX0, GX1 = 84.0, 120.0
r1i, r2i = OD15 / 2 + BT + G_IN, OD96 / 2 + BT + G_IN
guard = hull_solid(GX0, GX1 - GX0, r1i + G_T, r2i + G_T).cut(hull_solid(GX0 - 1, GX1 - GX0 + 2, r1i, r2i))
cover = hull_solid(GX1 - G_T, G_T, r1i + G_T, r2i + G_T).cut(cyl(GX1 - G_T - 1, G_T + 2, 32.0, 0, GZ))
guard = guard.union(cover)

# ---------------- exhaust deflector ----------------
DX0, DX1 = 76.5, 82.5
defl = cyl(DX0, DX1 - DX0, 92.0).cut(cyl(DX0 - 1, 8, 22.0))
defl = defl.cut(cyl(DX0 - 1, 1 + 4.0, 88.0).cut(cyl(DX0 - 2, 8, 64.0)))           # 4 mm plenum over the 8 exhaust holes (r 70–82)
win = (yz(DX0 - 1).polyline([(0, 0), (120 * math.sin(math.radians(60)), -120 * math.cos(math.radians(60))),
                              (0, -140), (-120 * math.sin(math.radians(60)), -120 * math.cos(math.radians(60)))]).close().extrude(1 + 4.0))
defl = defl.cut(win.intersect(cyl(DX0 - 2, 8, 95.0).cut(cyl(DX0 - 3, 10, 85.0))))  # exit window in the rim, centred on -z, away from the belt
RODS = [(106.2, 44.0), (106.2, -44.0), (44.0, 106.2), (-44.0, 106.2), (-44.0, -106.2), (44.0, -106.2), (-106.2, 44.0), (-106.2, -44.0)]
EARS = [(106.2, 44.0), (106.2, -44.0)]
for (ry, rz) in EARS:
    a = math.atan2(rz, ry)
    ear = (yz(DX0).transformed(rotate=(0, 0, math.degrees(a))).center(103.0, 0).rect(36.0, 18.0).extrude(DX1 - DX0))
    defl = defl.union(ear).cut(cyl(DX0 - 1, 10, 4.25, ry, rz))

# ---------------- stand: two feet on the lower tie rods + slotted base plate ----------------
LOWER = [(-106.2, 44.0), (-106.2, -44.0)]
def foot(x_web0, toward):
    web = yz(x_web0).center(-115.0, 0).rect(40.0, 140.0).extrude(8.0)       # y -135..-95, z -70..70
    for (ry, rz) in LOWER:
        web = web.cut(cyl(x_web0 - 1, 10, 4.25, ry, rz))
    fx0 = x_web0 + 8.0 if toward > 0 else x_web0 - 40.0
    if toward > 0: fx0 = x_web0
    flange = cq.Workplane("XY").box(48.0, 8.0, 140.0, centered=(False, False, True)).translate((x_web0 if toward > 0 else x_web0 - 40.0, -143.0, 0))
    f = web.union(flange)
    xm = (x_web0 + 28.0) if toward > 0 else (x_web0 - 20.0)
    for zz in (-50.0, 50.0):
        f = f.cut(cq.Workplane("XZ", origin=(0, -145.0, 0)).center(xm, zz).circle(3.3).extrude(20.0, both=True))
    # gusset
    g = (cq.Workplane("XY", origin=(0, 0, -4.0)).polyline(
        [(x_web0 + (8.0 if toward > 0 else 0.0), -135.0), (x_web0 + (8.0 if toward > 0 else 0.0) + toward * 30.0, -135.0),
         (x_web0 + (8.0 if toward > 0 else 0.0), -100.0)]).close().extrude(8.0))
    return f.union(g), xm

foot_in, xm_in = foot(-23.0, -1)
foot_ex, xm_ex = foot(76.5, +1)
base = cq.Workplane("XY").box(230.0, 12.0, 240.0, centered=(False, False, True)).translate((-90.0, -155.0, 0))
for xm in (xm_in, xm_ex):
    for zz in (-50.0, 50.0):
        base = base.cut(cq.Workplane("XZ", origin=(0, -149.0, 0)).center(xm, zz).circle(2.5).extrude(20.0, both=True))   # M6 tap drill Ø5
for xs in (-75.0, 125.0):
    for zs in (-95.0, 95.0):
        base = base.cut(cq.Workplane("XZ", origin=(0, -149.0, 0)).center(xs, zs).slot2D(40.0, 9.0, angle=90).extrude(20.0, both=True))  # bench slots along z = belt tension

# ---------------- tie rod + nut (single parts, placed as instances) ----------------
ROD_L = 125.0
rod = cyl(0.0, ROD_L, 4.0)
ROD_S = 116.0   # the two rods beside the belt path stop at x=85 so they clear the belt plane (x 86.5)
rod_s = cyl(0.0, ROD_S, 4.0)
nut = yz(0.0).polygon(6, 13.0 / math.cos(math.radians(30))).extrude(6.5).cut(cyl(-1, 9, 4.0))

parts = {
    "TRB_pulley_15T_HTD5M": p15,
    "TRB_pulley_96T_HTD5M_spline_socket": p96,
    "TRB_belt_HTD5M_25w_REF": belt,
    "TRB_belt_guard": guard,
    "TRB_exhaust_deflector": defl,
    "TRB_foot_inlet": foot_in,
    "TRB_foot_exhaust": foot_ex,
    "TRB_base_plate": base,
    "TRB_tie_rod_M8x125": rod,
    "TRB_tie_rod_M8x116": rod_s,
    "TRB_nut_M8": nut,
    "REF_parallax_spline_hub": hub,
}
bbx = {}
for n, s in parts.items():
    v = s.val()
    if not v.isValid():
        print("INVALID", n)
    cq.exporters.export(s, os.path.join(OUT, n + ".step"))
    bb = v.BoundingBox()
    bbx[n] = (bb.xmin, bb.xmax)
    print("%-38s vol %10.0f mm3  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (n, v.Volume(), bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))

# ---------------- manifest ----------------
# existing parts' x extents (from the SolidWorks import dump)
EX = {"inlet_plate_stage1_nozzles": (-15, 0), "plenum_cover": (-27, -15), "exhaust_plate": (61.5, 76.5),
      "diaphragm_stage2": (12.5, 24.5), "diaphragm_stage3": (37, 49), "casing_ring_1": (-1, 13.5), "casing_ring_2": (23.5, 38),
      "casing_ring_3": (48, 62.5), "nozzle_block_stage1": (-12, 0), "nozzle_block_stage2_A": (12.5, 24.5), "nozzle_block_stage2_B": (12.5, 24.5),
      "nozzle_block_stage3_A": (37, 49), "nozzle_block_stage3_B": (37, 49), "nozzle_block_stage3_C": (37, 49),
      "rotor_1": (1.1, 9.9), "rotor_2": (25.6, 34.4), "rotor_3": (50.1, 58.9), "spacer_0": (0, 2), "spacer_1": (9, 26.5),
      "spacer_2": (33.5, 51), "spacer_3": (58, 61.5), "shaft_12h6": (-8, 116.5), "bearing_6001_inlet": (-8, 0),
      "bearing_6001_exhaust": (61.5, 69.5), "lip_seal_TC16x24x5_diaphragm2": (12.5, 17.5), "lip_seal_TC16x24x5_diaphragm3": (37, 42)}

comps = []   # (compName, file, tx,ty,tz, xmin, xmax)
for k, (a, b) in EX.items():
    comps.append(("TRB_" + k, os.path.join(SWDIR, "TRB_" + k + ".SLDPRT"), 0, 0, 0, a, b))
for n in parts:
    if n in ("TRB_tie_rod_M8x125", "TRB_tie_rod_M8x116", "TRB_nut_M8"):
        continue
    comps.append((n, os.path.join(SWDIR, n + ".SLDPRT"), 0, 0, 0, bbx[n][0], bbx[n][1]))
# rods + nuts
ROD_X0 = -31.0
nut_in_face = {r: (-23.0 if r in LOWER else -15.0) for r in RODS}
nut_ex_face = {}
for r in RODS:
    nut_ex_face[r] = 84.5 if r in LOWER else (82.5 if r in EARS else 76.5)
for i, (ry, rz) in enumerate(RODS):
    short = (rz == 106.2)
    comps.append(("TRB_tie_rod_%d" % (i + 1), os.path.join(SWDIR, "TRB_tie_rod_M8x116.SLDPRT" if short else "TRB_tie_rod_M8x125.SLDPRT"),
                  ROD_X0, ry, rz, ROD_X0, ROD_X0 + (ROD_S if short else ROD_L)))
    comps.append(("TRB_nut_in_%d" % (i + 1), os.path.join(SWDIR, "TRB_nut_M8.SLDPRT"), nut_in_face[(ry, rz)] - 6.5, ry, rz,
                  nut_in_face[(ry, rz)] - 6.5, nut_in_face[(ry, rz)]))
    comps.append(("TRB_nut_ex_%d" % (i + 1), os.path.join(SWDIR, "TRB_nut_M8.SLDPRT"), nut_ex_face[(ry, rz)], ry, rz,
                  nut_ex_face[(ry, rz)], nut_ex_face[(ry, rz)] + 6.5))

byname = {c[0]: c for c in comps}
nuts_in = [c[0] for c in comps if c[0].startswith("TRB_nut_in_")]
nuts_ex = [c[0] for c in comps if c[0].startswith("TRB_nut_ex_")]
rods = [c[0] for c in comps if c[0].startswith("TRB_tie_rod_")]
STACK = [
    nuts_in,
    ["TRB_foot_inlet", "TRB_plenum_cover"],
    ["TRB_nozzle_block_stage1"],
    ["TRB_inlet_plate_stage1_nozzles"],
    ["TRB_bearing_6001_inlet"],
    ["TRB_spacer_0"],
    ["TRB_casing_ring_1"],
    ["TRB_rotor_1"],
    ["TRB_spacer_1"],
    ["TRB_nozzle_block_stage2_A", "TRB_nozzle_block_stage2_B", "TRB_lip_seal_TC16x24x5_diaphragm2"],
    ["TRB_diaphragm_stage2"],
    ["TRB_casing_ring_2"],
    ["TRB_rotor_2"],
    ["TRB_spacer_2"],
    ["TRB_nozzle_block_stage3_A", "TRB_nozzle_block_stage3_B", "TRB_nozzle_block_stage3_C", "TRB_lip_seal_TC16x24x5_diaphragm3"],
    ["TRB_diaphragm_stage3"],
    ["TRB_casing_ring_3"],
    ["TRB_rotor_3"],
    ["TRB_spacer_3"],
    ["TRB_bearing_6001_exhaust"],
    ["TRB_exhaust_plate"],
    ["TRB_exhaust_deflector", "TRB_foot_exhaust"],
    nuts_ex,
    ["TRB_pulley_15T_HTD5M"],
    ["TRB_belt_HTD5M_25w_REF"],
    ["TRB_pulley_96T_HTD5M_spline_socket"],
    ["REF_parallax_spline_hub"],
    ["TRB_belt_guard"],
]
shift = {}
prev_max = None
for grp in STACK:
    gmin = min(byname[n][5] for n in grp); gmax = max(byname[n][6] for n in grp)
    s = 0.0 if prev_max is None else (prev_max + GAP - gmin)
    for n in grp: shift[n] = (s, 0.0, 0.0)
    prev_max = gmax + s
first_min = min(byname[n][5] + shift[n][0] for n in STACK[0])
# shaft + rods pulled out upstream, 1" clear of everything
shaft = byname["TRB_shaft_12h6"]
s_sh = first_min - GAP - shaft[6]
shift["TRB_shaft_12h6"] = (s_sh, 0.0, 0.0)
for n in rods:
    shift[n] = (first_min - GAP - (byname[n][6]), 0.0, 0.0)
shift["TRB_base_plate"] = (0.0, -2 * GAP, 0.0)
missing = [c[0] for c in comps if c[0] not in shift]
assert not missing, missing

with open(os.path.join(OUT, "manifest.tsv"), "w") as f:
    for (n, path, tx, ty, tz, a, b) in comps:
        ex = shift[n]
        f.write("%s\t%s\t%.4f\t%.4f\t%.4f\t%.4f\t%.4f\t%.4f\n" % (n, path, tx, ty, tz, tx + ex[0], ty + ex[1], tz + ex[2]))
print("manifest rows", len(comps), "exploded x span %.0f..%.0f" % (min(byname[c[0]][5] + shift[c[0]][0] for c in comps), max(byname[c[0]][6] + shift[c[0]][0] for c in comps)))
