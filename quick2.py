import sys, time, json; sys.path.insert(0, "."); from pathlib import Path; sys.path.insert(0, str(Path.home() / "CFDAI"))
from pathlib import Path
from cascade_cfd import *
from cfdai.foam.env import FoamEnv
from run_cascades import CASES
name, its = sys.argv[1], int(sys.argv[2])
b, inf = CASES[name]; case = Path("cfd/test_"+name).resolve()
write_case(b, inf, case, end_time=its)
t=time.time(); rc,_ = run(case, FoamEnv())
r = evaluate(case); print(name, rc, round(time.time()-t), "s", json.dumps(r and {k: (round(v,4) if isinstance(v,float) else [round(x,4) for x in v]) for k,v in r.items()}))
