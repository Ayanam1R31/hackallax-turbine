import sys, time; sys.path.insert(0, "."); sys.path.insert(0, "C:/Users/Owen/CFDAI")
from pathlib import Path
from cascade_cfd import *
from cfdai.foam.env import FoamEnv
case = Path("cfd/cascade_test").resolve()
print(write_case(Blade(), Inflow(), case, end_time=int(sys.argv[1])))
t=time.time(); rc, out = run(case, FoamEnv()); print(rc, round(time.time()-t))
print(evaluate(case))
