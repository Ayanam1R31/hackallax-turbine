import sys, time; sys.path.insert(0, ".")
from pathlib import Path
import make_cad as M
t = time.time()
out = Path("cad"); out.mkdir(exist_ok=True)
n, v, _ = M.write(out / "rotor_disk.step", lambda occ: M.rotor(occ))
print("rotor solids", n, "vol cm3", v / 1e3, "time", round(time.time() - t), "s")
