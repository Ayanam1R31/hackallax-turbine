import sys, time, json
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, str(Path.home()/"CFDAI"))
from nozzle_cfd import *
from cfdai.foam.env import FoamEnv
case = Path("cfd/nozzle_test").resolve()
print(write_case(Nozzle(eps=2.0, p0_psig=100), case, end_time=int(sys.argv[1]) if len(sys.argv)>1 else 3000))
t=time.time(); rc, out = run(case, FoamEnv()); print("rc", rc, round(time.time()-t), out[-800:])
print(evaluate(case))
