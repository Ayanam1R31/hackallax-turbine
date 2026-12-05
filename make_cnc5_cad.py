"""5-axis CNC version of the 3-stage turbine (mm, axis +x): aluminium blisk rotors and nozzle plates with
integral drilled convergent nozzles at ALPHA to the face. Housing scheme as in make_full_cad.py.

    python make_cnc5_cad.py <results_json> <case_tag> [out_dir_name]

Rotors: one-piece 6061/7075 blisks, unshrouded, blades are straight radial extrusions of the CFD blade
section (ruled surfaces), so each passage is cut with the tool along the radius (flank or plunge-rough +
flank finish), indexed 360/N. Nozzles: per hole a Ø(1.8 d_t) approach bore, a 60° cone and a throat land
long enough that the approach bore stays 1 mm inside the downstream face; exit is the oblique cut of the
throat through the face.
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
import make_full_cad as mf  # noqa: E402

CD = 0.955
D_T_TARGET = 3.4                  # preferred drilled throat diameter, mm
HOLE_STEP = 30.0                  # deg between nozzle holes of one stage
ROD_OFFSETS = (0.0, 22.5, 11.25, 33.75)


def configure(design):
    """Set the module-wide sizes in make_full_cad from a 1-D design (dict)."""
    R = design["d_mean"] * 1e3 / 2
    mf.R_MEAN = R
    mf.H_BLADE = design["blade_h"] * 1e3
    mf.METAL, mf.CHORD, mf.T_EDGE = 30.0, 8.0, 0.4             # aluminium: thinner edges than the print
    mf.N_BLADES = int(round(2 * math.pi * R / 4.79))            # same pitch as the CFD-checked blade
    mf.WEB = design["disk_t"] * 1e3
    r_tip = R + mf.H_BLADE / 2
    mf.RING_RI = math.ceil(r_tip + 10)
    mf.RING_RO = mf.RING_RI + 8
    mf.ORING = (mf.RING_RI + 2.5, mf.RING_RI + 5.5, 2.0)
    mf.ROD_R = mf.RING_RO + 9
    mf.PLATE_R = mf.ROD_R + 9
    at = [design["at1"] * design["at2_ratio"] ** k * 1e6 / CD for k in range(3)]   # physical throat areas
    stages = []
    for a in at:
        n = max(1, round(a / (math.pi / 4 * D_T_TARGET ** 2)))
        stages.append(dict(area=a, n=n, d_t=math.sqrt(4 * a / n / math.pi)))
    return stages


def rod_angles(off):
    return [math.radians(off + 360.0 * k / mf.N_ROD) for k in range(mf.N_ROD)]


def rod_holes(occ, x0, t, off):
    return [(3, occ.addCylinder(x0 - 1, mf.ROD_R * math.sin(a), mf.ROD_R * math.cos(a), t + 2, 0, 0, mf.ROD_HOLE / 2))
            for a in rod_angles(off)]


# ------------------------------------------------------------------ rotor (blisk)
def blisk(occ, x0):
    R, H = mf.R_MEAN, mf.H_BLADE
    r_root, r_tip = R - H / 2, R + H / 2
    rim = mf.ann(occ, x0, mf.CHORD, r_root - mf.RIM, r_root)
    xm = x0 + mf.CHORD / 2
    web = occ.addCylinder(xm - mf.WEB / 2, 0, 0, mf.WEB, 0, 0, r_root - mf.RIM + 0.5)
    hub = occ.addCylinder(xm - mf.HUB_L / 2, 0, 0, mf.HUB_L, 0, 0, mf.HUB_R)
    face = mf.blade_face(occ, x0, r_root - mf.OVERLAP)
    blade = [e for e in occ.extrude([(2, face)], 0, 0, H + mf.OVERLAP) if e[0] == 3]
    blades = list(blade)
    for k in range(1, mf.N_BLADES):
        cp = occ.copy(blade)
        occ.rotate(cp, 0, 0, 0, 1, 0, 0, 2 * math.pi * k / mf.N_BLADES)
        blades += cp
    body, _ = occ.fuse(rim + [(3, web), (3, hub)], blades)
    bore = mf.d_bore(occ, xm - mf.HUB_L / 2 - 1, mf.HUB_L + 2, mf.SHAFT_D / 2 + 0.01, mf.SHAFT_D / 2 - mf.FLAT + 0.01)
    body, _ = occ.cut(body, bore)
    return body


# ------------------------------------------------------------------ drilled nozzles
def nozzle_geometry(d_t, t_plate):
    a = math.radians(mf.ALPHA)
    d_app = 1.8 * d_t
    cone = (d_app - d_t) / 2 / math.tan(math.radians(30))
    land = max(1.5 * d_t, (d_app / 2 * math.cos(a) + 1.0) / math.sin(a) - cone)
    return dict(d_app=d_app, cone=cone, land=land, total=t_plate / math.sin(a) + 4)


def nozzle_tool(occ, xe, d_t, t_plate, theta_deg):
    """Hole for one nozzle: exit centre at (xe, 0, R_MEAN) before rotation by theta about x."""
    a = math.radians(mf.ALPHA)
    d = np.array([math.sin(a), math.cos(a), 0.0])
    g = nozzle_geometry(d_t, t_plate)
    E = np.array([xe, 0.0, mf.R_MEAN])
    p_land = E - d * g["land"]
    p_cone = p_land - d * g["cone"]
    throat = occ.addCylinder(*p_land, *(d * (g["land"] + 2.0)), d_t / 2)
    cone = occ.addCone(*p_cone, *(d * g["cone"]), g["d_app"] / 2, d_t / 2)
    app_len = g["total"]
    app = occ.addCylinder(*(p_cone - d * app_len), *(d * (app_len + 0.01)), g["d_app"] / 2)
    tool, _ = occ.fuse([(3, throat)], [(3, cone), (3, app)])
    if theta_deg:
        occ.rotate(tool, 0, 0, 0, 1, 0, 0, math.radians(theta_deg))
    return tool


def hole_angles(n):
    return [-k * HOLE_STEP for k in range(n)]


def inlet_footprint(stage, t_plate):
    """y-z box (at theta = 0) covering the stage-1 nozzle inlets on the upstream face."""
    a = math.radians(mf.ALPHA)
    g = nozzle_geometry(stage["d_t"], t_plate)
    y_in = -t_plate / math.tan(a)
    r = g["d_app"] / 2 / math.sin(a)                     # half-length of the oblique inlet ellipse along y
    return y_in - r - 3, y_in + r + 3, mf.R_MEAN - g["d_app"] / 2 - 3, mf.R_MEAN + g["d_app"] / 2 + 3


# ------------------------------------------------------------------ plates
def inlet_plate5(occ, st1, off):
    x0, t = -mf.END_T, mf.END_T
    t_noz = mf.BLOCK_L                                   # nozzle region thickness (plenum pocket depth = t - t_noz)
    body = [(3, occ.addCylinder(x0, 0, 0, t, 0, 0, mf.PLATE_R))]
    tools = rod_holes(occ, x0, t, off) + mf.face_seal_tools(occ, 0.0, -1, 0.0)
    tools.append((3, occ.addCylinder(-mf.BRG[2], 0, 0, mf.BRG[2] + 1, 0, 0, mf.BRG[1] / 2)))
    tools.append((3, occ.addCylinder(-mf.BRG[2] - 2, 0, 0, 2.5, 0, 0, 7.0)))
    y0, y1, z0, z1 = plenum5(st1)
    tools += mf.rrect_x(occ, x0 - 1, 1 + t - t_noz, y0, y1, z0, z1, 3.0)
    for th in hole_angles(st1["n"]):
        tools += nozzle_tool(occ, 0.0, st1["d_t"], t_noz, th)
    for (y, z) in cover_bolts5(st1):
        tools.append((3, occ.addCylinder(x0 - 1, y, z, 11, 0, 0, 4.2 / 2)))
    for deg in (180, 145, 215):
        a = math.radians(deg)
        rr = 0.5 * (20 + mf.R_MEAN - mf.H_BLADE / 2 - mf.RIM)
        tools.append((3, occ.addCylinder(x0 - 1, rr * math.sin(a), rr * math.cos(a), t + 2, 0, 0, mf.PORT_18NPT / 2)))
    return occ.cut(body, tools)[0]


def plenum5(st1):
    boxes = []
    for th in hole_angles(st1["n"]):
        y0, y1, z0, z1 = inlet_footprint(st1, mf.BLOCK_L)
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
        for y, z in ((y0, z0), (y0, z1), (y1, z0), (y1, z1)):
            boxes.append((y * c - z * s, y * s + z * c))
    ys, zs = [p[0] for p in boxes], [p[1] for p in boxes]
    return min(ys), max(ys), min(zs), max(zs)


COVER_M = 9.0


def cover_bolts5(st1):
    y0, y1, z0, z1 = plenum5(st1)
    return [(y, z) for y in (y0 - 4.5, 0.5 * (y0 + y1), y1 + 4.5) for z in (z0 - 4.5, z1 + 4.5)]


def plenum_cover5(occ, st1):
    y0, y1, z0, z1 = plenum5(st1)
    x0 = -mf.END_T - 12.0
    body = mf.rrect_x(occ, x0, 12.0, y0 - COVER_M, y1 + COVER_M, z0 - COVER_M, z1 + COVER_M, 4.0)
    tools = [(3, occ.addCylinder(x0 - 1, y, z, 14, 0, 0, 5.5 / 2)) for (y, z) in cover_bolts5(st1)]
    tools.append((3, occ.addCylinder(x0 - 1, 0.5 * (y0 + y1), 0.5 * (z0 + z1), 14, 0, 0, mf.PORT_14NPT / 2)))
    return occ.cut(body, tools)[0]


def diaphragm5(occ, k, st, off):
    xe = mf.XE[k]
    x0 = xe - mf.DIA_T
    body = [(3, occ.addCylinder(x0, 0, 0, mf.DIA_T, 0, 0, mf.PLATE_R))]
    tools = rod_holes(occ, x0, mf.DIA_T, off)
    tools += mf.face_seal_tools(occ, x0, +1, 0.0) + mf.face_seal_tools(occ, xe, -1, 0.0)
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, mf.SEAL[2] + 1, 0, 0, mf.SEAL[1] / 2)))
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, mf.DIA_T + 2, 0, 0, mf.SPACER_OD / 2 + 0.5)))
    for th in hole_angles(st["n"]):
        tools += nozzle_tool(occ, xe, st["d_t"], mf.DIA_T, th)
    return occ.cut(body, tools)[0]


def exhaust_plate5(occ, off):
    x0 = mf.X_EXH
    body = [(3, occ.addCylinder(x0, 0, 0, mf.END_T, 0, 0, mf.PLATE_R))]
    tools = rod_holes(occ, x0, mf.END_T, off) + mf.face_seal_tools(occ, x0, +1, 0.0)
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, mf.BRG[2] + 1, 0, 0, mf.BRG[1] / 2)))
    tools.append((3, occ.addCylinder(x0 - 1, 0, 0, mf.END_T + 2, 0, 0, 7.0)))
    d_ex = min(12.0, 0.8 * (2 * math.pi * mf.R_MEAN / 8))
    for k in range(8):
        a = 2 * math.pi * k / 8
        tools.append((3, occ.addCylinder(x0 - 1, mf.R_MEAN * math.sin(a), mf.R_MEAN * math.cos(a), mf.END_T + 2, 0, 0, d_ex / 2)))
    return occ.cut(body, tools)[0]


def pick_rod_offset(st1):
    """Rod angle offset whose washers (Ø16) clear the plenum cover."""
    y0, y1, z0, z1 = plenum5(st1)
    Y0, Y1, Z0, Z1 = y0 - COVER_M, y1 + COVER_M, z0 - COVER_M, z1 + COVER_M
    for off in ROD_OFFSETS:
        ok = True
        for a in rod_angles(off):
            y, z = mf.ROD_R * math.sin(a), mf.ROD_R * math.cos(a)
            dy = max(Y0 - y, 0, y - Y1)
            dz = max(Z0 - z, 0, z - Z1)
            if math.hypot(dy, dz) < 8.5:
                ok = False
        if ok:
            return off
    raise RuntimeError("no rod pattern clears the plenum cover; enlarge ROD_R")


# ------------------------------------------------------------------ output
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
    return dict(solids=len(vols), volume_cm3=round(vol / 1e3, 2), mass_al_g=round(vol / 1e3 * 2.70, 1),
                size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)])


if __name__ == "__main__":
    design = json.load(open(sys.argv[1]))[sys.argv[2]]["design"]
    out = HERE / (sys.argv[3] if len(sys.argv) > 3 else "cad_cnc5")
    out.mkdir(parents=True, exist_ok=True)
    stages = configure(design)
    off = pick_rod_offset(stages[0])
    rep = dict(design=dict(case=sys.argv[2], d_mean=2 * mf.R_MEAN, blades=mf.N_BLADES, blade_height=mf.H_BLADE,
                           metal_angle=mf.METAL, edge=mf.T_EDGE, ring_bore=2 * mf.RING_RI, plate_dia=2 * mf.PLATE_R,
                           rod_offset_deg=off,
                           stages=[dict(n=s["n"], throat_d=round(s["d_t"], 3), area_mm2=round(s["area"], 2),
                                        **{k: round(v, 2) for k, v in nozzle_geometry(s["d_t"], mf.DIA_T).items()})
                                   for s in stages]))
    parts = {
        "rotor_blisk": lambda occ: blisk(occ, mf.LE[0]),
        "inlet_plate_stage1_nozzles": lambda occ: inlet_plate5(occ, stages[0], off),
        "plenum_cover": lambda occ: plenum_cover5(occ, stages[0]),
        "diaphragm_stage2": lambda occ: diaphragm5(occ, 1, stages[1], off),
        "diaphragm_stage3": lambda occ: diaphragm5(occ, 2, stages[2], off),
        "exhaust_plate": lambda occ: exhaust_plate5(occ, off),
        "casing_ring": lambda occ: mf.casing_ring(occ, 0),
        "spacer_0": lambda occ: mf.spacer(occ, 0), "spacer_1": lambda occ: mf.spacer(occ, 1),
        "spacer_2": lambda occ: mf.spacer(occ, 2), "spacer_3": lambda occ: mf.spacer(occ, 3),
        "shaft": lambda occ: mf.shaft(occ),
    }
    for name, fn in parts.items():
        rep[name] = build(out / f"{name}.step", fn)
        print(name, rep[name], flush=True)

    def assembly(occ):
        inlet_plate5(occ, stages[0], off); plenum_cover5(occ, stages[0]); exhaust_plate5(occ, off)
        diaphragm5(occ, 1, stages[1], off); diaphragm5(occ, 2, stages[2], off)
        for k in range(3):
            mf.casing_ring(occ, k)
            blisk(occ, mf.LE[k])
        for k in range(4):
            mf.spacer(occ, k)
        mf.shaft(occ)
        mf.bought_parts(occ)
    rep["assembly"] = build(out / "turbine_assembly_5axis.step", assembly)
    print("assembly", rep["assembly"])
    json.dump(rep, open(out / "cnc5_report.json", "w"), indent=1)
