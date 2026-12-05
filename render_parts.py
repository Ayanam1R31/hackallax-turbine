"""Check renders of the housing parts (cad_full/cnc)."""
import sys
from pathlib import Path
import pyvista as pv
from render_cad import tess
C = Path(__file__).parent / "cad_full" / "cnc"
pl = pv.Plotter(off_screen=True, window_size=(2000, 1400), shape=(2, 2))
pl.subplot(0, 0)
b = tess(C / "nozzle_block_stage3.step", 0.4)
pl.add_mesh(b, color="#d4ac0d", smooth_shading=True, show_edges=False)
pl.add_text("Nozzle block (stage 3): convergent slot milled in the top face", font_size=11)
pl.camera_position = [(60, -40, 140), (40, -22, 72), (0, 0, 1)]
pl.subplot(0, 1)
p = tess(C / "inlet_plate_stage1_nozzles.step", 2.0)
pl.add_mesh(p, color="#aab7b8", smooth_shading=True)
pl.add_text("Inlet plate, outer face: plenum pocket, window, cover taps, ports", font_size=11)
pl.camera_position = [(-330, 0, 60), (0, 0, 20), (0, 0, 1)]
pl.subplot(1, 0)
d = tess(C / "diaphragm_stage3.step", 2.0)
pl.add_mesh(d, color="#aab7b8", smooth_shading=True)
for k, nm in enumerate(["nozzle_block_stage3"]):
    blk = tess(C / f"{nm}.step", 0.6)
    for j in range(3):
        pl.add_mesh(blk.copy().rotate_x(-50 * j, point=(0, 0, 0)), color="#d4ac0d", smooth_shading=True)
pl.add_text("Stage-3 diaphragm + 3 nozzle blocks, upstream face", font_size=11)
pl.camera_position = [(-300, 60, 120), (37, 0, 30), (0, 0, 1)]
pl.subplot(1, 1)
d2 = tess(C / "diaphragm_stage3.step", 2.0)
pl.add_mesh(d2, color="#aab7b8", smooth_shading=True)
for j in range(3):
    pl.add_mesh(blk.copy().rotate_x(-50 * j, point=(0, 0, 0)), color="#d4ac0d", smooth_shading=True)
pl.add_text("Same, downstream face: nozzle exits at the blade radius", font_size=11)
pl.camera_position = [(320, 60, 120), (49, 0, 40), (0, 0, 1)]
pl.screenshot(str(Path(__file__).parent / "cad_full" / "check_parts.png"))
