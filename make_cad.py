"""STEP parts for the 3-stage pressure-compounded impulse turbine (concept, mm).

    rotor_disk.step          one printed rotor disk (all three stages use the same disk)
    diaphragm_stage{1,2,3}.step   nozzle plates: angled, drilled convergent nozzles at the mean radius
    turbine_assembly.step    3 diaphragms + 3 disks on the axis (x = flow direction)

Axis = +x (flow direction). At the top of the wheel (+z) the blades move in +y and the nozzles
aim the jets in +y, 18 deg out of the wheel plane. Shaft, bearings, casing and the inlet chamber
are left to the user's CAD.

    python make_cad.py [out_dir]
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
from cascade_cfd import Blade, camber, outline, thickness  # noqa: E402

# ---------------------------------------------------------------- design (mm)
R_MEAN = 77.55          # mean blade radius (1-D optimum: 155.1 mm diameter)
H_BLADE = 8.0           # blade height (radial)
N_BLADES = 81           # pitch at the mean radius = 6.0 mm (the CFD cascade's pitch)
CHORD = 8.0             # axial chord
RIM = 4.0               # radial depth of the rim under the blades
WEB = 5.0               # disk web thickness (axial)
HUB_R, HUB_L = 15.0, 10.0      # hub stays 0.5 mm clear of the nozzle plates
BORE = 12.0             # shaft
SHROUD = 1.2            # tip shroud band (radial thickness), stiffens printed blades, cuts tip leakage
OVERLAP = 0.4           # blades start inside the rim and end inside the shroud (one solid)

PLATE_T = 10.0          # diaphragm thickness
PLATE_R = 95.0          # diaphragm outer radius (casing bore 190 mm)
PLATE_BORE = 9.0        # radius: pocket for a 12x18 mm shaft lip seal (the plate must seal on the shaft)
ALPHA = 18.0            # nozzle angle from the wheel plane, deg
GAP = 1.5               # axial gap nozzle exit -> blade leading edge
STAGES = [  # throat area per stage (mm2), nozzle count
    dict(name="stage1", throat_total=13.9, n=2),
    dict(name="stage2", throat_total=24.8, n=3),
    dict(name="stage3", throat_total=44.4, n=5),
]


def blade_section():
    """Blade outline (x axial, y tangential), mm, leading edge at x = 0, from the CFD family."""
    b = Blade(chord_x=CHORD * 1e-3, metal=25.0, pitch=2 * math.pi * R_MEAN / N_BLADES * 1e-3,
              t_edge=0.4e-3, shape="const_area")
    o = outline(b, n=61, n_edge=4) * 1e3
    o[:, 1] -= 0.5 * (o[:, 1].max() + o[:, 1].min())
    # drop points closer than 0.05 mm (clean B-rep edges)
    keep = [0]
    for i in range(1, len(o)):
        if np.hypot(*(o[i] - o[keep[-1]])) > 0.05:
            keep.append(i)
    return o[keep], b


def blade_face(occ, x0, z0, n=41):
    _, b = blade_section()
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


def one_solid(occ, tags, what):
    gmsh.model.occ.synchronize()
    vols = gmsh.model.getEntities(3)
    if len(vols) != 1:
        raise RuntimeError(f"{what}: {len(vols)} solids, expected 1")
    return vols[0]


def rotor(occ, x0=0.0):
    """Rotor disk with N blades and a tip shroud; blade leading edges at x0."""
    r_root = R_MEAN - H_BLADE / 2
    r_tip = R_MEAN + H_BLADE / 2
    sec, _ = blade_section()
    parts = []
    # rim (blade-row width), web, hub
    rim = occ.addCylinder(x0, 0, 0, CHORD, 0, 0, r_root)
    web_cut = occ.addCylinder(x0, 0, 0, CHORD, 0, 0, r_root - RIM)
    rim_ring = occ.cut([(3, rim)], [(3, web_cut)])[0]
    xm = x0 + CHORD / 2
    web = occ.addCylinder(xm - WEB / 2, 0, 0, WEB, 0, 0, r_root - RIM + 0.5)
    hub = occ.addCylinder(xm - HUB_L / 2, 0, 0, HUB_L, 0, 0, HUB_R)
    shroud_o = occ.addCylinder(x0, 0, 0, CHORD, 0, 0, r_tip + SHROUD)
    shroud_i = occ.addCylinder(x0 - 1, 0, 0, CHORD + 2, 0, 0, r_tip)
    shroud = occ.cut([(3, shroud_o)], [(3, shroud_i)])[0]
    # one blade: section in the plane z = r_root - OVERLAP, extruded radially to the shroud.
    # Two splines (pressure and suction sides) + two arcs (rounded edges): 4 faces per blade.
    z0 = r_root - OVERLAP
    face = blade_face(occ, x0, z0)
    blade = [e for e in occ.extrude([(2, face)], 0, 0, H_BLADE + 2 * OVERLAP) if e[0] == 3]
    blades = list(blade)
    for k in range(1, N_BLADES):
        cp = occ.copy(blade)
        occ.rotate(cp, 0, 0, 0, 1, 0, 0, 2 * math.pi * k / N_BLADES)
        blades += cp
    body, _ = occ.fuse(rim_ring + [(3, web), (3, hub)] + shroud, blades)
    bore = occ.addCylinder(x0 - HUB_L, 0, 0, CHORD + 2 * HUB_L, 0, 0, BORE / 2)
    body, _ = occ.cut(body, [(3, bore)])
    return body


def diaphragm(occ, stage, x_exit):
    """Nozzle plate whose downstream face is at x_exit; n angled convergent nozzles at the mean radius."""
    x_in = x_exit - PLATE_T
    plate = occ.addCylinder(x_in, 0, 0, PLATE_T, 0, 0, PLATE_R)
    bore = occ.addCylinder(x_in - 1, 0, 0, PLATE_T + 2, 0, 0, PLATE_BORE)
    a = math.radians(ALPHA)
    d = np.array([math.sin(a), math.cos(a), 0.0])        # jet direction (x axial, y tangential)
    r_t = math.sqrt(stage["throat_total"] / stage["n"] / math.pi)
    L = PLATE_T / math.sin(a)                             # hole length through the plate
    holes = []
    spacing = 360.0 / max(stage["n"], 1) * 0 + 9.0        # nozzles side by side, 9 deg apart, centred at the top
    for k in range(stage["n"]):
        th = math.radians((k - (stage["n"] - 1) / 2) * spacing)
        exit_pt = np.array([x_exit, 0.0, R_MEAN])
        start = exit_pt - d * (L + 2.0)
        cyl = occ.addCylinder(*start, *(d * (L + 4.0)), r_t)
        # convergent entry: cone from 2.2 r_t at the upstream face to r_t, ~4 throat diameters long
        lc = 8 * r_t
        tip = exit_pt - d * (L + 1.0)
        cone = occ.addCone(*tip, *(d * (1.0 + lc)), 2.2 * r_t, r_t)
        hole = occ.fuse([(3, cyl)], [(3, cone)])[0]
        occ.rotate(hole, 0, 0, 0, 1, 0, 0, th)
        holes += hole
    body, _ = occ.cut([(3, plate)], [(3, bore)] + holes)
    return body, r_t


def write(path, build):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add(path.stem)
    occ = gmsh.model.occ
    info = build(occ)
    occ.removeAllDuplicates()
    occ.synchronize()
    vols = gmsh.model.getEntities(3)
    mass = sum(occ.getMass(3, t) for _, t in vols)
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    gmsh.write(str(path))
    gmsh.finalize()
    return len(vols), mass, info


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "cad"
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    n, v, _ = write(out / "rotor_disk.step", lambda occ: rotor(occ))
    assert n == 1, f"rotor: {n} solids"
    report["rotor_disk"] = dict(solids=n, volume_cm3=v / 1e3, mass_PLA_g=v / 1e3 * 1.24, mass_PETG_g=v / 1e3 * 1.27)
    for st in STAGES:
        n, v, r_t = write(out / f"diaphragm_{st['name']}.step", lambda occ, st=st: diaphragm(occ, st, PLATE_T)[1])
        assert n == 1, f"{st['name']}: {n} solids"
        report[f"diaphragm_{st['name']}"] = dict(solids=n, volume_cm3=v / 1e3, nozzles=st["n"],
                                                 throat_diameter_mm=2 * r_t)

    def assembly(occ):
        x = 0.0
        for st in STAGES:
            diaphragm(occ, st, x + PLATE_T)
            rotor(occ, x + PLATE_T + GAP)
            x += PLATE_T + GAP + CHORD + GAP
        return x
    n, v, length = write(out / "turbine_assembly.step", assembly)
    report["assembly"] = dict(solids=n, length_mm=length)
    json.dump(report, open(out / "cad_report.json", "w"), indent=1)
    print(json.dumps(report, indent=1))
