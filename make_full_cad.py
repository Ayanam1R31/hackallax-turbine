"""Complete CAD of the 3-stage pressure-compounded impulse turbine (mm, axis = +x = flow direction).

Two variants of the housing, same rotors:
    cad_full/print/   every part printable (0.15 mm clearance on fits), STEP + STL, STLs laid flat (axis = z)
    cad_full/cnc/     housing, nozzle blocks, shaft, spacers at nominal size; 3-axis machinable features only
    cad_full/turbine_assembly.step   CNC housing + printed rotors + bearings/seals/shaft, in place

Nozzles are insert blocks: a convergent slot (rectangular, NOZ_H tall) milled into the top face of a small
block, at ALPHA to the plate face; the block drops into a stepped window in the plate and the window's
flat outer wall closes the slot. That keeps every machined feature on a 3-axis mill (no angled drilling).

    python make_full_cad.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import gmsh
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cascade_cfd import Blade, camber, thickness  # noqa: E402

# ------------------------------------------------------------------ design (1-D optimum with CFD losses)
R_MEAN = 76.22            # mean blade radius (D 152.4)
H_BLADE = 8.0
N_BLADES = 100            # pitch 4.79 mm at the mean radius
CHORD = 8.0
METAL = 30.0              # blade inlet/outlet metal angle from the wheel plane
T_EDGE = 0.8              # printable edges (2 perimeters of a 0.4 mm nozzle)
RIM, WEB, HUB_R, HUB_L = 4.0, 5.0, 15.0, 7.0
SHROUD, OVERLAP = 1.2, 0.4
SHAFT_D, FLAT = 12.0, 0.5            # D-flat depth on the shaft and in the rotor bores
ALPHA = 18.0                          # jet angle from the wheel plane
NOZ_H = 5.0                           # nozzle slot height (radial); the blades are 8 mm tall
BLOCK_L, FLANGE, FLANGE_EXP = 12.0, 2.0, 2.0
WALL, FLOOR, R_CORNER = 3.0, 5.0, 2.0
CONV, CONV_FRAC = 1.6, 0.4            # inlet width / throat width, length of the converging part
CD = 0.955                            # nozzle discharge coefficient from the nozzle CFD
STAGES = [dict(name="stage1", area=11.24 / CD, n=1),     # mm2, physical throat area, nozzles per stage
          dict(name="stage2", area=19.66 / CD, n=2),
          dict(name="stage3", area=34.38 / CD, n=3)]
BLOCK_STEP = 50.0                     # deg between nozzle blocks of one stage
PLATE_R, ROD_R, ROD_HOLE, N_ROD = 125.0, 115.0, 8.5, 8
RING_RI, RING_RO, RECESS = 95.0, 105.0, 1.0
ORING = (98.2, 101.8, 2.0)            # face groove r_in, r_out, depth below the recess floor
END_T, DIA_T, CH_L, GAP_LE = 15.0, 12.0, 12.5, 1.5
BRG = (12.0, 28.0, 8.0)               # 6001-2RS
SEAL = (16.0, 24.0, 5.0)              # TC 16x24x5 lip seal, runs on the spacer sleeve
SPACER_OD = 16.0
PORT_18NPT = 8.7                      # 11/32" tap drill
PORT_14NPT = 11.1                     # 7/16" tap drill

XE = [0.0, CH_L + DIA_T, 2 * (CH_L + DIA_T)]          # nozzle exit faces (downstream face of each nozzle plate)
LE = [x + GAP_LE for x in XE]                          # rotor blade leading edges
X_EXH = XE[2] + CH_L                                   # exhaust plate inner face
Z_TOP = R_MEAN + NOZ_H / 2


# ------------------------------------------------------------------ helpers
def ann(occ, x0, L, r0, r1):
    o = occ.addCylinder(x0, 0, 0, L, 0, 0, r1)
    if r0 <= 0:
        return [(3, o)]
    i = occ.addCylinder(x0 - 1, 0, 0, L + 2, 0, 0, r0)
    return occ.cut([(3, o)], [(3, i)])[0]


def rrect_x(occ, x0, L, y0, y1, z0, z1, r):
    """Rounded rectangle in the (y, z) plane at x0, extruded L along x."""
    s = occ.addRectangle(0, 0, 0, y1 - y0, z1 - z0, roundedRadius=r)
    occ.affineTransform([(2, s)], [0, 0, 1, x0, 1, 0, 0, y0, 0, 1, 0, z0])
    return [e for e in occ.extrude([(2, s)], L, 0, 0) if e[0] == 3]


def rot_x(occ, tags, deg):
    if deg:
        occ.rotate(tags, 0, 0, 0, 1, 0, 0, math.radians(deg))
    return tags


def nozzle_w(st):
    return st["area"] / (st["n"] * NOZ_H)


def block_outline(w):
    a = math.radians(ALPHA)
    L = BLOCK_L / math.tan(a)
    y0 = -L - (CONV * w / 2) / math.sin(a) - WALL
    y1 = (w / 2) / math.sin(a) + WALL
    return y0, y1, Z_TOP - NOZ_H - FLOOR, Z_TOP


# ------------------------------------------------------------------ rotor
def blade_face(occ, x0, z0, n=41):
    pitch = 2 * math.pi * R_MEAN / N_BLADES * 1e-3
    b = Blade(chord_x=CHORD * 1e-3, metal=METAL, pitch=pitch, t_edge=T_EDGE * 1e-3, shape="const_area")
    x, y, ang, sp = camber(b, n)
    t = thickness(b, ang, sp)
    nx, ny = -np.sin(ang), np.cos(ang)
    k = 1e3
    yc = 0.5 * (y.max() + y.min()) * k
    up = np.c_[(x + nx * t / 2) * k, (y + ny * t / 2) * k - yc]
    lo = np.c_[(x - nx * t / 2) * k, (y - ny * t / 2) * k - yc]
    P = lambda q: occ.addPoint(x0 + q[0], q[1], z0)
    lo_p = [P(q) for q in lo]
    up_p = [P(q) for q in up]
    c_te = occ.addPoint(x0 + x[-1] * k, y[-1] * k - yc, z0)
    c_le = occ.addPoint(x0 + x[0] * k, y[0] * k - yc, z0)
    s_lo = occ.addSpline(lo_p)
    a_te = occ.addCircleArc(lo_p[-1], c_te, up_p[-1])
    s_up = occ.addSpline(up_p[::-1])
    a_le = occ.addCircleArc(up_p[0], c_le, lo_p[0])
    return occ.addPlaneSurface([occ.addCurveLoop([s_lo, a_te, s_up, a_le])])


def d_bore(occ, x0, L, r, flat_from_centre):
    c = occ.addCylinder(x0, 0, 0, L, 0, 0, r)
    b = occ.addBox(x0 - 1, -r - 1, -r - 1, L + 2, 2 * r + 2, r + 1 + flat_from_centre)
    return occ.intersect([(3, c)], [(3, b)])[0]


def rotor(occ, x0, clearance=0.05):
    r_root, r_tip = R_MEAN - H_BLADE / 2, R_MEAN + H_BLADE / 2
    rim = ann(occ, x0, CHORD, r_root - RIM, r_root)
    xm = x0 + CHORD / 2
    web = occ.addCylinder(xm - WEB / 2, 0, 0, WEB, 0, 0, r_root - RIM + 0.5)
    hub = occ.addCylinder(xm - HUB_L / 2, 0, 0, HUB_L, 0, 0, HUB_R)
    shroud = ann(occ, x0, CHORD, r_tip, r_tip + SHROUD)
    face = blade_face(occ, x0, r_root - OVERLAP)
    blade = [e for e in occ.extrude([(2, face)], 0, 0, H_BLADE + 2 * OVERLAP) if e[0] == 3]
    blades = list(blade)
    for k in range(1, N_BLADES):
        cp = occ.copy(blade)
        occ.rotate(cp, 0, 0, 0, 1, 0, 0, 2 * math.pi * k / N_BLADES)
        blades += cp
    body, _ = occ.fuse(rim + [(3, web), (3, hub)] + shroud, blades)
    r = SHAFT_D / 2 + clearance
    bore = d_bore(occ, xm - HUB_L / 2 - 1, HUB_L + 2, r, SHAFT_D / 2 - FLAT + clearance)
    body, _ = occ.cut(body, bore)
    return body


# ------------------------------------------------------------------ nozzle block + window
def nozzle_block(occ, xe, w):
    """Block whose downstream face is at xe, exit centred on the top radial line (+z)."""
    a = math.radians(ALPHA)
    y0, y1, z0, z1 = block_outline(w)
    x_up = xe - BLOCK_L
    body = rrect_x(occ, x_up + FLANGE, BLOCK_L - FLANGE, y0, y1, z0, z1, R_CORNER)
    fl = rrect_x(occ, x_up, FLANGE, y0 - FLANGE_EXP, y1 + FLANGE_EXP, z0 - FLANGE_EXP, z1, R_CORNER + FLANGE_EXP)
    blk, _ = occ.fuse(body, fl)
    # convergent slot: centreline from the upstream face (y = -L) to the exit (xe, 0), at ALPHA to the face
    S = BLOCK_L / math.sin(a)
    L = BLOCK_L / math.tan(a)
    d = np.array([math.sin(a), math.cos(a)])
    n = np.array([math.cos(a), -math.sin(a)])
    c = lambda s: np.array([x_up, -L]) + s * d
    wid = lambda s: CONV * w if s <= 0 else (CONV * w + (w - CONV * w) * min(1.0, s / (CONV_FRAC * S)))
    ss = [-2.0, 0.0, CONV_FRAC * S, S + 2.0]
    left = [c(s) + n * wid(s) / 2 for s in ss]
    right = [c(s) - n * wid(s) / 2 for s in ss][::-1]
    zc = Z_TOP - NOZ_H
    pts = [occ.addPoint(p[0], p[1], zc) for p in left + right]
    lines = [occ.addLine(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    surf = occ.addPlaneSurface([occ.addCurveLoop(lines)])
    slot = [e for e in occ.extrude([(2, surf)], 0, 0, NOZ_H + FLANGE_EXP + 2) if e[0] == 3]
    blk, _ = occ.cut(blk, slot)
    return blk


def window_tools(occ, xe, w, clearance):
    y0, y1, z0, z1 = block_outline(w)
    c = clearance
    x_up = xe - BLOCK_L
    thru = rrect_x(occ, x_up - 1, BLOCK_L + 2, y0 - c, y1 + c, z0 - c, z1 + c, R_CORNER)
    step = rrect_x(occ, x_up - 1, FLANGE + 1 + c, y0 - FLANGE_EXP - c, y1 + FLANGE_EXP + c,
                   z0 - FLANGE_EXP - c, z1 + c, R_CORNER + FLANGE_EXP)
    return thru + step


def plenum_outline():
    y0, y1, z0, z1 = block_outline(nozzle_w(STAGES[0]))
    m = FLANGE_EXP + 3.0
    return y0 - m, y1 + m, z0 - m, z1 + 3.0


COVER_M = 10.0


def cover_bolts():
    y0, y1, z0, z1 = plenum_outline()
    yy = [y0 - 5.5, 0.5 * (y0 + y1), y1 + 5.5]
    return [(y, z) for y in yy for z in (z0 - 5.5, z1 + 5.5)]


# ------------------------------------------------------------------ plates
def face_seal_tools(occ, x_face, into, clearance):
    """Ring-locating recess + O-ring groove cut into a plate face at x_face; into = +1 / -1."""
    c = clearance
    if into > 0:
        tools = ann(occ, x_face - 0.5, RECESS + 0.5, RING_RI - 0.2 - c, RING_RO + 0.2 + c)
        g = ann(occ, x_face - 0.5, RECESS + ORING[2] + 0.5, ORING[0], ORING[1])
    else:
        tools = ann(occ, x_face - RECESS, RECESS + 0.5, RING_RI - 0.2 - c, RING_RO + 0.2 + c)
        g = ann(occ, x_face - RECESS - ORING[2], RECESS + ORING[2] + 0.5, ORING[0], ORING[1])
    return tools + g


def rod_holes(occ, x0, t):
    out = []
    for k in range(N_ROD):
        a = 2 * math.pi * (k + 0.5) / N_ROD
        out.append((3, occ.addCylinder(x0 - 1, ROD_R * math.sin(a), ROD_R * math.cos(a), t + 2, 0, 0, ROD_HOLE / 2)))
    return out


def inlet_plate(occ, clearance=0.0):
    x0, t = -END_T, END_T
    body = [(3, occ.addCylinder(x0, 0, 0, t, 0, 0, PLATE_R))]
    tools = rod_holes(occ, x0, t)
    tools += face_seal_tools(occ, 0.0, -1, clearance)
    tools.append((3, occ.addCylinder(-BRG[2], 0, 0, BRG[2] + 1, 0, 0, BRG[1] / 2 + clearance)))
    tools.append((3, occ.addCylinder(-BRG[2] - 2, 0, 0, 2.5, 0, 0, 7.0)))
    y0, y1, z0, z1 = plenum_outline()
    tools += rrect_x(occ, x0 - 1, 1 + END_T - BLOCK_L, y0, y1, z0, z1, 3.0)
    tools += window_tools(occ, XE[0], nozzle_w(STAGES[0]), clearance)
    for (y, z) in cover_bolts():
        tools.append((3, occ.addCylinder(x0 - 1, y, z, 11, 0, 0, 4.2 / 2)))       # M5 tap drill, 10 deep
    for deg in (180, 145, 215):                                                    # relief valve + gauge ports
        a = math.radians(deg)
        tools.append((3, occ.addCylinder(x0 - 1, 50 * math.sin(a), 50 * math.cos(a), t + 2, 0, 0, PORT_18NPT / 2)))
    return occ.cut(body, tools)[0]


def plenum_cover(occ, clearance=0.0):
    y0, y1, z0, z1 = plenum_outline()
    x0 = -END_T - 12.0
    body = rrect_x(occ, x0, 12.0, y0 - COVER_M, y1 + COVER_M, z0 - COVER_M, z1 + COVER_M, 5.0)
    tools = [(3, occ.addCylinder(x0 - 1, y, z, 14, 0, 0, 5.5 / 2)) for (y, z) in cover_bolts()]
    tools.append((3, occ.addCylinder(x0 - 1, 0.5 * (y0 + y1), 0.5 * (z0 + z1), 14, 0, 0, PORT_14NPT / 2)))
    return occ.cut(body, tools)[0]


def diaphragm(occ, k, clearance=0.0):
    xe = XE[k]
    x0 = xe - DIA_T
    body = [(3, occ.addCylinder(x0, 0, 0, DIA_T, 0, 0, PLATE_R))]
    tools = rod_holes(occ, x0, DIA_T)
    tools += face_seal_tools(occ, x0, +1, clearance) + face_seal_tools(occ, xe, -1, clearance)
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, SEAL[2] + 1, 0, 0, SEAL[1] / 2 + clearance)))
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, DIA_T + 2, 0, 0, SPACER_OD / 2 + 0.5)))
    st = STAGES[k]
    for j in range(st["n"]):
        tools += rot_x(occ, window_tools(occ, xe, nozzle_w(st), clearance), -j * BLOCK_STEP)
    return occ.cut(body, tools)[0]


def exhaust_plate(occ, clearance=0.0):
    x0 = X_EXH
    body = [(3, occ.addCylinder(x0, 0, 0, END_T, 0, 0, PLATE_R))]
    tools = rod_holes(occ, x0, END_T)
    tools += face_seal_tools(occ, x0, +1, clearance)
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, BRG[2] + 1, 0, 0, BRG[1] / 2 + clearance)))
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, END_T + 2, 0, 0, 7.0)))
    for k in range(8):
        a = 2 * math.pi * k / 8
        tools.append((3, occ.addCylinder(x0 - 1, R_MEAN * math.sin(a), R_MEAN * math.cos(a), END_T + 2, 0, 0, 6.0)))
    return occ.cut(body, tools)[0]


def casing_ring(occ, k):
    return ann(occ, XE[k] - RECESS, CH_L + 2 * RECESS, RING_RI, RING_RO)


def hub_span(k):
    xm = LE[k] + CHORD / 2
    return xm - HUB_L / 2, xm + HUB_L / 2


def spacer_spans():
    h = [hub_span(k) for k in range(3)]
    return [(0.0, h[0][0]), (h[0][1], h[1][0]), (h[1][1], h[2][0]), (h[2][1], X_EXH)]


def spacer(occ, k, clearance=0.0):
    a, b = spacer_spans()[k]
    return ann(occ, a, b - a, SHAFT_D / 2 + 0.1 + clearance, SPACER_OD / 2)


def shaft(occ):
    x0, x1 = -BRG[2], X_EXH + END_T + 40.0
    body = [(3, occ.addCylinder(x0, 0, 0, x1 - x0, 0, 0, SHAFT_D / 2))]
    flat = occ.addBox(0.0, -SHAFT_D, SHAFT_D / 2 - FLAT, X_EXH, 2 * SHAFT_D, SHAFT_D)
    return occ.cut(body, [(3, flat)])[0]


def bought_parts(occ):
    out = ann(occ, -BRG[2], BRG[2], BRG[0] / 2, BRG[1] / 2) + ann(occ, X_EXH, BRG[2], BRG[0] / 2, BRG[1] / 2)
    for k in (1, 2):
        out += ann(occ, XE[k] - DIA_T, SEAL[2], SPACER_OD / 2, SEAL[1] / 2)
    return out


# ------------------------------------------------------------------ output
def build(path, fn, stl=None, mesh_size=1.5):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add(path.stem)
    occ = gmsh.model.occ
    fn(occ)
    occ.synchronize()
    vols = gmsh.model.getEntities(3)
    vol = sum(occ.getMass(3, t) for _, t in vols)
    bb = gmsh.model.getBoundingBox(-1, -1)
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    gmsh.write(str(path))
    if stl is not None:
        occ.rotate(gmsh.model.getEntities(3), 0, 0, 0, 0, 1, 0, -math.pi / 2)   # axis x -> z (lay flat)
        occ.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMax", mesh_size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.05)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 16)
        gmsh.option.setNumber("Mesh.Binary", 1)
        gmsh.model.mesh.generate(2)
        gmsh.write(str(stl))
    gmsh.finalize()
    return dict(solids=len(vols), volume_cm3=round(vol / 1e3, 2),
                size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)])


PARTS = {   # name: (builder(occ, clearance), qty, printed-in-both-variants)
    "rotor_disk": (lambda occ, c: rotor(occ, LE[0], 0.05 + c), 3, True),
    "inlet_plate_stage1_nozzles": (lambda occ, c: inlet_plate(occ, c), 1, False),
    "plenum_cover": (lambda occ, c: plenum_cover(occ, c), 1, False),
    "diaphragm_stage2": (lambda occ, c: diaphragm(occ, 1, c), 1, False),
    "diaphragm_stage3": (lambda occ, c: diaphragm(occ, 2, c), 1, False),
    "exhaust_plate": (lambda occ, c: exhaust_plate(occ, c), 1, False),
    "casing_ring": (lambda occ, c: casing_ring(occ, 0), 3, False),
    "nozzle_block_stage1": (lambda occ, c: nozzle_block(occ, XE[0], nozzle_w(STAGES[0])), 1, False),
    "nozzle_block_stage2": (lambda occ, c: nozzle_block(occ, XE[1], nozzle_w(STAGES[1])), 2, False),
    "nozzle_block_stage3": (lambda occ, c: nozzle_block(occ, XE[2], nozzle_w(STAGES[2])), 3, False),
    "spacer_0": (lambda occ, c: spacer(occ, 0, c), 1, False),
    "spacer_1": (lambda occ, c: spacer(occ, 1, c), 1, False),
    "spacer_2": (lambda occ, c: spacer(occ, 2, c), 1, False),
    "spacer_3": (lambda occ, c: spacer(occ, 3, c), 1, False),
    "shaft": (lambda occ, c: shaft(occ), 1, False),
}


def assembly(occ):
    inlet_plate(occ); plenum_cover(occ); exhaust_plate(occ)
    for k in (1, 2):
        diaphragm(occ, k)
    for k in range(3):
        casing_ring(occ, k)
        st = STAGES[k]
        for j in range(st["n"]):
            rot_x(occ, nozzle_block(occ, XE[k], nozzle_w(st)), -j * BLOCK_STEP)
        rotor(occ, LE[k])
    for k in range(4):
        spacer(occ, k)
    shaft(occ)
    bought_parts(occ)


if __name__ == "__main__":
    only = set(sys.argv[1:])
    out = HERE / "cad_full"
    (out / "print").mkdir(parents=True, exist_ok=True)
    (out / "cnc").mkdir(parents=True, exist_ok=True)
    rep_path = out / "cad_full_report.json"
    report = json.load(open(rep_path)) if rep_path.exists() else {}
    report["design"] = dict(mean_dia=2 * R_MEAN, blades=N_BLADES, metal_angle=METAL, chord=CHORD,
                            blade_height=H_BLADE, nozzle_height=NOZ_H,
                            nozzle_widths=[round(nozzle_w(s), 3) for s in STAGES],
                            nozzles=[s["n"] for s in STAGES], throat_mm2=[round(s["area"], 2) for s in STAGES],
                            axial={"nozzle_exit_faces": XE, "rotor_LE": LE, "exhaust_plate_face": X_EXH},
                            spacers=spacer_spans())
    for name, (fn, qty, _) in PARTS.items():
        if only and name not in only and "all_parts" not in only:
            continue
        if name == "shaft":
            r = build(out / "cnc" / f"{name}.step", lambda occ: fn(occ, 0.0))
            report[f"cnc/{name}"] = dict(qty=qty, **r)
            continue
        if name == "rotor_disk":
            r = build(out / "print" / f"{name}.step", lambda occ: fn(occ, 0.0),
                      stl=out / "print" / f"{name}.stl", mesh_size=1.0)
            report[f"print/{name}"] = dict(qty=qty, **r)
            print(name, r, flush=True)
            continue
        for var, c in (("print", 0.15), ("cnc", 0.0)):
            stl = out / var / f"{name}.stl" if var == "print" else None
            r = build(out / var / f"{name}.step", lambda occ: fn(occ, c), stl=stl)
            report[f"{var}/{name}"] = dict(qty=qty, **r)
            print(var, name, r, flush=True)
    if not only or "assembly" in only:
        r = build(out / "turbine_assembly.step", assembly)
        report["assembly"] = r
        print("assembly", r, flush=True)
    json.dump(report, open(rep_path, "w"), indent=1)
