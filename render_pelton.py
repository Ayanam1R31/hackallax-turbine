"""Check renders of the Pelton parts and assembly."""
from pathlib import Path
import pyvista as pv
from render_cad import tess
from render_full import tess_parts
import sys
C = Path(__file__).parent / "cad_pelton" / sys.argv[1]
pl = pv.Plotter(off_screen=True, window_size=(2100, 1400), shape=(2, 2))
pl.subplot(0, 0)
b = tess(C / "cnc" / "bucket.step", 0.25)
pl.add_mesh(b, color="#d4ac0d", smooth_shading=True)
c = b.center
pl.add_text("Bucket: two cups + splitter, tip notch, root tab (2 x M3)", font_size=11)
pl.camera_position = [(c[0] + 25, c[1] - 45, c[2] + 20), c, (0, 0, 1)]
pl.subplot(0, 1)
n = tess(C / "cnc" / "nozzle_base.step", 0.3)
pl.add_mesh(n, color="#aab7b8", smooth_shading=True)
c = n.center
pl.add_text("Nozzle base: convergent-divergent slot, 3 mm deep; cover bolts on top", font_size=11)
pl.camera_position = [(c[0] + 60, c[1], c[2] + 25), c, (0, 0, 1)]
pl.subplot(1, 0)
for m, bb in tess_parts(C / "pelton_assembly.step", 1.5):
    dy = bb[4] - bb[1]
    if dy > 200:   # side plates: show one only, clipped
        if bb[0] > 0: continue
        m = m.clip(normal=(0, 0, -1), origin=(0, 0, 0))
        col = "#d5d8dc"
    elif dy > 120: col = "#5d6d7e"
    elif dy < 25 and (bb[3] - bb[0]) < 20: col = "#d4ac0d"
    else: col = "#aab7b8"
    pl.add_mesh(m, color=col, smooth_shading=True)
pl.add_text("Assembly (near side plate removed, far one cut)", font_size=11)
pl.camera_position = [(260, -160, 160), (0, 0, 0), (0, 0, 1)]
pl.subplot(1, 1)
for m, bb in tess_parts(C / "pelton_assembly.step", 1.5):
    if bb[4] - bb[1] > 200: continue
    pl.add_mesh(m, color="#d4ac0d" if (bb[4]-bb[1]) < 25 else "#7f8c8d", smooth_shading=True)
pl.add_text("Jet line at the top nozzle (wheel turns so buckets move +y at the top)", font_size=11)
pl.camera_position = [(140, -20, 140), (0, -30, 75), (0, 0, 1)]
pl.screenshot(str(C / "check_pelton.png"))
