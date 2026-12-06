"""Print-ready CAD of the v2 turbine (cad_v2_assembly) for a Bambu Lab printer, PLA-CF, 0.12 mm "Fine" layers.

Changes from cad_full / cad_v2_assembly (same frame: mm, +x = flow / shaft axis, +y up, generator at z +250):
  * Bearings 22 OD x 7.7 ID x 7 wide (608-size, sealed), 4 of them:
      - inlet plate (blind pocket) and exhaust plate (shoulder): light press fit, these locate the shaft;
      - diaphragms 2 and 3: "seal bearings" replace the TC lip seals. The outer race floats in a pocket
        (0.2 mm radial, 0.5 mm axial) and the stage pressure drop pushes it onto a 0.8 mm gasket washer,
        so the bearing's own covers are the inter-stage seal and the shaft is not over-constrained.
  * Shaft 7.7 mm (bearing bore), D-flat 0.5 deep under the rotors and the 15T pulley.
  * Every joint is a 0.8 mm gasket-sheet gasket (no O-rings): the casing rings sit on a gasket in a 2 mm
    deep locating recess; plenum cover gasket; seal-bearing washers.
  * All housing parts printed in PLA-CF. The inlet plate has a 10 mm stiffening boss (inside the foot and nuts)
    because chamber 1 (up to ~62 psig) pushes ~12 kN on it.
  * Fit allowances for FDM (see TOL) are built into the geometry: print with X-Y hole/contour compensation = 0.
  * Drive / stand parts from cad_v2_assembly/step/new_parts are used as they are, except the 15T pulley:
    re-bored to the 7.7 shaft (D-bore) with a 4 mm set-screw hub.

    python make_print_ready.py            -> PRINT_READY/
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import gmsh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_full_cad as mf  # noqa: E402
from make_full_cad import ann, rrect_x, rot_x, nozzle_w, block_outline, plenum_outline, cover_bolts  # noqa: E402

OUT = HERE / "PRINT_READY"
V2 = HERE / "cad_v2_assembly"

# ------------------------------------------------------------------ bought parts
BRG_ID, BRG_OD, BRG_W = 7.7, 22.0, 7.0       # user-measured sealed bearing
BRG_RACE_OD = 11.8                           # inner-race land; spacers must stay inside it
SHAFT_D = BRG_ID
mf.SHAFT_D = SHAFT_D                         # used by mf.rotor / mf.d_bore
FLAT = 0.5
GASKET_T, GASKET_C = 0.8, 0.65               # sheet thickness, assumed compressed thickness (~20 %)
LAND_W, LAND_H, GASKET_LAND = 4.0, 0.3, 0.55  # ring sealing lands (r 98..102) and gasket thickness under them

# ------------------------------------------------------------------ FDM tolerances (DIAMETRAL unless noted)
TOL = dict(
    bearing_press=0.10,     # pocket 22.10 for a 22.00 bearing: light press in PLA-CF (exhaust: locates the shaft)
    bearing_slide=0.15,     # pocket 22.15: inlet bearing slides axially (inlet plate bows ~0.5 mm under pressure)
    bearing_float=0.40,     # seal-bearing pocket 22.40: floats 0.2 mm radially
    shaft_drive=0.15,       # rotor hubs, 15T pulley on the 7.7 shaft: 7.85 D-bore, snug slide
    spacer_bore=0.25,       # spacers: 7.95 bore, free slide
    shaft_pass=1.5,         # holes the spacers/shaft pass through without contact
    rod=0.3,                # M8 tie rods: 8.8 holes
    m5_clear=0.2,           # M5 screws: 5.7 holes in the cover
    fit_side=0.15,          # per side: nozzle blocks in windows, casing rings in recesses
)
SPACER_OD = 11.0
RECESS = 2.0                 # ring-locating recess depth in the plate faces (was 1.0 + O-ring groove)
RING_L = mf.CH_L + 2 * RECESS - 2 * GASKET_LAND      # land tip to land tip
BOSS_T, BOSS_R = 10.0, 94.0  # inlet-plate stiffening boss (outer face); r 94 clears the inlet foot (y <= -95)
X_IN = -mf.END_T - BOSS_T    # inlet boss outer face
SEAL_POCKET = GASKET_T + BRG_W + 0.5          # seal-bearing pocket depth from the upstream diaphragm face

XE, LE, X_EXH = mf.XE, mf.LE, mf.X_EXH
X_PULLEY0, X_PULLEY1 = 84.0, 114.0
SHAFT_X0, SHAFT_X1 = -BRG_W + 0.5, X_PULLEY1 - 0.5   # both ends 0.5 short: an M3 end screw + washer at each end
INLET_FLOAT = 1.0                                   # axial room for the inlet bearing (upstream)
PORT_BOSS_R, PORT_BOSS_T = 15.0, 6.0             # 1/4 NPT boss on the plenum cover (18 mm of thread depth)
WASHER = (8.4, 24.0, 2.0)                        # M8 penny washer under every nut on a printed face


def bearing_spans():
    """(x0, x1) of the 4 bearings: inlet, diaphragm 2, diaphragm 3, exhaust."""
    d = [XE[k] - mf.DIA_T + 0.5 for k in (1, 2)]               # seal bearing, 0.5 mm float upstream of it
    return [(-BRG_W, 0.0), (d[0], d[0] + BRG_W), (d[1], d[1] + BRG_W), (X_EXH, X_EXH + BRG_W)]


def hub_span(k):
    xm = LE[k] + mf.CHORD / 2
    return xm - mf.HUB_L / 2, xm + mf.HUB_L / 2


def spacer_spans():
    b, h = bearing_spans(), [hub_span(k) for k in range(3)]
    return {"spacer_0": (b[0][1], h[0][0]), "spacer_1a": (h[0][1], b[1][0]), "spacer_1b": (b[1][1], h[1][0]),
            "spacer_2a": (h[1][1], b[2][0]), "spacer_2b": (b[2][1], h[2][0]), "spacer_3": (h[2][1], b[3][0]),
            "spacer_4": (b[3][1], X_PULLEY0)}


# ------------------------------------------------------------------ helpers
def cyl(occ, x0, L, r, y=0.0, z=0.0):
    return [(3, occ.addCylinder(x0, y, z, L, 0, 0, r))]


def d_bore(occ, x0, L, dia):
    """D-shaped bore (flat on +z) for the shaft, diameter dia, flat 'FLAT' below the nominal shaft radius."""
    r = dia / 2
    c = occ.addCylinder(x0, 0, 0, L, 0, 0, r)
    b = occ.addBox(x0 - 1, -r - 1, -r - 1, L + 2, 2 * r + 2, r + 1 + SHAFT_D / 2 - FLAT + (dia - SHAFT_D) / 2)
    return occ.intersect([(3, c)], [(3, b)])[0]


def recess_tools(occ, x_face, into):
    """Ring-locating recess (the gasket lies on its floor). into = +1 cuts toward +x, -1 toward -x."""
    c = TOL["fit_side"]
    x0 = x_face - 0.5 if into > 0 else x_face - RECESS
    return ann(occ, x0, RECESS + 0.5, mf.RING_RI - 0.2 - c, mf.RING_RO + 0.2 + c)


def rod_holes(occ, x0, t):
    out = []
    for k in range(mf.N_ROD):
        a = 2 * math.pi * (k + 0.5) / mf.N_ROD
        out += cyl(occ, x0 - 1, t + 2, (mf.ROD_HOLE + TOL["rod"]) / 2, mf.ROD_R * math.sin(a), mf.ROD_R * math.cos(a))
    return out


def port_yz():
    """1/4 NPT port: between the first two cover-screw columns (clear of the screw heads and the fitting hex)."""
    b = cover_bolts()
    _, _, z0, z1 = plenum_outline()
    return 0.5 * (b[0][0] + b[2][0]), 0.5 * (z0 + z1)


def cover_footprint(occ, x0, L, grow=0.0):
    y0, y1, z0, z1 = plenum_outline()
    M = mf.COVER_M + grow
    return rrect_x(occ, x0, L, y0 - M, y1 + M, z0 - M, z1 + M, 5.0 + grow)


# ------------------------------------------------------------------ printed parts
def inlet_plate(occ):
    body = cyl(occ, -mf.END_T, mf.END_T, mf.PLATE_R)
    boss, _ = occ.fuse(cyl(occ, X_IN, BOSS_T, BOSS_R), cover_footprint(occ, X_IN, BOSS_T))
    body, _ = occ.fuse(body, boss)
    t = -X_IN
    tools = rod_holes(occ, X_IN, t)
    tools += recess_tools(occ, 0.0, -1)
    tools += cyl(occ, -BRG_W - INLET_FLOAT, BRG_W + INLET_FLOAT + 1, (BRG_OD + TOL["bearing_slide"]) / 2)   # blind pocket, slides
    tools += cyl(occ, -BRG_W - 5.0, 5.5, 7.0)                       # room for the inlet end screw + washer
    y0, y1, z0, z1 = plenum_outline()
    tools += rrect_x(occ, X_IN - 1, 1 + (-mf.BLOCK_L - X_IN), y0, y1, z0, z1, 3.0)        # plenum pocket
    tools += mf.window_tools(occ, XE[0], nozzle_w(mf.STAGES[0]), TOL["fit_side"])
    for (y, z) in cover_bolts():
        tools += cyl(occ, X_IN - 1, 11, INSERT_HOLES["M5"] / 2, y, z)                      # M5 heat-set inserts
    for deg in (180, 145, 215):                                                          # relief valve + gauge, 1/8 NPT
        a = math.radians(deg)
        tools += cyl(occ, X_IN - 1, t + 2, mf.PORT_18NPT / 2, 50 * math.sin(a), 50 * math.cos(a))
    return occ.cut(body, tools)[0]


def plenum_cover(occ):
    x0 = X_IN - GASKET_C - 12.0                    # sits on the compressed cover gasket
    body = cover_footprint(occ, x0, 12.0)
    y0, y1, z0, z1 = plenum_outline()
    tools = [t for (y, z) in cover_bolts() for t in cyl(occ, x0 - 1, 14, (5.5 + TOL["m5_clear"]) / 2, y, z)]
    yp, zp = port_yz()
    body, _ = occ.fuse(body, cyl(occ, x0 - PORT_BOSS_T, PORT_BOSS_T + 0.5, PORT_BOSS_R, yp, zp))
    tools += cyl(occ, x0 - PORT_BOSS_T - 1, 20, mf.PORT_14NPT / 2, yp, zp)       # 7/16" tap drill, tap 1/4-18 NPT
    return occ.cut(body, tools)[0]


def npt_fitting(occ):
    """Representative 1/4 NPT male x hose-QD fitting (measure yours): 15 mm taper thread, 3/4" hex, QD body."""
    y0, y1, z0, z1 = plenum_outline()
    yp, zp = port_yz()
    x_face = X_IN - GASKET_C - 12.0 - PORT_BOSS_T
    thread = occ.addCone(x_face + 10.0, yp, zp, -15.0, 0, 0, 13.0 / 2, 13.6 / 2)   # ~10 mm engaged
    hx = 19.05 / 2 / math.cos(math.pi / 6)
    pts = [occ.addPoint(x_face, yp + hx * math.cos(a), zp + hx * math.sin(a)) for a in [math.pi / 3 * i for i in range(6)]]
    hexs = occ.addPlaneSurface([occ.addCurveLoop([occ.addLine(pts[i], pts[(i + 1) % 6]) for i in range(6)])])
    hexv = [e for e in occ.extrude([(2, hexs)], -9.0, 0, 0) if e[0] == 3]
    body = cyl(occ, x_face - 9.0 - 25.0, 25.0, 8.0, yp, zp)
    out, _ = occ.fuse([(3, thread)], hexv + body)
    return occ.cut(out, cyl(occ, x_face - 40, 52, 3.5, yp, zp))[0]


def diaphragm(occ, k):
    xe = XE[k]
    x0 = xe - mf.DIA_T
    body = cyl(occ, x0, mf.DIA_T, mf.PLATE_R)
    tools = rod_holes(occ, x0, mf.DIA_T)
    tools += recess_tools(occ, x0, +1) + recess_tools(occ, xe, -1)
    tools += cyl(occ, x0 - 1, SEAL_POCKET + 1, (BRG_OD + TOL["bearing_float"]) / 2)        # seal-bearing pocket
    tools += cyl(occ, x0 - 1, mf.DIA_T + 2, (SPACER_OD + TOL["shaft_pass"]) / 2)
    st = mf.STAGES[k]
    for j in range(st["n"]):
        tools += rot_x(occ, mf.window_tools(occ, xe, nozzle_w(st), TOL["fit_side"]), -j * mf.BLOCK_STEP)
    return occ.cut(body, tools)[0]


def exhaust_plate(occ):
    x0 = X_EXH
    body = cyl(occ, x0, mf.END_T, mf.PLATE_R)
    tools = rod_holes(occ, x0, mf.END_T)
    tools += recess_tools(occ, x0, +1)
    tools += cyl(occ, x0 - 1, BRG_W + 1, (BRG_OD + TOL["bearing_press"]) / 2)            # pocket, shoulder takes the thrust
    tools += cyl(occ, x0 - 1, mf.END_T + 2, 7.0)                                         # Ø14: shoulder bears on the outer race only
    for k in range(8):
        a = 2 * math.pi * k / 8
        tools += cyl(occ, x0 - 1, mf.END_T + 2, 6.0, mf.R_MEAN * math.sin(a), mf.R_MEAN * math.cos(a))
    return occ.cut(body, tools)[0]


def casing_ring(occ, k):
    x0 = XE[k] - RECESS + GASKET_LAND
    body = ann(occ, x0 + LAND_H, RING_L - 2 * LAND_H, mf.RING_RI, mf.RING_RO)
    rm = 0.5 * (mf.RING_RI + mf.RING_RO)
    lands = ann(occ, x0, RING_L, rm - LAND_W / 2, rm + LAND_W / 2)
    return occ.fuse(body, lands)[0]


def rotor(occ, k):
    body = mf.rotor(occ, LE[k], clearance=10.0)            # huge clearance = no bore from mf; cut our own below
    a, b = hub_span(k)
    return occ.cut(body, d_bore(occ, a - 1, b - a + 2, SHAFT_D + TOL["shaft_drive"]))[0]


def spacer(occ, name):
    a, b = spacer_spans()[name]
    return ann(occ, a, b - a, (SHAFT_D + TOL["spacer_bore"]) / 2, SPACER_OD / 2)


def nozzle_block(occ, k, j):
    return rot_x(occ, mf.nozzle_block(occ, XE[k], nozzle_w(mf.STAGES[k])), -j * mf.BLOCK_STEP)


def pulley_15t(occ):
    p = occ.importShapes(str(V2 / "step/new_parts/TRB_pulley_15T_HTD5M.step"))
    plug = cyl(occ, X_PULLEY0, X_PULLEY1 - X_PULLEY0, 6.5)                      # fill the old Ø12 bore
    body, _ = occ.fuse(p, plug)
    return occ.cut(body, d_bore(occ, X_PULLEY0 - 1, X_PULLEY1 - X_PULLEY0 + 2, SHAFT_D + TOL["shaft_drive"]))[0]


def base_plate(occ):
    """Tony's base plate with the 4 x M6 tap holes (Ø5) replaced by M6 heat-set insert holes (Ø8.0 x 10 from the top)."""
    p = v2_part(occ, "TRB_base_plate")
    xs = (-43.0, 104.5)                      # foot bolt lines (newparts.py: xm_in, xm_ex), z = +-50
    plugs = [(3, occ.addCylinder(x, -155.0, z, 0, 12.0, 0, 2.6)) for x in xs for z in (-50.0, 50.0)]
    body, _ = occ.fuse(p, plugs)
    holes = [(3, occ.addCylinder(x, -143.0 + 0.01, z, 0, -10.0, 0, INSERT_HOLES["M6"] / 2)) for x in xs for z in (-50.0, 50.0)]
    return occ.cut(body, holes)[0]


# ------------------------------------------------------------------ gaskets (0.8 sheet) and bought parts
def gasket_ring(occ, x0):
    c = TOL["fit_side"]
    return ann(occ, x0, GASKET_T, mf.RING_RI - 0.2 - c + 0.2, mf.RING_RO + 0.2 + c - 0.2)


def ring_gasket_positions():
    """x of the 6 ring gaskets (compressed position, drawn at full 0.8 thickness from the recess floor)."""
    out = []
    for k in range(3):
        out.append(XE[k] - RECESS)                    # upstream recess floor (inside the plate upstream of ring k)
        right = XE[k + 1] - mf.DIA_T if k < 2 else X_EXH
        out.append(right + RECESS - GASKET_T)         # downstream recess floor
    return out


def gasket_cover(occ):
    x0 = X_IN - GASKET_C
    body = cover_footprint(occ, x0, GASKET_C)          # drawn compressed (0.65), cut from 0.8 sheet
    y0, y1, z0, z1 = plenum_outline()
    tools = rrect_x(occ, x0 - 1, GASKET_T + 2, y0, y1, z0, z1, 3.0)
    tools += [t for (y, z) in cover_bolts() for t in cyl(occ, x0 - 1, GASKET_T + 2, 5.7 / 2, y, z)]
    return occ.cut(body, tools)[0]


def gasket_washer(occ, k):
    x0 = XE[k] - mf.DIA_T + SEAL_POCKET - GASKET_T
    return ann(occ, x0, GASKET_T, (SPACER_OD + TOL["shaft_pass"]) / 2 + 0.25, BRG_OD / 2 - 0.3)


def bearing(occ, i):
    a, b = bearing_spans()[i]
    return ann(occ, a, b - a, BRG_ID / 2, BRG_OD / 2)


def shaft(occ):
    body = cyl(occ, SHAFT_X0, SHAFT_X1 - SHAFT_X0, SHAFT_D / 2)
    flats = [(3, occ.addBox(0.0, -SHAFT_D, SHAFT_D / 2 - FLAT, X_EXH, 2 * SHAFT_D, SHAFT_D)),
             (3, occ.addBox(X_PULLEY0, -SHAFT_D, SHAFT_D / 2 - FLAT, SHAFT_X1 - X_PULLEY0 + 1, 2 * SHAFT_D, SHAFT_D))]
    body = occ.cut(body, flats)[0]
    taps = cyl(occ, SHAFT_X1 - 8.0, 9.0, 2.5 / 2) + cyl(occ, SHAFT_X0 - 1.0, 9.0, 2.5 / 2)   # M3 x 8 tapped, both ends
    return occ.cut(body, taps)[0]


def end_screw(occ, side=+1):
    """M3 x 8 low-head screw + Ø10 x 1 washer. +1: clamps the 15T pulley (head ends below the guard cover at x 118).
    -1: clamps the inlet bearing inner race. Together they clamp the whole rotating stack onto the shaft."""
    if side > 0:
        x_face, s_end = X_PULLEY1, SHAFT_X1
        w = ann(occ, x_face, 1.0, 1.6, 5.0)
        h = cyl(occ, x_face + 1.0, 2.0, 2.75)
        sh = cyl(occ, s_end - 7.0, x_face + 1.0 - (s_end - 7.0), 1.5)
    else:
        x_face, s_end = -BRG_W, SHAFT_X0
        w = ann(occ, x_face - 1.0, 1.0, 1.6, 5.0)
        h = cyl(occ, x_face - 3.0, 2.0, 2.75)
        sh = cyl(occ, x_face - 1.0, s_end + 7.0 - (x_face - 1.0), 1.5)
    return w + occ.fuse(h, sh)[0]


INSERT_HOLES = {"M2": 3.2, "M3": 4.0, "M4": 5.6, "M5": 6.4, "M6": 8.0}   # brass heat-set insert holes (typical; check your brand)


def tolerance_coupon(occ):
    """Print first (same filament + profile). Along +y: bearing pockets 22.00 / 22.10 / 22.40 (7.3 deep),
    D-bores 7.75 / 7.85 / 7.95, M8 rod hole 8.8, insert holes M2..M6. 8 mm thick plate, 40 wide."""
    body = [(3, occ.addBox(0, -4, -20, 8, 190, 40))]
    tools = [(3, occ.addCylinder(-1, 13 + 26 * i, 0, 8.3, 0, 0, d / 2)) for i, d in enumerate((22.0, 22.10, 22.40))]
    for i, d in enumerate((7.75, 7.85, 7.95)):
        t = d_bore(occ, -1, 10, d)
        occ.translate(t, 0, 88 + 11 * i, -8)
        tools += t
    tools.append((3, occ.addCylinder(-1, 99, 10, 10, 0, 0, 8.8 / 2)))
    for i, d in enumerate(INSERT_HOLES.values()):
        tools.append((3, occ.addCylinder(-1, 125 + 13 * i, 0, 10, 0, 0, d / 2)))
    return occ.cut(body, tools)[0]


# ------------------------------------------------------------------ v2 drive / stand parts (unchanged)
def v2_part(occ, name, dx=0.0, dy=0.0, dz=0.0):
    t = occ.importShapes(str(V2 / "step/new_parts" / f"{name}.step"))
    if dx or dy or dz:
        occ.translate(t, dx, dy, dz)
    return t


ROD_X0 = -33.0
RODS = {  # (y, z): (inlet face the washer sits on, exhaust face, rod length)
    (106.2, 44.0): (-15.0, 82.5, 128.0), (106.2, -44.0): (-15.0, 82.5, 128.0),       # deflector ears
    (44.0, 106.2): (-15.0, 76.5, 118.0), (-44.0, 106.2): (-15.0, 76.5, 118.0),       # beside the belt: end at x 85
    (-44.0, -106.2): (-15.0, 76.5, 128.0), (44.0, -106.2): (-15.0, 76.5, 128.0),
    (-106.2, 44.0): (-23.0, 84.5, 128.0), (-106.2, -44.0): (-23.0, 84.5, 128.0),     # through the feet
}


def v2_rods_and_nuts(occ):
    """M8 threaded rods (lengths re-cut for the washers), Tony's M8 nut, an M8 penny washer under each nut."""
    out = []
    wi, wo, wt = WASHER
    for (y, z), (xi, xo, L) in RODS.items():
        out += cyl(occ, ROD_X0, L, 4.0, y, z)
        for xw, xn in ((xi - wt, xi - wt - 6.5), (xo, xo + wt)):
            w = ann(occ, xw, wt, wi / 2, wo / 2)
            occ.translate(w, 0, y, z)
            out += w + v2_part(occ, "TRB_nut_M8", xn, y, z)
    return out


V2_FIXED = ["TRB_pulley_96T_HTD5M_spline_socket", "TRB_belt_HTD5M_25w_REF", "TRB_belt_guard",
            "TRB_exhaust_deflector", "REF_parallax_spline_hub"]

# name: (builder, qty, material / note)
PRINT = {
    "rotor_1": (lambda o: rotor(o, 0), 1, "PLA-CF (PAHT-CF/PPA-CF better)"),
    "rotor_2": (lambda o: rotor(o, 1), 1, "PLA-CF (PAHT-CF/PPA-CF better)"),
    "rotor_3": (lambda o: rotor(o, 2), 1, "PLA-CF (PAHT-CF/PPA-CF better)"),
    "inlet_plate_stage1_nozzles": (inlet_plate, 1, "PLA-CF"),
    "plenum_cover": (plenum_cover, 1, "PLA-CF"),
    "diaphragm_stage2": (lambda o: diaphragm(o, 1), 1, "PLA-CF"),
    "diaphragm_stage3": (lambda o: diaphragm(o, 2), 1, "PLA-CF"),
    "exhaust_plate": (exhaust_plate, 1, "PLA-CF"),
    "casing_ring_1": (lambda o: casing_ring(o, 0), 1, "PLA-CF"),
    "casing_ring_2": (lambda o: casing_ring(o, 1), 1, "PLA-CF"),
    "casing_ring_3": (lambda o: casing_ring(o, 2), 1, "PLA-CF"),
    "nozzle_block_stage1": (lambda o: nozzle_block(o, 0, 0), 1, "PLA-CF"),
    "nozzle_block_stage2_A": (lambda o: nozzle_block(o, 1, 0), 1, "PLA-CF"),
    "nozzle_block_stage2_B": (lambda o: nozzle_block(o, 1, 1), 1, "PLA-CF"),
    "nozzle_block_stage3_A": (lambda o: nozzle_block(o, 2, 0), 1, "PLA-CF"),
    "nozzle_block_stage3_B": (lambda o: nozzle_block(o, 2, 1), 1, "PLA-CF"),
    "nozzle_block_stage3_C": (lambda o: nozzle_block(o, 2, 2), 1, "PLA-CF"),
    **{n: ((lambda n: lambda o: spacer(o, n))(n), 1, "PLA-CF") for n in spacer_spans()},
    "pulley_15T_HTD5M": (pulley_15t, 1, "PLA-CF"),
    "base_plate": (base_plate, 1, "PLA-CF (stand)"),
    "foot_inlet": (lambda o: v2_part(o, "TRB_foot_inlet"), 1, "PLA-CF (stand)"),
    "foot_exhaust": (lambda o: v2_part(o, "TRB_foot_exhaust"), 1, "PLA-CF (stand)"),
    "tolerance_coupon": (tolerance_coupon, 1, "PLA-CF, print first"),
}
GASKETS = {
    **{f"gasket_ring_{i+1}": ((lambda x: lambda o: gasket_ring(o, x))(x), 1, "0.8 gasket sheet")
       for i, x in enumerate(ring_gasket_positions())},
    "gasket_plenum_cover": (gasket_cover, 1, "0.8 gasket sheet"),
    "gasket_seal_washer_d2": (lambda o: gasket_washer(o, 1), 1, "0.8 gasket sheet"),
    "gasket_seal_washer_d3": (lambda o: gasket_washer(o, 2), 1, "0.8 gasket sheet"),
}
BOUGHT = {
    **{f"bearing_{n}": ((lambda i: lambda o: bearing(o, i))(i), 1, "22x7.7x7 sealed bearing")
       for i, n in enumerate(("inlet", "diaphragm2", "diaphragm3", "exhaust"))},
    "shaft_7p7": (shaft, 1, "steel, 7.7 mm, D-flats, M3 tapped end"),
    "end_screw_M3_pulley": (lambda o: end_screw(o, +1), 1, "M3x8 low head + 10 mm washer"),
    "end_screw_M3_inlet": (lambda o: end_screw(o, -1), 1, "M3x8 low head + 10 mm washer"),
    "npt_fitting_1_4": (npt_fitting, 1, "1/4 NPT male x QD (representative)"),
}


def build(path, fn):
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
    gmsh.finalize()
    return dict(solids=len(vols), volume_cm3=round(vol / 1e3, 2),
                bbox=[round(v, 2) for v in bb])


def assembly(occ, with_v2=True):
    for d in (PRINT, GASKETS, BOUGHT):
        for n, (fn, _, _) in d.items():
            if n != "tolerance_coupon":
                fn(occ)
    if with_v2:
        for n in V2_FIXED:
            v2_part(occ, n)
        v2_rods_and_nuts(occ)


def interference(names=None):
    """Pairwise overlap volume of the assembled solids (one solid per part); prints pairs > 0.5 mm3."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    occ = gmsh.model.occ
    parts = {}
    for d in (PRINT, GASKETS, BOUGHT):
        for n, (fn, _, _) in d.items():
            if n != "tolerance_coupon":
                parts[n] = fn(occ)
    for n in V2_FIXED:
        parts[n] = v2_part(occ, n)
    parts["rods_nuts"] = v2_rods_and_nuts(occ)
    occ.synchronize()
    bbs = {n: [gmsh.model.getBoundingBox(*e) for e in t] for n, t in parts.items()}
    hits = []
    for a, b in itertools.combinations(parts, 2):
        ov = any(all(p[i] < q[i + 3] and q[i] < p[i + 3] for i in range(3)) for p in bbs[a] for q in bbs[b])
        if not ov:
            continue
        ca, cb = occ.copy(parts[a]), occ.copy(parts[b])
        r, _ = occ.intersect(ca, cb, removeObject=True, removeTool=True)
        occ.synchronize()
        v = sum(occ.getMass(3, t) for d, t in r if d == 3)
        if r:
            occ.remove(r, recursive=True)
        if v > 0.5:
            hits.append((a, b, round(v, 1)))
            print("  overlap", a, b, round(v, 1), "mm3", flush=True)
    gmsh.finalize()
    return hits


if __name__ == "__main__":
    only = set(sys.argv[1:])
    for sub in ("print", "gaskets", "bought_ref"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    rep = dict(tolerances_diametral_mm=TOL, bearing=[BRG_OD, BRG_ID, BRG_W], shaft=SHAFT_D, gasket=[GASKET_T, GASKET_C],
               ring_length=RING_L, bearings_x=bearing_spans(), spacers_x=spacer_spans(), parts={})
    rp = OUT / "print_ready_report.json"
    if rp.exists():
        old = json.load(open(rp)); rep["parts"] = old.get("parts", {})
        for k in ("assembly", "interference"):
            if k in old: rep[k] = old[k]
    for sub, d in (("print", PRINT), ("gaskets", GASKETS), ("bought_ref", BOUGHT)):
        for n, (fn, q, mat) in d.items():
            if only and n not in only and sub not in only:
                continue
            r = build(OUT / sub / f"{n}.step", fn)
            rep["parts"][f"{sub}/{n}"] = dict(qty=q, material=mat, **r)
            print(sub, n, r, flush=True)
    if not only or "assembly" in only:
        rep["assembly"] = build(OUT / "TRB_3stage_turbine_PRINT_READY_ASM.step", assembly)
        print("assembly", rep["assembly"], flush=True)
    if not only or "interference" in only:
        rep["interference"] = interference()
    json.dump(rep, open(OUT / "print_ready_report.json", "w"), indent=1)
