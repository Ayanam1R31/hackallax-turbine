import sys, json, tempfile; sys.path.insert(0, ".")
from pathlib import Path
from cascade_cfd import *
from dataclasses import asdict, replace
b = Blade(metal=float(sys.argv[1]), pitch=float(sys.argv[2]))
for kw in ({}, dict(first=4e-5), dict(h_blade=8e-5), dict(n_edge=None)):
    kw.pop("n_edge", None)
    bb = replace(b, **kw)
    try:
        mesh(bb, Path(tempfile.gettempdir()) / "m.msh"); print("ok", kw)
    except Exception as e: print("fail", kw, str(e)[:80])
