"""Cutaway render of cad_full/turbine_assembly.step and the printed rotor."""
from pathlib import Path
import gmsh, numpy as np, pyvista as pv
H = Path(__file__).parent / "cad_full"

def tess_parts(path, size):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    gmsh.model.occ.importShapes(str(path)); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", size); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 10)
    gmsh.model.mesh.generate(2)
    out = []
    for _, v in gmsh.model.getEntities(3):
        tris = []
        _, surfs = gmsh.model.getAdjacencies(3, v)
        allpts = {}
        for s in surfs:
            et, _, nodes = gmsh.model.mesh.getElements(2, s)
            if len(nodes):
                tris.append(nodes[0].reshape(-1, 3))
        if not tris: continue
        tri = np.vstack(tris)
        uniq = np.unique(tri)
        coords = np.array([gmsh.model.mesh.getNode(int(t))[0] for t in uniq])
        idx = {t: i for i, t in enumerate(uniq)}
        f = np.vectorize(idx.get)(tri)
        bb = gmsh.model.getBoundingBox(3, v)
        out.append((pv.PolyData(coords, np.c_[np.full(len(f), 3), f].ravel()), bb))
    gmsh.finalize()
    return out

if __name__ == "__main__":
    parts = tess_parts(H / "turbine_assembly.step", 2.5)
    pl = pv.Plotter(off_screen=True, window_size=(2000, 1100), shape=(1, 2))
    pl.subplot(0, 0)
    for m, bb in parts:
        dx, dy = bb[3] - bb[0], bb[4] - bb[1]
        if dy > 245: col = "#aab7b8"            # plates
        elif dy > 205: col = "#85929e"          # rings
        elif dy > 150: col = "#2e86c1"          # rotors
        elif dx > 100: col = "#566573"          # shaft
        elif dy > 40: col = "#d4ac0d"           # nozzle blocks
        elif dy > 60: col = "#7f8c8d"
        else: col = "#e74c3c"
        if 60 < dy < 100 and dx < 15: col = "#7f8c8d"   # plenum cover
        c = m.clip(normal=(0, -1, 0), origin=(0, 0, 0)) if dy > 30 else m
        pl.add_mesh(c, color=col, smooth_shading=True)
    pl.add_text("Cutaway: plenum cover → stage 1-2-3 → exhaust plate (Ø250 × 104 mm + shaft)", font_size=12)
    pl.camera_position = [(-260, -330, 170), (45, 0, 10), (0, 0, 1)]
    pl.subplot(0, 1)
    rot = [p for p in tess_parts(H / "print" / "rotor_disk.step", 1.2)][0][0]
    pl.add_mesh(rot, color="#2e86c1", smooth_shading=True, specular=0.3)
    pl.add_text("Printed rotor: 100 blades, 30° metal angle, tip shroud, D-bore", font_size=12)
    pl.camera_position = [(-120, 140, 200), (4, 0, 45), (0, 0, 1)]
    pl.screenshot(str(H / "turbine_render.png"))
    print("ok")
