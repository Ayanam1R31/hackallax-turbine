import sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, ".")
from cascade_cfd import *
case = Path.home()/"CFDAI_projects"/"hackallax_turbine"/"cfd"/"cascade_test"
info = write_case(Blade(), Inflow(), case, end_time=2e-5)
print(info)
import gmsh
gmsh.initialize(); gmsh.open(str(case/"mesh.msh"))
for t in (5,6): print("type", t, len(gmsh.model.mesh.getElementsByType(t)[0]))
gmsh.finalize()
# picture of the 2D mesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
b = Blade(); o = outline(b); l = periodic_line(b)
plt.figure(figsize=(8,5)); plt.plot(o[:,0]*1e3,o[:,1]*1e3,'k-'); plt.plot(l[:,0]*1e3,l[:,1]*1e3,'b-'); plt.plot(l[:,0]*1e3,(l[:,1]+b.pitch)*1e3,'b-')
plt.plot(o[:,0]*1e3,(o[:,1]+b.pitch)*1e3,'k:'); plt.axis('equal'); plt.savefig(case/"geom.png", dpi=110)
