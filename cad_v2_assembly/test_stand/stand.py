"""Printed test stand: saddle cradle under the four Ø250 plate rims + two bolt-down caps over the inlet and exhaust plates.
Assembly frame = turbine frame (mm, +x shaft/flow, +y up). The tie-rod nuts stay on the aluminium plates (not clamped through plastic).
"""
import os, math
import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_STL = os.path.join(HERE, "stl")
os.makedirs(OUT_STL, exist_ok=True)
os.makedirs(os.path.join(HERE, "stand_step"), exist_ok=True)

R_SEAT = 125.5            # plate OD 250 + 0.5 radial clearance (line with 1 mm rubber/foam tape)
X0, X1 = -15.0, 76.5      # inlet plate outer face -> exhaust plate outer face
Y_BOT, Y_TOP = -145.0, -40.0
ZW = 145.0                # half-width of the cradle body
FL_X0, FL_X1, FL_Z, FL_T = -45.0, 115.0, 150.0, 10.0   # base flange
BOLT_Z = 132.0            # cap bolt positions (z = ±132)

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def xcyl(x0, L, r, y=0.0, z=0.0):
    return cq.Workplane("YZ", origin=(x0, 0, 0)).center(y, z).circle(r).extrude(L)

# ---- cradle ----
body = box(X0, X1, Y_BOT, Y_TOP, -ZW, ZW).cut(xcyl(X0 - 1, X1 - X0 + 2, R_SEAT))
flange = box(FL_X0, FL_X1, Y_BOT, Y_BOT + FL_T, -FL_Z, FL_Z)
cradle = body.union(flange)
# lightening windows through x in each wall (keeps >= 8 mm under the seat and a solid bolt column at |z| >= 120)
for s in (1, -1):
    pts = [(-127.0, s * 72.0), (-127.0, s * 116.0), (-74.0, s * 116.0), (-112.0, s * 72.0)]   # (y, z) on the YZ plane
    win = cq.Workplane("YZ", origin=(X0 - 1, 0, 0)).polyline(pts).close().extrude(X1 - X0 + 2)
    cradle = cradle.cut(win)
# pilot holes for the cap bolts: Ø5.2 x 25 deep (M6 heat-set insert, or tap / self-tap)
CAP_X = {"inlet": (-15.0, 0.0), "exhaust": (61.5, 76.5)}
for (a, b) in CAP_X.values():
    xm = (a + b) / 2
    for zz in (BOLT_Z, -BOLT_Z):
        cradle = cradle.cut(cq.Workplane("XZ", origin=(0, Y_TOP + 0.1, 0)).center(xm, -zz).circle(2.6).extrude(25.0))
# bench slots in the flange corners (9 wide, 40 long, along z) and along x for pulley-plane alignment
for xs in (-32.0, 102.0):
    for zs in (-122.0, 122.0):
        cradle = cradle.cut(cq.Workplane("XZ", origin=(0, Y_BOT - 1, 0)).center(xs, -zs).slot2D(30.0, 9.0, angle=90).extrude(-(FL_T + 2)))
# ---- caps (one per end plate) ----
def cap(a, b):
    ring = xcyl(a, b - a, 140.0).cut(xcyl(a - 1, b - a + 2, R_SEAT))
    ring = ring.intersect(box(a - 1, b + 1, Y_TOP, 200, -200, 200))
    for s in (1, -1):
        ear = box(a, b, Y_TOP, Y_TOP + 15.0, *(sorted((s * 119.0, s * ZW)))).cut(xcyl(a - 1, b - a + 2, R_SEAT))
        ring = ring.union(ear)
    xm = (a + b) / 2
    for zz in (BOLT_Z, -BOLT_Z):
        ring = ring.cut(cq.Workplane("XZ", origin=(0, Y_TOP - 1, 0)).center(xm, -zz).circle(3.3).extrude(-20.0))
    return ring

cap_in = cap(*CAP_X["inlet"])
cap_ex = cap(*CAP_X["exhaust"])

parts = {"STAND_cradle": cradle, "STAND_cap_inlet": cap_in, "STAND_cap_exhaust": cap_ex}
for n, p in parts.items():
    v = p.val()
    bb = v.BoundingBox()
    print("%-18s valid %s vol %8.0f mm3  x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (n, v.isValid(), v.Volume(), bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
    cq.exporters.export(p, os.path.join(HERE, "stand_step", n + ".step"))

# ---- interference check against the turbine housing, rods, nuts, deflector ----
CNC = os.path.join(HERE, "..", "..", "cad_full", "cnc") + os.sep
NP = os.path.join(HERE, "..", "step", "new_parts")
others = {}
for n in ["inlet_plate_stage1_nozzles", "diaphragm_stage2", "diaphragm_stage3", "exhaust_plate", "plenum_cover", "casing_ring"]:
    others[n] = cq.importers.importStep(CNC + n + ".step").val()
others["deflector"] = cq.importers.importStep(os.path.join(NP, "TRB_exhaust_deflector.step")).val()
rod = cq.importers.importStep(os.path.join(NP, "TRB_tie_rod_M8x125.step")).val()
nut = cq.importers.importStep(os.path.join(NP, "TRB_nut_M8.step")).val()
for row in open(os.path.join(NP, "manifest.tsv")):
    p = row.split("\t")
    if p[0].startswith("TRB_tie_rod_"): others[p[0]] = rod.translate(cq.Vector(*map(float, p[2:5])))
    if p[0].startswith("TRB_nut_in") or p[0].startswith("TRB_nut_ex"):
        tx, ty, tz = map(float, p[2:5])
        # without the v2 feet the lower-rod nuts sit directly on the plates
        if abs(ty + 106.2) < 0.1:
            tx = -21.5 if p[0].startswith("TRB_nut_in") else 76.5
        others[p[0]] = nut.translate(cq.Vector(tx, ty, tz))
bad = 0
for n, p in parts.items():
    for m, o in others.items():
        try:
            v = p.val().intersect(o).Volume()
        except Exception:
            v = -1
        if abs(v) > 0.5:
            print("INTERFERE", n, m, round(v, 1)); bad += 1
print("interferences:", bad)

# ---- STLs laid flat for printing ----
# cradle: flange down (y -> z up), origin on the bed
c_print = cradle.rotate((0, 0, 0), (1, 0, 0), 90)       # y -> z
bb = c_print.val().BoundingBox(); c_print = c_print.translate((-bb.xmin, -bb.ymin, -bb.zmin))
cq.exporters.export(c_print, os.path.join(OUT_STL, "STAND_cradle_x1.stl"), tolerance=0.05, angularTolerance=0.1)
for n, p in (("STAND_cap_inlet_x1", cap_in), ("STAND_cap_exhaust_x1", cap_ex)):
    q = p.rotate((0, 0, 0), (0, 1, 0), 90)               # x (thickness) -> z up, arc flat on the bed
    bb = q.val().BoundingBox(); q = q.translate((-bb.xmin, -bb.ymin, -bb.zmin))
    cq.exporters.export(q, os.path.join(OUT_STL, n + ".stl"), tolerance=0.05, angularTolerance=0.1)
    bbq = q.val().BoundingBox()
    print(n, "print bbox %.0f x %.0f x %.0f" % (bbq.xlen, bbq.ylen, bbq.zlen))
bbc = c_print.val().BoundingBox()
print("cradle print bbox %.0f x %.0f x %.0f" % (bbc.xlen, bbc.ylen, bbc.zlen))
