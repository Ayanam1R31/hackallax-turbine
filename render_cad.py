"""Render the STEP parts (tessellated with Gmsh, drawn with PyVista)."""
import sys
from pathlib import Path

import gmsh
import numpy as np
import pyvista as pv

CAD = Path(__file__).parent / "cad"


def tess(path, size=1.2):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    gmsh.model.occ.importShapes(str(path))
    gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", size)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
    gmsh.model.mesh.generate(2)
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    pts = xyz.reshape(-1, 3)
    idx = {t: i for i, t in enumerate(tags)}
    _, _, nodes = gmsh.model.mesh.getElements(2)
    tri = np.array([idx[t] for t in nodes[0]]).reshape(-1, 3)
    gmsh.finalize()
    faces = np.c_[np.full(len(tri), 3), tri].ravel()
    return pv.PolyData(pts, faces)


if __name__ == "__main__":
    rotor = tess(CAD / "rotor_disk.step", 1.5)
    d1 = tess(CAD / "diaphragm_stage1.step", 2.5)
    pl = pv.Plotter(off_screen=True, window_size=(1800, 1000), shape=(1, 2))
    # left: rotor, close-up angle on the blades
    pl.subplot(0, 0)
    pl.add_mesh(rotor, color="#5dade2", smooth_shading=True, specular=0.3)
    pl.add_text("Rotor disk (printed): 81 impulse blades, Ø171 tip, tip shroud", font_size=12)
    pl.camera_position = [(-150, 160, 230), (4, 0, 40), (0, 0, 1)]
    # right: stage-1 nozzle plate, from downstream, plus the rotor behind it cut to a quarter
    pl.subplot(0, 1)
    pl.add_mesh(d1, color="#cd6155", smooth_shading=True, specular=0.3)
    pl.add_text("Stage-1 nozzle plate: 2 angled nozzles (Ø3.0 throat)\nexit face shown; jets leave at 18° to the face",
                font_size=12)
    pl.camera_position = [(140, 120, 200), (10, 0, 70), (0, 0, 1)]
    out = Path(__file__).parent / "cad_render.png"
    pl.screenshot(str(out))
    print(out)
