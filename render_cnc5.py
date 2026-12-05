"""Check renders for the 5-axis set."""
import sys
from pathlib import Path
import pyvista as pv
from render_cad import tess
from render_full import tess_parts
C = Path(__file__).parent / sys.argv[1]
pl = pv.Plotter(off_screen=True, window_size=(2100, 1400), shape=(2, 2))
pl.subplot(0, 0)
r = tess(C / "rotor_blisk.step", 0.8)
pl.add_mesh(r, color="#b3b6b7", smooth_shading=True, specular=0.6)
pl.add_text("Aluminium blisk (one piece, unshrouded)", font_size=11)
pl.camera_position = [(-90, 110, 160), (4, 0, 35), (0, 0, 1)]
pl.subplot(0, 1)
d = tess(C / "diaphragm_stage3.step", 1.2)
pl.add_mesh(d, color="#aab7b8", smooth_shading=True)
pl.add_text("Stage-3 plate, downstream face: 3 drilled nozzle exits at 18 deg", font_size=11)
pl.camera_position = [(200, 30, 120), (49, -20, 50), (0, 0, 1)]
pl.subplot(1, 0)
d2 = d.clip(normal=(0, 0, -1), origin=(0, 0, 0)).clip_box([30, 60, -80, 20, 40, 75], invert=False)
pl.add_mesh(d.clip_box([20, 70, -90, 30, 52, 63], invert=False), color="#aab7b8", smooth_shading=True)
pl.add_text("Section through the nozzles at the mean radius (approach bore, cone, throat)", font_size=11)
pl.camera_position = [(43, -20, 160), (43, -20, 57.6), (1, 0, 0)]
pl.subplot(1, 1)
for m, bb in tess_parts(C / "turbine_assembly_5axis.step", 2.0):
    dy = bb[4] - bb[1]
    col = "#b3b6b7" if 110 < dy < 140 else ("#aab7b8" if dy > 150 else "#e74c3c")
    pl.add_mesh(m.clip(normal=(0, -1, 0), origin=(0, 0, 0)) if dy > 30 else m, color=col, smooth_shading=True)
pl.add_text("Cutaway assembly", font_size=11)
pl.camera_position = [(-220, -280, 140), (45, 0, 10), (0, 0, 1)]
pl.screenshot(str(C / "check_cnc5.png"))
