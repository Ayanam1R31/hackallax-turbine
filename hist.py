import sys, json, math, numpy as np; sys.path.insert(0, ".")
from pathlib import Path
from cascade_cfd import _series, Inflow
case = Path(sys.argv[1]); d = json.load(open(case/"design.json")); inf = Inflow(**d["inflow"])
fo, mi, mo = _series(case, "forces"), _series(case, "mIn"), _series(case, "mOut")
w1u = inf.w*math.cos(math.radians(inf.beta)); n = min(len(fo), len(mi), len(mo))
for i in np.linspace(0, n-1, 16).astype(int):
    print(f"it {fo[i,0]:7.0f}  Fy {fo[i,2]:.4f}  min {-mi[i,1]:.3e} mout {mo[i,1]:.3e}  psi(m_in) {fo[i,2]/(-mi[i,1]*w1u)-1:6.3f}  psi(m_out) {fo[i,2]/(mo[i,1]*w1u)-1:6.3f}")
