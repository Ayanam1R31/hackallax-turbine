import sys, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path.home()/"CFDAI"))
from cascade_cfd import run, evaluate
from cfdai.foam.env import FoamEnv
case = Path(sys.argv[1]); t = time.time()
rc, out = run(case, FoamEnv())
print("rc", rc, "time", round(time.time()-t), out[-1500:])
print(json.dumps(evaluate(case), indent=1))
