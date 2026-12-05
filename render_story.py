"""Presentation renders of the printed build (cad_full): exterior, exploded, cutaway."""
from pathlib import Path
import gmsh, numpy as np, pyvista as pv

H = Path(__file__).parent
OUT = H / "cad_full" / "views"
OUT.mkdir(exist_ok=True)
COL = dict(plate="#d0d3d4", ring="#aeb6bf", rotor="#2e86c1", block="#f4d03f", cover="#7f8c8d",
           shaft="#566573", spacer="#a569bd", bearing="#e74c3c", seal="#e67e22")


def load(path, size):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    gmsh.model.occ.importShapes(str(path)); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", size); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 10)
    gmsh.model.mesh.generate(2)
    parts = []
    for _, v in gmsh.model.getEntities(3):
        _, surfs = gmsh.model.getAdjacencies(3, v)
        tris = [gmsh.model.mesh.getElements(2, s)[2] for s in surfs]
        tri = np.vstack([t[0].reshape(-1, 3) for t in tris if len(t)])
        uniq, inv = np.unique(tri, return_inverse=True)
        xyz = np.array([gmsh.model.mesh.getNode(int(t))[0] for t in uniq])
        m = pv.PolyData(xyz, np.c_[np.full(len(tri), 3), inv.reshape(-1, 3)].ravel()).clean()
        parts.append(m)
    gmsh.finalize()
    return parts


def kind(m):
    x0, x1, y0, y1, z0, z1 = m.bounds
    dx, big = x1 - x0, max(y1 - y0, z1 - z0)
    if big > 240: return "plate"
    if big > 205: return "ring"
    if big > 150: return "rotor"
    if dx > 100: return "shaft"
    if big > 70: return "cover"
    if big > 30: return "block"
    if big > 26: return "bearing"
    if big > 20: return "seal"
    return "spacer"


def cap_clip(m, normal, origin):
    try:
        c = m.clip_closed_surface(normal=normal, origin=origin)
        if c.n_points:
            return c
    except Exception:
        pass
    return m.clip(normal=normal, origin=origin)


parts = load(H / "cad_full" / "turbine_assembly.step", 2.0)
kinds = [kind(m) for m in parts]
print({k: kinds.count(k) for k in set(kinds)})


import make_full_cad as mf
PY0, PY1, PZ0, PZ1 = mf.plenum_outline()
PORT = (0.5 * (PY0 + PY1), 0.5 * (PZ0 + PZ1))


def extras():
    """Bought hardware for the pictures: tie rods + nuts, hose fitting, pulley."""
    out = []
    x0, x1 = -mf.END_T - 10, mf.X_EXH + mf.END_T + 10
    for k in range(mf.N_ROD):
        a = 2 * np.pi * (k + 0.5) / mf.N_ROD
        y, z = mf.ROD_R * np.sin(a), mf.ROD_R * np.cos(a)
        out.append((pv.Cylinder(center=(0.5 * (x0 + x1), y, z), direction=(1, 0, 0), radius=4, height=x1 - x0), "rod"))
        for xn in (-mf.END_T - 3.5, mf.X_EXH + mf.END_T + 3.5):
            out.append((pv.Cylinder(center=(xn, y, z), direction=(1, 0, 0), radius=7.5, height=7, resolution=6), "nut"))
    xc = -mf.END_T - 12
    out.append((pv.Cylinder(center=(xc - 6, *PORT), direction=(1, 0, 0), radius=8.5, height=12, resolution=6), "fitting"))
    out.append((pv.Cylinder(center=(xc - 22, *PORT), direction=(1, 0, 0), radius=6.5, height=20), "fitting"))
    out.append((pv.Cylinder(center=(xc - 60, *PORT), direction=(1, 0, 0), radius=6.0, height=56), "hose"))
    out.append((pv.Cylinder(center=(mf.X_EXH + mf.END_T + 22, 0, 0), direction=(1, 0, 0), radius=13, height=20), "pulley"))
    return out


XCOL = dict(rod="#7b7d7d", nut="#5d6d7e", fitting="#d4ac0d", hose="#1c2833", pulley="#7d3c98")


def scene(pl, parts, kinds, cut=None, explode=0.0, opacity=None, hardware=True):
    for m, k in zip(parts, kinds):
        mm = m
        if cut is not None and k not in ("shaft",):
            mm = cap_clip(m, *cut)
            if mm.n_points == 0:
                continue
        if explode:
            cx = 0.5 * (m.bounds[0] + m.bounds[1])
            mm = mm.translate((cx * explode + (-40 if k == "cover" else 0), 0, 0), inplace=False)
        pl.add_mesh(mm, color=COL[k], smooth_shading=cut is None, specular=0.4, specular_power=20,
                    opacity=(opacity or {}).get(k, 1.0))
    if hardware and not explode:
        for m, k in extras():
            if cut is not None:
                m = m.clip(normal=cut[0], origin=cut[1])
                if m.n_points == 0:
                    continue
            pl.add_mesh(m, color=XCOL[k], smooth_shading=True, specular=0.5)


def shot(name, setup, size=(1800, 1200)):
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("white")
    pl.enable_anti_aliasing("ssaa")
    setup(pl)
    pl.screenshot(str(OUT / name))
    pl.close()
    print(name)


def ext(pl):
    scene(pl, parts, kinds)
    pl.add_text("Assembled, inlet end: hose quick-disconnect into the plenum cover; 8 tie rods clamp the stack",
                font_size=13, color="black")
    pl.camera_position = [(-520, -420, 300), (30, 0, 0), (0, 0, 1)]
    pl.camera.view_angle = 22


def ext2(pl):
    scene(pl, parts, kinds)
    pl.add_text("Exhaust end: 8 exhaust holes, shaft and belt pulley to the generator", font_size=13, color="black")
    pl.camera_position = [(600, 380, 260), (40, 0, 0), (0, 0, 1)]
    pl.camera.view_angle = 22


def exploded(pl):
    scene(pl, parts, kinds, explode=3.0, opacity={"ring": 0.25})
    labels = {"plenum cover": (-110, 0, 120), "inlet plate +\nstage-1 nozzle block": (-45, 0, 150),
              "rotor 1 (in ring)": (17, 0, 100), "stage-2 plate\n(2 nozzle blocks)": (56, 0, 150),
              "rotor 2": (96, 0, 100), "stage-3 plate\n(3 nozzle blocks)": (130, 0, 150), "rotor 3": (172, 0, 100),
              "exhaust plate": (207, 0, 150)}
    pl.add_point_labels(np.array(list(labels.values()), float), list(labels.keys()), font_size=15, point_size=1,
                        shape_opacity=0.75, always_visible=True)
    pl.add_text("Exploded along the shaft (casing rings shown see-through around each rotor)", font_size=13, color="black")
    pl.camera_position = [(-380, -760, 330), (75, 0, 0), (0, 0, 1)]
    pl.camera.view_angle = 22


def cutaway(pl):
    scene(pl, parts, kinds, cut=((0, 1, 0), (0, 0.01, 0)))
    pts = [(-75, 0, 77.5), (-30, 0, 77.5), (-8, 0, 77.5), (5.5, 0, 77.5), (11, 0, 90), (16, 0, 77.5), (30, 0, 77.5),
           (36, 0, 90), (41, 0, 77.5), (54.5, 0, 77.5), (66, 0, 77.5), (90, 0, 77.5)]
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.subtract(b, a)
        pl.add_mesh(pv.Arrow(start=a, direction=d, scale=float(np.linalg.norm(d)), tip_length=0.3, tip_radius=0.1,
                             shaft_radius=0.035), color="#e74c3c")
    lab = {"air in from the hose": (-80, 0, 95), "plenum\n126 psig*": (-22, 0, 112), "chamber 1\n62 psig*": (6, 0, 128),
           "chamber 2\n27 psig*": (31, 0, 128), "chamber 3\n~1 atm": (55, 0, 128), "exhaust": (88, 0, 95),
           "rotor 1": (5.5, 0, 45), "rotor 2": (30, 0, 45), "rotor 3": (54.5, 0, 45),
           "bearing": (-4, 0, -24), "shaft seals": (24, 0, -24), "pulley": (100, 0, -24)}
    pl.add_point_labels(np.array(list(lab.values()), float), list(lab.keys()), font_size=14, point_size=1,
                        shape_opacity=0.8, always_visible=True)
    pl.add_text("Section through the shaft (top half): air path in red   (* pressures at the start of the 30 s run)", font_size=13, color="black")
    pl.enable_parallel_projection()
    pl.camera_position = [(20, -500, 50), (20, 0, 50), (0, 0, 1)]
    pl.camera.parallel_scale = 105


def cutaway3d(pl):
    scene(pl, parts, kinds, cut=((0, 1, 0), (0, 0.01, 0)))
    pl.add_text("Half section, 3/4 view: nozzle blocks (yellow) in each plate, printed rotors (blue) between",
                font_size=13, color="black")
    pl.camera_position = [(-260, -420, 330), (30, 0, 30), (0, 0, 1)]
    pl.camera.view_angle = 24


def load_one(path, size):
    return load(path, size)


def nozzle_close(pl):
    blk = load_one(H / "cad_full" / "cnc" / "nozzle_block_stage1.step", 0.3)[0]
    rot = load_one(H / "cad_full" / "print" / "rotor_disk.step", 0.4)[0]
    rot = rot.clip_box([-5, 15, -75, 45, 55, 100], invert=True)
    rot = rot.clip(normal=(0, 0, 1), origin=(0, 0, 79.6))        # drop the shroud to see the blade sections
    pl.add_mesh(blk, color=COL["block"], smooth_shading=True, specular=0.4)
    pl.add_mesh(rot, color=COL["rotor"], smooth_shading=True, specular=0.4)
    a = np.radians(18)
    for k, y in enumerate((-12, -6, 0)):
        st = (12 * 0 + (y + 36.9) * 0 + 0, 0, 0)
    jet_start = np.array([-12 + 0.5, -36.9 * (11.5 / 12), 79])
    pl.add_mesh(pv.Arrow(start=(-11.5, -35.4, 79.2), direction=(np.sin(a), np.cos(a), 0), scale=46,
                         tip_length=0.12, tip_radius=0.03, shaft_radius=0.012), color="#e74c3c")
    pl.add_mesh(pv.Arrow(start=(9, 6, 79.2), direction=(0.8, -0.6, 0), scale=12,
                         tip_length=0.25, tip_radius=0.06, shaft_radius=0.025), color="#e74c3c")
    pl.add_mesh(pv.Arrow(start=(18, 26, 79.2), direction=(0, 1, 0), scale=14, tip_length=0.25, tip_radius=0.06,
                         shaft_radius=0.025), color="#2e86c1")
    lab = {"stage-1 nozzle block: convergent slot": (-6, -30, 82), "jet ~300 m/s at 18°": (-2, -8, 82),
           "rotor-1 blades (shroud removed in the picture)": (10, 18, 82), "blades move ~90 m/s": (18, 34, 82),
           "air leaves, turned ~130°": (14, 2, 82)}
    pl.add_point_labels(np.array(list(lab.values()), float), list(lab.keys()), font_size=14, point_size=1,
                        shape_opacity=0.8, always_visible=True)
    pl.add_text("Looking down onto the top of the wheel: how the jet drives the blades", font_size=13, color="black")
    pl.enable_parallel_projection()
    pl.camera_position = [(0, -5, 250), (0, -5, 75), (1, 0, 0)]
    pl.camera.parallel_scale = 32


import sys
VIEWS = [("1_exterior_inlet.png", ext), ("2_exterior_exhaust.png", ext2), ("3_exploded.png", exploded),
         ("4_cutaway_side.png", cutaway), ("5_cutaway_3q.png", cutaway3d), ("6_nozzle_closeup.png", nozzle_close)]
for n, f in [v for v in VIEWS if len(sys.argv) < 2 or v[0][0] in sys.argv[1]]:
    shot(n, f)
