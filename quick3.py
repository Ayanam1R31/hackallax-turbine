import sys, time, json; sys.path.insert(0, "."); from pathlib import Path; sys.path.insert(0, str(Path.home() / "CFDAI"))
from pathlib import Path
from cascade_cfd import *
from cfdai.foam.env import FoamEnv
from run_cascades import CASES
name, ft = sys.argv[1], float(sys.argv[2])
b, inf = CASES[name]; case = Path("cfd/tr_"+name).resolve()
info = write_case(b, inf, case, flow_throughs=ft)
t=time.time(); rc,_ = run(case, FoamEnv())
r = evaluate(case); print(name, rc, round(time.time()-t), "s", info["end_time"], json.dumps(r and {k: (round(v,4) if isinstance(v,float) else [round(x,4) for x in v]) for k,v in r.items()}))
